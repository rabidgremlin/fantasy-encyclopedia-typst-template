# fantasy-encyclopedia-typst-template

A Typst template and Markdown converter for fantasy encyclopedias, RPG campaigns, and worldbuilding.

## Setup

Install [uv](https://docs.astral.sh/uv/getting-started/installation/) and run these commands from the repository root.

```sh
uv sync --locked
uv run --locked python scripts/setup_typst.py
```

uv manages Python 3.12 and the converter's dependencies. The setup script downloads Typst 0.15.1 and copies the bundled Charm and Merriweather 24pt fonts into `.typst/`. It supports Linux, macOS, and native Windows on x86-64 and ARM64, with no administrator access required.

The font licenses are in `fonts/`. [Charm source](https://github.com/google/fonts/tree/3dd78844021e948ceb633d1dcee3f7885561b5d9/ofl/charm) · [Merriweather source](https://github.com/EbenSorkin/Merriweather4/releases/tag/4.009)

## Convert and compile

Keep the generated `.typ` file beside `fantasy-encyclopedia.typ` so its relative template import resolves.

```sh
uv run --locked python md_to_typst.py input.md output.typ
```

On Linux and macOS, compile with the project-local CLI and fonts.

```sh
./.typst/0.15.1/typst compile --font-path .typst/fonts output.typ output.pdf
```

On Windows, run this command in PowerShell.

```powershell
.\.typst\0.15.1\typst.exe compile --font-path .typst/fonts output.typ output.pdf
```

To compile the included sample, use `example.typ` as the input and `example.pdf` as the output. Typst downloads the template's `@preview` packages on first use.

## Tests

```sh
uv run --locked python -m unittest
```
