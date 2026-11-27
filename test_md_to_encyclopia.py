import io
import os
import subprocess
import tempfile
import unittest
from contextlib import redirect_stderr
from pathlib import Path
from unittest.mock import patch

import md_to_encyclopia


class EncyclopediaBuildTest(unittest.TestCase):
    def test_failed_compile_preserves_outputs_and_removes_staging_files(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            tools = root / ".typst"
            binary = tools / md_to_encyclopia.VERSION / ("typst.exe" if os.name == "nt" else "typst")
            binary.parent.mkdir(parents=True)
            binary.touch()
            (tools / "fonts").mkdir()
            package = tools / "packages" / md_to_encyclopia.TEMPLATE_PACKAGE
            package.mkdir(parents=True)
            (package / "typst.toml").touch()

            source_dir = root / "Source files"
            source_dir.mkdir()
            markdown = source_dir / "My World.md"
            markdown.write_text("# An entry\n\nSome new text.\n", encoding="utf-8")
            typst = markdown.with_suffix(".typ")
            pdf = markdown.with_suffix(".pdf")
            typst.write_bytes(b"Previous Typst output")
            pdf.write_bytes(b"Previous PDF output")

            def fail_compile(command, *, check):
                self.assertTrue(check)
                staged_typst, staged_pdf = command[-2:]
                self.assertEqual(staged_typst.parent, source_dir)
                self.assertIn("Some new text.", staged_typst.read_text(encoding="utf-8"))
                staged_pdf.write_bytes(b"Incomplete PDF")
                raise subprocess.CalledProcessError(1, command)

            with (
                patch.object(md_to_encyclopia, "ROOT", root),
                patch.object(md_to_encyclopia.subprocess, "run", side_effect=fail_compile),
                redirect_stderr(io.StringIO()) as stderr,
                self.assertRaises(SystemExit) as failure,
            ):
                md_to_encyclopia.main([str(markdown)])

            self.assertEqual(failure.exception.code, 1)
            self.assertIn("Typst compilation failed", stderr.getvalue())
            self.assertEqual(typst.read_bytes(), b"Previous Typst output")
            self.assertEqual(pdf.read_bytes(), b"Previous PDF output")
            self.assertEqual(set(source_dir.iterdir()), {markdown, typst, pdf})
