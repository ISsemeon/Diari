"""Дописывает записи в <папка дневника>/ГГГГ-ММ-ДД.txt (обычный текст, открывается Блокнотом)."""
from collections import defaultdict
from pathlib import Path

from fetch import Entry


def _block(e: Entry, root: Path) -> str:
    if e.kind == "voice":
        m, s = divmod(e.duration_s, 60)
        head = f"🎙 {e.dt:%H:%M}  ({m}:{s:02d})"
        rel = str(e.audio.relative_to(root)) if e.audio else "?"
        body = f"[не расшифровано, аудио: {rel} — {e.error}]" if e.error else f"{e.text}\n\n(аудио: {rel})"
    else:
        head = f"✍ {e.dt:%H:%M}"
        body = e.text
    if e.forwarded:
        head += "  ↪ переслано"
    return f"\n{head}\n{'-' * 30}\n{body}\n"


def append_entries(entries: list[Entry], root: Path) -> list[Path]:
    by_day: dict[str, list[Entry]] = defaultdict(list)
    for e in sorted(entries, key=lambda x: x.dt):
        by_day[f"{e.dt:%Y-%m-%d}"].append(e)
    files = []
    for day, items in sorted(by_day.items()):
        path = root / f"{day}.txt"
        new = not path.exists()
        # utf-8-sig: старый Блокнот иначе может показать кракозябры
        with path.open("a", encoding="utf-8-sig" if new else "utf-8") as f:
            if new:
                f.write(f"{day}\n{'=' * 30}\n")
            for e in items:
                f.write(_block(e, root))
        files.append(path)
    return files
