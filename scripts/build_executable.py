#!/usr/bin/env python3
from __future__ import annotations

import argparse
import importlib.util
import os
import platform
import shutil
import stat
import subprocess
import sys
import tempfile
import zipapp
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
DIST_DIR = REPO_ROOT / "dist"


def default_binary_name() -> str:
    sys_name = platform.system().lower()
    machine = platform.machine().lower()
    arch = "arm64" if machine in ("aarch64", "arm64") else "x64"
    if sys_name == "windows":
        return f"dsa-search-engine-windows-{arch}"
    if sys_name == "darwin":
        return f"dsa-search-engine-macos-{arch}"
    return f"dsa-search-engine-linux-{arch}"


def build_zipapp() -> Path:
    DIST_DIR.mkdir(parents=True, exist_ok=True)
    out_pyz = DIST_DIR / "dsa-search-engine.pyz"

    with tempfile.TemporaryDirectory() as tmp:
        stage = Path(tmp) / "app"
        shutil.copytree(REPO_ROOT / "src" / "search_engine", stage / "search_engine")
        shutil.copytree(REPO_ROOT / "dataset" / "docs", stage / "dataset" / "docs")
        (stage / "__main__.py").write_text(
            "from search_engine.cli_entry import run\nraise SystemExit(run())\n",
            encoding="utf-8",
        )
        zipapp.create_archive(
            stage,
            target=out_pyz,
            interpreter="/usr/bin/env python3",
            compressed=True,
        )

    mode = out_pyz.stat().st_mode
    out_pyz.chmod(mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    print(f"Built zipapp: {out_pyz}")
    return out_pyz


def build_pyinstaller(binary_name: str) -> Path:
    DIST_DIR.mkdir(parents=True, exist_ok=True)
    sep = ";" if os.name == "nt" else ":"
    dataset_docs = REPO_ROOT / "dataset" / "docs"
    add_data_arg = f"{dataset_docs}{sep}dataset/docs"

    cmd = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--clean",
        "--onefile",
        "--name",
        binary_name,
        "--paths",
        str(REPO_ROOT / "src"),
        "--add-data",
        add_data_arg,
        str(REPO_ROOT / "main.py"),
    ]
    subprocess.run(cmd, cwd=str(REPO_ROOT), check=True)

    exe_suffix = ".exe" if os.name == "nt" else ""
    built_path = DIST_DIR / f"{binary_name}{exe_suffix}"
    if not built_path.exists():
        raise FileNotFoundError(f"Expected output at {built_path}")
    print(f"Built executable: {built_path}")
    return built_path


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--target",
        choices=("auto", "zipapp", "pyinstaller"),
        default="auto",
    )
    parser.add_argument(
        "--name",
        default=default_binary_name(),
    )
    args = parser.parse_args()

    build_zipapp()

    has_pyinstaller = (
        shutil.which("pyinstaller") is not None
        or importlib.util.find_spec("PyInstaller") is not None
    )

    if args.target == "pyinstaller" or (args.target == "auto" and has_pyinstaller):
        build_pyinstaller(args.name)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
