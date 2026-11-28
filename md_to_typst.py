#!/usr/bin/env python3
"""Convert Markdown files to encyclopedia Typst source."""

import json
import os
import re
import sys
from dataclasses import dataclass

import yaml
from mistletoe import Document
from mistletoe.block_token import Heading, SetextHeading

from typst_renderer import TypstRenderer, collect_index_mentions, heading_index_name, typst_string


class FrontMatterError(ValueError):
    """The Markdown front matter could not be read."""


class DocumentStructureError(ValueError):
    """The Markdown headings do not follow the selected format."""


@dataclass(frozen=True)
class _FrontMatter:
    title: str | None = None
    parts: bool = False
    use_paper_texture: bool = True
    covers: bool = True


def _read_front_matter(markdown: str) -> tuple[_FrontMatter, str]:
    opening, _, rest = markdown.partition("\n")
    if opening.removeprefix("\ufeff") != "---":
        return _FrontMatter(), markdown

    closing = re.search(r"^---$", rest, re.MULTILINE)
    if closing is None:
        return _FrontMatter(), markdown

    try:
        metadata = yaml.safe_load(rest[:closing.start()])
    except yaml.YAMLError as error:
        raise FrontMatterError(f"Invalid YAML: {error}") from error

    body = rest[closing.end():].removeprefix("\n")
    if metadata is None:
        return _FrontMatter(), body
    if not isinstance(metadata, dict):
        raise FrontMatterError("expected a YAML mapping")
    if metadata.keys() - {"title", "parts", "use_paper_texture", "covers"}:
        raise FrontMatterError("only 'title', 'parts', 'use_paper_texture', and 'covers' are supported")

    title = metadata.get("title")
    if "title" in metadata and (not isinstance(title, str) or not title.strip()):
        raise FrontMatterError("'title' must be a nonblank string")
    for flag in ("parts", "use_paper_texture", "covers"):
        if flag in metadata and not isinstance(metadata[flag], bool):
            raise FrontMatterError(f"'{flag}' must be a boolean (true or false)")
    return _FrontMatter(**metadata), body


def _title_line(line: str) -> str:
    return f"#text({typst_string(line)})"


def _split_at_headings(nodes, level, heading_types=(Heading,)):
    """Split top-level blocks into an introduction and sections in source order."""
    sections = []
    introduction = []
    for node in nodes:
        if isinstance(node, heading_types) and node.level == level:
            sections.append((heading_index_name(node), [node]))
        elif sections:
            sections[-1][1].append(node)
        else:
            introduction.append(node)
    return introduction, sections


def _arrange_parts(nodes):
    heading_types = (Heading, SetextHeading)
    ordered, parts = _split_at_headings(nodes, 1, heading_types)
    for node in ordered:
        if isinstance(node, heading_types) and node.level == 2:
            raise DocumentStructureError("Add an H1 part heading above the first H2 entry.")

    part_dividers = {}
    entries = []
    for name, (heading, *body) in parts:
        if not name:
            raise DocumentStructureError("Each H1 part heading must have a title.")
        introduction, part_entries = _split_at_headings(body, 2, heading_types)
        part_dividers[heading] = (name, introduction)
        part_entries.sort(key=lambda entry: entry[0])
        ordered.extend([heading, *introduction])
        for title, entry in part_entries:
            if not title:
                raise DocumentStructureError(f"Each H2 entry in '{name}' must have a title.")
            for node in entry:
                if isinstance(node, heading_types):
                    node.level -= 1
            ordered.extend(entry)
        entries.extend(part_entries)
    return ordered, entries, part_dividers


def convert_md_to_typst(input_file, output_file, *, template_import="fantasy-encyclopedia.typ") -> int:
    """Write encyclopedia Typst source and return the number of sorted entries."""
    with open(input_file, 'r', encoding='utf-8') as f:
        settings, md_content = _read_front_matter(f.read())

    ast = Document(md_content)
    part_dividers = {}
    entry_ordinals = {}
    if settings.parts:
        ast.children, sections, part_dividers = _arrange_parts(ast.children)
        entry_ordinals = {nodes[0]: ordinal for ordinal, (_, nodes) in enumerate(sections, start=1)}
    else:
        introduction, sections = _split_at_headings(ast.children, 1)
        sections.sort(key=lambda section: section[0])
        ast.children = introduction + [node for _, nodes in sections for node in nodes]

    entry_names = {nodes[0]: title for title, nodes in sections if title}
    index_mentions = collect_index_mentions(sections, entry_names)

    title = "On the #linebreak() Nature of #linebreak() Bremwith"
    if settings.title is not None:
        title = "#linebreak()".join(map(_title_line, settings.title.rstrip("\n").split("\n")))

    template_functions = "fantasy-encyclopedia, encyclopedia-part" if part_dividers else "fantasy-encyclopedia"
    typst_output = f"""#import "@preview/in-dexter:0.7.0": *
#let index-main(target: none, ..args) = context {{
  let physical-page = here().page()
  let printed-page = counter(page).get()
  // A running header can repeat the heading, including before the page counter is reset.
  if target == none or query(target).any(it => {{
    let location = it.location()
    location.page() == physical-page and counter(page).at(location) == printed-page
  }}) {{
    if args.pos().len() == 1 {{ [#metadata(args.pos().first())<encyclopedia-primary>] }}
    index(fmt: strong, ..args)
  }}
}}
#let index-mention(name) = context {{
  let page = here().page()
  if not query(<encyclopedia-primary>).any(it => it.value == name and it.location().page() == page) {{
    index(name)
  }}
}}


#import {json.dumps(template_import, ensure_ascii=False)}: {template_functions}
#let encyclopedia-title = [{title}]
#show: fantasy-encyclopedia.with(
  title: encyclopedia-title,
  cover-title: [#v(-90pt)#encyclopedia-title],
  covers: {json.dumps(settings.covers)},
  use-paper-texture: {json.dumps(settings.use_paper_texture)},
)
"""

    with TypstRenderer(
        entry_names=entry_names,
        index_mentions=index_mentions,
        part_dividers=part_dividers,
        entry_ordinals=entry_ordinals,
    ) as r:
        typst_output += r.render(ast)

    typst_output += r"""
#set page(columns: 1)
= Index
#set par(justify: false)
#context {
  // Use in-dexter's register and row renderer so aliases share the same sorting and layout.
  let (register, initials) = references(auto, false, upper)
  let occupied = register.values().map(group => group.keys()).flatten().map(lower)
  let article = regex("(?i)^the\\s+(.+)$")
  let entry-label(group, name) = label("encyclopedia-index:" + repr((group, name)))

  for (group, entries) in register {
    for name in entries.keys() {
      let matched = name.match(article)
      if matched == none { continue }
      let alias = matched.captures.first().trim()
      if alias == "" or lower(alias) in occupied { continue }
      occupied.push(lower(alias))

      let initial = upper(alias).first()
      let aliases = register.at(initial, default: (:))
      let display = [#first-letter-up(alias). #emph[See] #link(entry-label(group, name), first-letter-up(name))]
      aliases.insert(alias, (display: display, apply-casing: false))
      register.insert(initial, aliases)
      if initial not in initials { initials.insert(initial, initial) }
    }
  }

  let groups = initials.keys().sorted().map(letter => {
    let group = initials.at(letter)
    heading(level: 2, numbering: none, outlined: false, group)
    let entries = register.at(group)
    for name in entries.keys().sorted(key: upper) {
      [#metadata(none)#entry-label(group, name)]
      // The printed page counter supplies the text, while the link uses the actual PDF page.
      render-entry(name, entries.at(name), 0, true, upper, first-letter-up, [--], "f.", "ff.")
    }
  })

  if groups.len() > 0 {
    layout(size => {
      let gutter = 18pt
      let width = (size.width - gutter) / 2
      let body = groups.join()
      // Balance short indexes at a letter boundary. Longer indexes flow normally.
      if groups.len() > 1 and measure(body, width: width).height <= size.height {
        let split = range(1, groups.len()).sorted(key: i => {
          let left = measure(groups.slice(0, i).join(), width: width).height
          let right = measure(groups.slice(i).join(), width: width).height
          calc.abs(left - right)
        }).first()
        body = groups.slice(0, split).join() + colbreak() + groups.slice(split).join()
      }
      columns(2, gutter: gutter, body)
    })
  }
}"""

    # Write to output file
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(typst_output)

    return len(sections)


# def render_nodes(nodes):
#     """Render a list of AST nodes to Typst format"""
#     output = ''
#     for node in nodes:
#         output += render_node(node)
#     return output


# def render_node(node):
#     """Render a single AST node based on its type"""
#     if isinstance(node, Heading):
#         text = ''.join(render_inline(child) for child in node.children)
#         return f"{'=' * node.level} {text} #index-main(\"{text}\")\n\n"
#     if isinstance(node, Paragraph):
#         content = ''.join(render_inline(child) for child in node.children)
#         return f"{content}\n\n"
#     if isinstance(node, BlockCode):
#         info = node.language or ''
#         code = node.children[0].content if node.children else ''
#         return f"```{info}\n{code}```\n\n"
#     if isinstance(node, List):
#         items = []
#         for idx, item in enumerate(node.children, start=1):
#             prefix = f"{idx}. " if getattr(node, 'start', None) is not None else '- '
#             item_text = ''.join(
#                 render_node(child).strip() for child in item.children)
#             items.append(f"{prefix}{item_text}")
#         return '\n'.join(items) + '\n\n'
#     if isinstance(node, Quote):
#         quote = ''.join(render_node(child) for child in node.children)
#         return f"quote {{ {quote.strip()} }}\n\n"
#     if hasattr(node, 'children'):
#         return ''.join(render_node(child) for child in node.children)
#     return ''


# def render_inline(token):
#     """Render inline-level tokens"""
#     if isinstance(token, RawText):
#         return token.content
#     if isinstance(token, Emphasis):
#         return f"/{''.join(render_inline(child) for child in token.children)}/"
#     if isinstance(token, Strong):
#         return f"*{''.join(render_inline(child) for child in token.children)}*"
#     if isinstance(token, InlineCode):
#         content = token.children[0].content if token.children else token.content
#         return f"`{content}`"
#     if isinstance(token, LineBreak):
#         return '\n'
#     if isinstance(token, Link):
#         return ''.join(render_inline(child) for child in token.children)
#     if hasattr(token, 'children'):
#         return ''.join(render_inline(child) for child in token.children)
#     return ''


def main():
    if len(sys.argv) != 3:
        print("Usage: python md_to_typst.py input.md output.typ")
        sys.exit(1)
    input_file, output_file = sys.argv[1], sys.argv[2]
    if not os.path.isfile(input_file):
        print(f"Error: input file '{input_file}' does not exist")
        sys.exit(1)
    try:
        entry_count = convert_md_to_typst(input_file, output_file)
    except FrontMatterError as error:
        sys.exit(f"Front matter in {input_file}: {error}")
    except DocumentStructureError as error:
        sys.exit(f"Document structure in {input_file}: {error}")
    print(f"Converted {input_file} to {output_file}")
    print(f"Sorted {entry_count} encyclopedia entries.")

if __name__ == "__main__":
    main()
