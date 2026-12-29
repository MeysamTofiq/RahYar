"""Build a complete portable folder from explicitly selected public resources."""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

import PySide6

EXCLUDED = "numpy scipy pandas PIL matplotlib tkinter PyQt6 PyQt5 PySide6.QtQuick PySide6.QtQml PySide6.QtWebEngineWidgets PySide6.QtWebEngineCore win32com IPython pytest lxml jupyter notebook".split()
MAP_FILES = ("atlas.db", "buildings.db", "areas.json", "cities.json", "rasht.json")
DOCUMENTS = (
    "README.md",
    "README.en.md",
    "README.txt",
    "README.en.txt",
    "NOTICE.md",
    "BUILD.md",
)


def prune_runtime(target):
    """Drop unused PDF/virtual-keyboard plugins and their unrelated QML runtimes."""
    unused = (
        "plugins/imageformats/qpdf.dll",
        "plugins/platforminputcontexts/qtvirtualkeyboardplugin.dll",
        "Qt6Pdf.dll", "Qt6Qml.dll", "Qt6QmlMeta.dll", "Qt6QmlModels.dll",
        "Qt6QmlWorkerScript.dll", "Qt6Quick.dll", "Qt6VirtualKeyboard.dll",
    )
    for relative in unused:
        path = Path(target) / "_internal/PySide6" / relative
        if path.is_file():
            path.unlink()


def build(output, language):
    if sys.platform != "win32":
        raise RuntimeError("Build the Windows executable on Windows.")
    root = Path(__file__).resolve().parents[1]
    data = root / "RahYar"
    for name in MAP_FILES:
        if not (data / name).is_file():
            raise FileNotFoundError(
                f"Missing {data / name}. Download the release map-data archive first."
            )
    output = Path(output).resolve()
    work = root / ".rsh_work" if (root / ".rsh_work").is_dir() else root / ".build"
    work.mkdir(exist_ok=True)
    translation = Path(PySide6.__file__).parent / "translations" / "qtbase_fa.qm"
    if not translation.is_file():
        raise FileNotFoundError(translation)
    args = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--log-level=WARN",
        "--windowed",
        "--onedir",
        "--noupx",
        "--distpath",
        str(output),
        "--workpath",
        str(work / "build"),
        "--specpath",
        str(work),
        "--icon",
        str(root / "assets" / "RahYar.ico"),
        "--name",
        "RahYar",
        "--add-data",
        f"{translation};PySide6/translations",
    ]
    for module in EXCLUDED:
        args.extend(("--exclude-module", module))
    args.append(str(root / "start_rahyar.py"))
    subprocess.run(args, cwd=root, check=True)
    target = output / "RahYar"
    prune_runtime(target)
    for name in MAP_FILES:
        shutil.copy2(data / name, target / name)
    for name in DOCUMENTS:
        source = data / name if (data / name).is_file() else root / name
        shutil.copy2(source, target / name)
    for name in ("docs", "licenses"):
        source = data / name if (data / name).is_dir() else root / name
        shutil.copytree(source, target / name, dirs_exist_ok=True)
    (target / "language.json").write_text(
        json.dumps({"language": language}) + "\n", encoding="utf-8"
    )
    print(f"Complete portable application: {target}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("dist"))
    parser.add_argument("--lang", choices=("fa", "en"), default="fa")
    options = parser.parse_args()
    build(options.output, options.lang)
