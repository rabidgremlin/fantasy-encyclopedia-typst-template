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
uv run --locked python md_to_encyclopia.py "notes/My World.md"
```

This creates `My World.typ` and `My World.pdf` beside the Markdown, even when it lives outside the checkout. Relative image paths are resolved from the Markdown folder. A successful build replaces both outputs. Typst downloads the template's `@preview` packages on first use.

### Compile the generated Typst source by hand

Run these commands from the repository root. Pass the generated file's directory as `--root` so its relative images resolve.

```sh
./.typst/0.15.1/typst compile --root notes --font-path .typst/fonts --package-path .typst/packages "notes/My World.typ" "notes/My World.pdf"
```

On Windows, run this command in PowerShell.

```powershell
.\.typst\0.15.1\typst.exe compile --root notes --font-path .typst/fonts --package-path .typst/packages "notes/My World.typ" "notes/My World.pdf"
```

### Convert to Typst only

Use `convert_md_to_typst(input_file, output_file)` from `md_to_typst.py` in Python, or run the original two-argument command. Its default template import is relative to the generated `.typ` file, so save that file beside `fantasy-encyclopedia.typ`.

```sh
uv run --locked python md_to_typst.py input.md output.typ
```

To compile the included `example.typ`, run the manual compile command with `--root .`, `example.typ` as the input, and `example.pdf` as the output.

## Tests

```sh
uv run --locked python -m unittest
```
