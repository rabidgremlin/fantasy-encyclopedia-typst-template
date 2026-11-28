import tempfile
import unittest
from pathlib import Path

from md_to_typst import FrontMatterError, convert_md_to_typst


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
        self.assertIn('#v(-90pt)#text("The Northern Realms")', typst)
        self.assertNotIn("title: The Northern Realms", typst)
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
            ("subtitle: A field for later", "only the 'title' field is supported"),
        ):
            with self.subTest(metadata=metadata), self.assertRaisesRegex(FrontMatterError, message):
                self.convert(f"---\n{metadata}\n---\n# An entry\n")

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
