# fantasy-encyclopedia-typst-template

A Typst template and Markdown converter for fantasy encyclopedias, RPG campaigns, and worldbuilding.

## Setup

Install [uv](https://docs.astral.sh/uv/getting-started/installation/) and run these commands from the repository root.

```sh
uv sync --locked
uv run --locked python scripts/setup_typst.py
```

uv manages Python 3.12 and the converter's dependencies. The setup script installs Typst 0.15.1, the bundled Charm and Merriweather 24pt fonts, and the local encyclopedia template package under `.typst/`. It supports Linux, macOS, and native Windows on x86-64 and ARM64, with no administrator access required. Rerun the setup script after upgrading to refresh the local template.

The font licenses are in `fonts/`. [Charm source](https://github.com/google/fonts/tree/3dd78844021e948ceb633d1dcee3f7885561b5d9/ofl/charm) · [Merriweather source](https://github.com/EbenSorkin/Merriweather4/releases/tag/4.009)

## Convert and compile

```sh
uv run --locked python md_to_encyclopia.py example.md
```

This creates `example.typ` and `example.pdf` beside `example.md`. You can also pass a Markdown file outside the checkout. Relative image paths are resolved from the Markdown folder. A successful build replaces both outputs. Typst downloads the template's `@preview` packages on first use.

### Set the title and covers

Add YAML front matter at the start of the Markdown file. Use `|-` to set the title line breaks explicitly.

```yaml
---
title: |-
  On the
  Nature of
  Bremwith
covers: true
---
```

A single-line `title` wraps naturally. When `title` is omitted, the title pages use “On the Nature of Bremwith.”

With `covers: true` (the default), the illustrated front cover is followed by a blank left-hand page and a plain inner title page on the right. The artwork-only back cover always lands on the left, with a blank right-hand page before it when needed. With `covers: false`, the PDF opens with the plain inner title page and ends at the index. The body starts at printed page 1 in both layouts.

### Organize entries into parts

Set `parts: true` in the front matter. Use `#` for part titles and `##` for entries inside a part.

```markdown
---
parts: true
---

# Places

These entries follow the old roads out of Bremwith.

## The Witherwoods

## Aelstrom Spire

# People

## The Hollow King
```

Parts appear in manuscript order. Each starts on a numbered divider page with its title and optional introduction centered together vertically. Put the introduction between the `#` part heading and the first `##` entry. Longer introductions continue onto numbered pages, and the entries start on a fresh page. Entries sort alphabetically within their part. Place every `##` entry below a `#` part heading. With `parts: false` or with the setting omitted, `#` headings define entries directly.

The included `example.md` demonstrates three parts. If you already installed Typst for this checkout, run `uv run --locked python scripts/setup_typst.py` again to refresh the local template before building it.

### Paper texture

The blank pages inside the covers, inner title page, body, part dividers, and index use a light parchment texture by default. Set `use_paper_texture: false` in YAML front matter for white paper. The body, dividers, and index use antique-gold filigree on parchment and light-gray filigree on white paper. The front and back covers use the cover artwork.

The bundled `paper_texture.jpg` is VWolfdog’s `WarmParchment.jpg`, released under CC0 1.0. [Original texture](https://lpc.opengameart.org/content/parchement-textures) · [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/)

### Index references

Each top-level heading gets a bold page number in the index. Mentions in other entries add regular-weight page numbers under the same name. Matching uses the full heading text and ignores capitalization, so “the Witherwoods” matches “The Witherwoods.” Mentions in an entry’s own body and repeated references to the same page are skipped. Automatic references come from visible body prose, including lists, quotes, table cells, and link labels. Code, introductory text, and footnote definitions are excluded.

Index numbers match the printed footers. Entries beginning with “The” also get an alphabetized cross-reference, such as “Witherwoods. *See* The Witherwoods,” unless the shorter name already has its own entry. In the PDF, the cross-reference links to the full index entry.

### Compile the generated Typst source by hand

Run these commands from the repository root. Pass the generated file's directory as `--root` so its relative images resolve.

```sh
./.typst/0.15.1/typst compile --root . --font-path .typst/fonts --package-path .typst/packages example.typ example.pdf
```

On Windows, run this command in PowerShell.

```powershell
.\.typst\0.15.1\typst.exe compile --root . --font-path .typst/fonts --package-path .typst/packages example.typ example.pdf
```

### Convert to Typst only

Use `convert_md_to_typst(input_file, output_file)` from `md_to_typst.py` in Python, or run the original two-argument command. Its default template import is relative to the generated `.typ` file, so save that file beside `fantasy-encyclopedia.typ`.

```sh
uv run --locked python md_to_typst.py input.md output.typ
```

## Tests

```sh
uv run --locked python -m unittest
```
