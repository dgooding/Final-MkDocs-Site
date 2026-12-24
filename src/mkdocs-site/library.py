"""Seed the local library without tracking published filenames in Git."""

from pathlib import Path
from shutil import copyfile


def on_config(config):
    for section in ("markdown", "backups"):
        index = Path(config.docs_dir) / section / "index.md"
        if not index.exists():
            index.parent.mkdir(parents=True, exist_ok=True)
            copyfile(Path(__file__).with_name("library") / f"{section}.md", index)
