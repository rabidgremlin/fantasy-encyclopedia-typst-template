"""Install Typst and the template fonts into the project's .typst directory."""

import platform
import shutil
import tarfile
import tempfile
import zipfile
from pathlib import Path
from urllib.request import urlopen

VERSION = "0.15.1"
ROOT = Path(__file__).resolve().parents[1]
PLATFORMS = {
    "Linux": ("unknown-linux-musl", ".tar.xz", "typst"),
    "Darwin": ("apple-darwin", ".tar.xz", "typst"),
    "Windows": ("pc-windows-msvc", ".zip", "typst.exe"),
}
ARCHITECTURES = {
    "x86_64": "x86_64",
    "amd64": "x86_64",
    "arm64": "aarch64",
    "aarch64": "aarch64",
}


def main():
    system, machine = platform.system(), platform.machine().lower()
    if system not in PLATFORMS or machine not in ARCHITECTURES:
        raise SystemExit(f"Unsupported Typst platform ({system}, {machine}).")

    target, extension, executable = PLATFORMS[system]
    asset = f"typst-{ARCHITECTURES[machine]}-{target}"
    tools_dir = ROOT / ".typst"
    install_dir = tools_dir / VERSION
    install_dir.mkdir(parents=True, exist_ok=True)
    binary = install_dir / executable

    if not binary.is_file():
        url = f"https://github.com/typst/typst/releases/download/v{VERSION}/{asset}{extension}"
        with tempfile.TemporaryDirectory(dir=install_dir) as directory:
            archive = Path(directory) / f"{asset}{extension}"
            staged = Path(directory) / executable
            with urlopen(url, timeout=60) as source, archive.open("wb") as dest:
                shutil.copyfileobj(source, dest)

            member = f"{asset}/{executable}"
            if extension == ".zip":
                with zipfile.ZipFile(archive) as package:
                    with package.open(member) as source, staged.open("wb") as dest:
                        shutil.copyfileobj(source, dest)
            else:
                with tarfile.open(archive) as package:
                    info = package.getmember(member)
                    if not info.isfile():
                        raise ValueError(f"Expected a regular file at {member}")
                    with package.extractfile(info) as source, staged.open("wb") as dest:
                        shutil.copyfileobj(source, dest)
                staged.chmod(0o755)
            staged.replace(binary)

    shutil.copytree(ROOT / "fonts", tools_dir / "fonts", dirs_exist_ok=True)
    print(f"Typst {VERSION} is ready at {binary}")


if __name__ == "__main__":
    main()
