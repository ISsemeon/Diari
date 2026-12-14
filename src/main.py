"""Голосовой дневник (lite): канал Telegram → расшифровка → файлы по дням."""
import asyncio
import os
import sys

import state
from config import audio_dir, diary_dir, load_env
from fetch import fetch_new
from transcribe import transcribe
from write import append_entries


def main() -> int:
    env = load_env()
    root = diary_dir(env)
    root.mkdir(parents=True, exist_ok=True)
    st = state.load()

    print("1/3 Забираю новые сообщения из канала…")
    entries = asyncio.run(fetch_new(int(env["CHANNEL_ID"]), st["last_id"], audio_dir(env)))
    voices = [e for e in entries if e.kind == "voice"]
    print(f"    новых: {len(entries)} (голосовых {len(voices)}, текстовых {len(entries) - len(voices)})")
    if not entries:
        print("Новых записей нет.")
        return 0

    if voices:
        print("2/3 Расшифровываю…")
    for i, e in enumerate(voices, 1):
        print(f"    [{i}/{len(voices)}] {e.dt:%d.%m %H:%M} ({e.duration_s} с)")
        try:
            t = transcribe(e.audio, env["WHISPER_MODEL"], env["WHISPER_LANG"])
            e.text = (e.text + "\n\n" + t).strip() if e.text else t
            if not e.text:
                e.error = "пустая расшифровка"
        except Exception as ex:  # один битый файл не роняет остальные
            e.error = type(ex).__name__
            print(f"      ⚠ ошибка: {ex}")

    print("3/3 Записываю…")
    files = append_entries(entries, root)
    st["last_id"] = max(e.msg_id for e in entries)
    state.save(st)
    for f in files:
        print(f"    {f}")
    print("Готово.")
    if "--no-open" not in sys.argv:
        os.startfile(root)
    return 0


if __name__ == "__main__":
    sys.exit(main())
