import tempfile
import unittest
from pathlib import Path

from md_to_typst import DocumentStructureError, FrontMatterError, convert_md_to_typst


class ConverterTest(unittest.TestCase):
    def convert(self, markdown):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "input.md"
            output = source.with_suffix(".typ")
            source.write_text(markdown, encoding="utf-8")
            convert_md_to_typst(source, output)
            return output.read_text(encoding="utf-8")

    def test_single_line_title(self):
        typst = self.convert("---\ntitle: The Northern Realms\n---\n# An entry\n")
        self.assertIn('#let encyclopedia-title = [#text("The Northern Realms")]', typst)
        self.assertIn('title: encyclopedia-title,', typst)
        self.assertIn('cover-title: [#v(-90pt)#encyclopedia-title],', typst)
        self.assertIn('= An entry #index-main("An entry", target: <an-entry-index-main-an-entry>)', typst)

    def test_literal_title_preserves_line_breaks_and_punctuation(self):
        typst = self.convert(
            '---\ntitle: |-\n  A # [Guide]\n  "North" \\ South\n---\n# An entry\n'
        )
        self.assertIn(r'#text("A # [Guide]")#linebreak()#text("\"North\" \\ South")', typst)

    def test_default_title_and_leading_markdown_divider(self):
        for markdown in ("# An entry\n", "---\n\n# An entry\n", "---\n{}\n---\n# An entry\n"):
            with self.subTest(markdown=markdown):
                typst = self.convert(markdown)
                self.assertIn("On the #linebreak() Nature of #linebreak() Bremwith", typst)
                self.assertIn('= An entry #index-main("An entry", target: <an-entry-index-main-an-entry>)', typst)
        self.assertIn("#line(length: 100%)", self.convert("---\n\n# An entry\n"))

    def test_invalid_front_matter(self):
        for metadata, message in (
            ("title: [", "Invalid YAML"),
            ("- A title", "expected a YAML mapping"),
            ("title: false", "must be a nonblank string"),
            ('title: " "', "must be a nonblank string"),
            ('parts: "true"', "'parts' must be a boolean"),
            ("parts: 1", "'parts' must be a boolean"),
            ('use_paper_texture: "false"', "'use_paper_texture' must be a boolean"),
            ("use_paper_texture: null", "'use_paper_texture' must be a boolean"),
            ('covers: "false"', "'covers' must be a boolean"),
            ("covers: null", "'covers' must be a boolean"),
            ("subtitle: A field for later", "only 'title', 'parts', 'use_paper_texture', and 'covers' are supported"),
        ):
            with self.subTest(metadata=metadata), self.assertRaisesRegex(FrontMatterError, message):
                self.convert(f"---\n{metadata}\n---\n# An entry\n")

    def test_covers_default_to_true_and_can_be_disabled(self):
        markdown = "# An entry\n"
        default = self.convert(markdown)
        self.assertIn("covers: true,", default)
        self.assertEqual(self.convert("---\ncovers: true\n---\n" + markdown), default)
        self.assertEqual(
            self.convert("---\ncovers: false\n---\n" + markdown),
            default.replace("covers: true,", "covers: false,"),
        )

    def test_paper_texture_defaults_to_true_and_can_be_disabled(self):
        markdown = "# An entry\n"
        default = self.convert(markdown)
        self.assertIn("use-paper-texture: true,", default)
        self.assertEqual(self.convert("---\nuse_paper_texture: true\n---\n" + markdown), default)
        self.assertEqual(
            self.convert("---\nuse_paper_texture: false\n---\n" + markdown),
            default.replace("use-paper-texture: true,", "use-paper-texture: false,"),
        )

    def test_parts_keep_manuscript_order_and_sort_entries_within_each_part(self):
        typst = self.convert(
            '---\nparts: true\n---\nBook preface.\n\n# Zoology\n\nPart preface.\n\n'
            '## Wolves\n\n### Hunting\n\n## Badgers\n\nSee Wolves and Agate.\n\n'
            '# Alchemy\n\n## Agate\n\n# Empty\n'
        )
        markers = (
            'Book preface.', '#encyclopedia-part("Zoology", intro: [', 'Part preface.',
            '= Badgers #index-main', '= Wolves #index-main', '== Hunting',
            '#encyclopedia-part("Alchemy")', '= Agate #index-main', '#encyclopedia-part("Empty")',
        )
        positions = [typst.index(marker) for marker in markers]
        self.assertEqual(positions, sorted(positions))
        self.assertRegex(typst, r'Part preface\.\s*\]\)\s*= Badgers')
        self.assertEqual(typst.count('Part preface.'), 1)
        self.assertIn('#index-mention("Agate");', typst)
        self.assertNotIn('#index-main("Zoology"', typst)
        self.assertNotIn('#index-main("Hunting"', typst)

    def test_parts_have_distinct_anchors_for_repeated_entry_names(self):
        typst = self.convert('---\nparts: true\n---\n# First\n\n## Gate\n\n# Second\n\n## Gate\n')
        for ordinal in (1, 2):
            self.assertIn(f'index-main("Gate", target: <part-entry-{ordinal}-gate>)', typst)

    def test_parts_support_setext_headings(self):
        typst = self.convert('---\nparts: true\n---\nPlaces\n======\n\nThe Gate\n--------\n')
        self.assertIn('#encyclopedia-part("Places")', typst)
        self.assertIn('= The Gate #index-main("The Gate",', typst)

    def test_part_intro_uses_document_footnotes_and_markdown_blocks(self):
        typst = self.convert(
            '---\nparts: true\n---\n# Places\n\nRead the [guide](https://example.org)[^1].\n\n'
            '- Bring a map.\n- Carry a light.\n\n'
            '[^2]: A note for the entry.\n\n## The Gate\n\nThe path is steep[^2].\n\n'
            '[^1]: A note for the introduction.\n'
        )
        intro, entry = typst.split('= The Gate #index-main', 1)
        intro = intro.split('#encyclopedia-part("Places", intro: [', 1)[1]
        self.assertIn('#link("https://example.org")[guide];', intro)
        self.assertIn('#footnote[A note for the introduction.]', ' '.join(intro.split()))
        self.assertRegex(intro, r'- Bring a map\.\s+- Carry a light\.')
        self.assertIn('#footnote[A note for the entry.]', ' '.join(entry.split()))

    def test_h2_entry_requires_a_part(self):
        with self.assertRaisesRegex(DocumentStructureError, 'Add an H1 part heading'):
            self.convert('---\nparts: true\n---\n## Stray entry\n\n# A part\n')

    def test_parts_false_preserves_flat_output(self):
        markdown = '# Zebra\n\n## A subsection\n\n# Ant\n'
        self.assertEqual(self.convert('---\nparts: false\n---\n' + markdown), self.convert(markdown))

    def test_index_mentions_use_the_full_heading_and_prefer_longer_names(self):
        typst = self.convert(
            "The Witherwoods in the introduction.\n\n"
            "# The Witherwoods\n\nSelf-mention of the Witherwoods.\n\n"
            "# The Witherwoods Gate\n\nThe Witherwoods Gate is here.\n\n"
            "# Elsewhere\n\nTHE WITHERWOODS GATE overlooks the Witherwoods.\n\n"
            "Witherwoods, the Witherwoodsman, and xthe Witherwoods are near misses.\n"
        )
        self.assertEqual(typst.count('#index-mention("The Witherwoods Gate");'), 1)
        self.assertEqual(typst.count('#index-mention("The Witherwoods");'), 1)
        self.assertIn('<the-witherwoods-index-main-the-witherwoods>', typst)

    def test_index_mentions_in_rendered_prose(self):
        typst = self.convert(
            "# The Witherwoods\n\nAn entry.\n\n"
            "# Elsewhere\n\nThe **Witherwoods**.\n\n"
            "The\nWitherwoods.\n\n"
            "- the Witherwoods\n\n"
            "> [The Witherwoods](https://example.com)\n\n"
            "| The Witherwoods | Other |\n| --- | --- |\n| Other | The Witherwoods |\n"
        )
        self.assertEqual(typst.count('#index-mention("The Witherwoods");'), 6)
        self.assertIn('#strong[Witherwoods#index-mention("The Witherwoods");]', typst)
        self.assertIn('#link("https://example.com")[The Witherwoods#index-mention("The Witherwoods");];', typst)

    def test_formatted_heading_uses_its_full_text_as_the_index_key(self):
        typst = self.convert("# The **Witherwoods**\n\n# Elsewhere\n\nThe Witherwoods. The other forest.\n")
        self.assertIn('= The #strong[Witherwoods] #index-main("The Witherwoods",', typst)
        self.assertEqual(typst.count('#index-mention("The Witherwoods");'), 1)
        self.assertNotIn('#index-mention("The");', typst)

    def test_index_mentions_skip_headings_and_excluded_spans(self):
        typst = self.convert(
            "# The Witherwoods\n\nAn entry.\n\n"
            "# Elsewhere\n\n## The Witherwoods\n\n"
            "`The Witherwoods` and ![The Witherwoods](image.png).\n\n"
            "[Link](<https://example.test/The Witherwoods>) and The `path` Witherwoods.\n\n"
            "```text\nThe Witherwoods\n```\n\n"
            "A note[^1].\n\n[^1]: The Witherwoods\n"
        )
        self.assertNotIn('#index-mention("The Witherwoods");', typst)
