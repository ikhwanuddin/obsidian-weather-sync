#!/usr/bin/env python3
"""Add today's Open-Meteo weather tags to the existing daily note."""

from __future__ import annotations

import json
import logging
import os
import re
import subprocess
import sys
import tempfile
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from open_meteo import sync_weather


TIME_ZONE = ZoneInfo("Europe/London")
TEMPLATE_WEATHER = {"Sunny", "Hot", "Cold", "Cloudy", "Rainy", "Freezing", "Snowy"}
# Location and local paths live in the git-ignored config.json (see config.example.json).
CONFIG = json.loads((Path(__file__).resolve().parent / "config.json").read_text(encoding="utf-8"))
VAULT_DIR = Path(CONFIG["vault_dir"])
LOG = logging.getLogger("obsidian-weather")


def note_path(day: date) -> Path:
    return (
        VAULT_DIR
        / "Daily Journal"
        / str(day.year)
        / f"{day.month:02d} {day.strftime('%B')}"
        / f"{day.isoformat()}.md"
    )


def merge_weather_tags(frontmatter: str, tags: list[str]) -> str:
    section = re.compile(r"^weather:\r?\n(?:[ \t]+[^\r\n]*(?:\r?\n|$))*", re.MULTILINE)
    existing = section.search(frontmatter)
    values = []
    if existing:
        values = re.findall(r"^[ \t]+-[ \t]+([^\r\n]+)$", existing.group(0), re.MULTILINE)
    # The daily template lists every option; that is a menu, not observed weather.
    if set(values) == TEMPLATE_WEATHER:
        values = []
    for tag in tags:
        if tag not in values:
            values.append(tag)
    block = "weather:\n" + "\n".join(f"  - {tag}" for tag in values)
    if existing:
        return section.sub(block + "\n", frontmatter, count=1)
    workmode = re.compile(r"^workmode:", re.MULTILINE)
    if workmode.search(frontmatter):
        return workmode.sub(block + "\nworkmode:", frontmatter, count=1)
    return frontmatter.rstrip() + "\n" + block


def write_note(path: Path, text: str) -> None:
    # Go through Obsidian (vault-write) so YAOS sync sees a normal edit, not a disk write.
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", suffix=".md", delete=False) as f:
        f.write(text)
    subprocess.run(
        [CONFIG["vault_write"], str(path.relative_to(VAULT_DIR)), f.name],
        env={**os.environ, "VAULT_HOST": "local"},
        check=True,
        stdout=subprocess.DEVNULL,
    )
    os.unlink(f.name)


def main() -> int:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        stream=sys.stdout,
    )
    day = datetime.now(TIME_ZONE).date()
    path = note_path(day)
    try:
        if not path.is_file():
            raise FileNotFoundError(f"Daily note does not exist: {path}")
        tags = sync_weather(day, CONFIG["latitude"], CONFIG["longitude"])
        if tags:
            original = path.read_text(encoding="utf-8")
            match = re.match(r"^(---\r?\n)([\s\S]*?)(\r?\n---(?:\r?\n|$))", original)
            if not match:
                raise RuntimeError(f"Daily note has no YAML frontmatter: {path.name}")
            frontmatter = merge_weather_tags(match.group(2), tags)
            updated = match.group(1) + frontmatter + match.group(3) + original[match.end():]
            if updated != original:
                write_note(path, updated)
        LOG.info("Open-Meteo checked %s: observed=%s", day.isoformat(), tags)
        return 0
    except Exception as error:
        LOG.error("%s", error)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
