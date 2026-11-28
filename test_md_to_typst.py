import tempfile
import unittest
from pathlib import Path

from md_to_typst import FrontMatterError, convert_md_to_typst


class CoverTitleTest(unittest.TestCase):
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
        self.assertIn('= An entry #index-main("An entry")', typst)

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
                self.assertIn('= An entry #index-main("An entry")', typst)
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
