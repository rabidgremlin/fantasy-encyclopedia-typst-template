"""Convert a Markdown encyclopedia to sibling Typst and PDF files."""

import argparse
import os
import subprocess
import tempfile
from pathlib import Path

from md_to_typst import DocumentStructureError, FrontMatterError, convert_md_to_typst
from scripts.setup_typst import ROOT, TEMPLATE_IMPORT, TEMPLATE_PACKAGE, VERSION


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("markdown", type=Path, help="Path to the Markdown file")
    markdown = parser.parse_args(argv).markdown.absolute()
    if markdown.suffix.lower() != ".md" or not markdown.is_file():
        parser.error(f"expected an existing .md file: {markdown}")

    tools_dir = ROOT / ".typst"
    binary = tools_dir / VERSION / ("typst.exe" if os.name == "nt" else "typst")
    fonts = tools_dir / "fonts"
    packages = tools_dir / "packages"
    manifest = packages / TEMPLATE_PACKAGE / "typst.toml"
    if not (binary.is_file() and fonts.is_dir() and manifest.is_file()):
        parser.exit(1, "Typst setup is incomplete. Run uv run --locked python scripts/setup_typst.py.\n")

    output_typ = markdown.with_suffix(".typ")
    output_pdf = markdown.with_suffix(".pdf")
    for path in (output_typ, output_pdf):
        if path.is_dir():
            parser.exit(1, f"Output path is a directory: {path}\n")

    # Keep the staged source beside the input so its relative image paths work.
    staged_typ = None
    try:
        with tempfile.NamedTemporaryFile(dir=markdown.parent, suffix=".typ", delete=False) as source:
            staged_typ = Path(source.name)
        with tempfile.TemporaryDirectory(dir=markdown.parent) as directory:
            staged_pdf = Path(directory) / "encyclopedia.pdf"
            convert_md_to_typst(markdown, staged_typ, template_import=TEMPLATE_IMPORT)
            subprocess.run(
                [
                    binary, "compile", "--root", markdown.parent,
                    "--font-path", fonts, "--package-path", packages,
                    staged_typ, staged_pdf,
                ],
                check=True,
            )
            staged_pdf.replace(output_pdf)
            staged_typ.replace(output_typ)
    except subprocess.CalledProcessError as error:
        parser.exit(1, f"Typst compilation failed (exit code {error.returncode}).\n")
    except FrontMatterError as error:
        parser.exit(1, f"Front matter in {markdown}: {error}\n")
    except DocumentStructureError as error:
        parser.exit(1, f"Document structure in {markdown}: {error}\n")
    except (OSError, UnicodeError) as error:
        parser.exit(1, f"Could not build the encyclopedia: {error}\n")
    finally:
        if staged_typ is not None:
            staged_typ.unlink(missing_ok=True)

    print(f"Wrote {output_typ}\nWrote {output_pdf}")


if __name__ == "__main__":
    main()
