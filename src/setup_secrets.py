"""Одноразовая настройка: ключи API, вход в Telegram, выбор канала и папки.

Секреты уходят в Windows Credential Manager. В config.env — только id канала и папка.
"""
import asyncio
import re
from pathlib import Path

from telethon import TelegramClient
from telethon.errors import ApiIdInvalidError
from telethon.sessions import StringSession
from telethon.tl.types import Channel

import secrets_store as ss
from config import CONFIG_FILE, STATE_FILE, default_diary_dir, load_env


def ask_keys() -> tuple[int, str]:
    old_id, old_hash = ss.get("api_id"), ss.get("api_hash")
    if old_id and old_hash:
        if input("Ключи API уже сохранены. Ввести заново? [y/N] ").strip().lower() != "y":
            return int(old_id), old_hash
    print("Ключи берутся на https://my.telegram.org → API development tools (см. ИНСТРУКЦИЯ.txt).")
    while True:
        api_id = input("api_id (число): ").strip()
        if api_id.isdigit():
            break
        print("  нужно число")
    while True:
        api_hash = input("api_hash (вставь правой кнопкой мыши и Enter): ").strip().lower()
        if re.fullmatch(r"[0-9a-f]{32}", api_hash):
            break
        print(f"  api_hash — это 32 символа (цифры и буквы a-f), а вставилось {len(api_hash)}. Скопируй ещё раз.")
    ss.put("api_id", api_id)
    ss.put("api_hash", api_hash)
    return int(api_id), api_hash


def ask_folder() -> Path:
    try:
        cur = Path(load_env()["DIARY_DIR"])
    except (SystemExit, KeyError):
        cur = default_diary_dir()
    p = input(f"\nПапка для дневника [Enter = {cur}]: ").strip().strip('"')
    path = Path(p) if p else cur
    path.mkdir(parents=True, exist_ok=True)
    return path


async def login_and_pick(api_id: int, api_hash: str):
    client = TelegramClient(StringSession(), api_id, api_hash)
    print("\nВход в Telegram: номер в формате +7…/+39…, потом код, который придёт в Telegram.")
    await client.start()
    ss.put("session", client.session.save())
    me = await client.get_me()
    print(f"\nВошла/вошёл как: {me.first_name}")

    chans = [d for d in await client.get_dialogs()
             if isinstance(d.entity, Channel) and d.entity.broadcast and d.entity.creator]
    await client.disconnect()
    if not chans:
        print("Не нашёл твоих каналов. Создай приватный канал (например «Дневник») и запусти setup ещё раз.")
        return None
    print("\nТвои каналы:")
    for i, d in enumerate(chans, 1):
        print(f"  {i}. {d.name}")
    while True:
        n = input("Номер канала для дневника: ").strip()
        if n.isdigit() and 1 <= int(n) <= len(chans):
            return chans[int(n) - 1]


def main() -> None:
    api_id, api_hash = ask_keys()
    try:
        ch = asyncio.run(login_and_pick(api_id, api_hash))
    except ApiIdInvalidError:
        for k in ("api_id", "api_hash"):
            ss.delete(k)
        print("\nTelegram не принял ключи: api_id и api_hash не подходят друг к другу.\n"
              "Открой my.telegram.org → API development tools, скопируй оба ещё раз\n"
              "с одной страницы и запусти setup.bat заново.")
        return
    if ch is None:
        return
    folder = ask_folder()
    try:
        old_ch = load_env().get("CHANNEL_ID")
    except SystemExit:
        old_ch = None
    if old_ch and old_ch != str(ch.entity.id):  # другой канал — забирать с начала
        STATE_FILE.unlink(missing_ok=True)
    CONFIG_FILE.write_text(
        "# не секрет\n"
        f"CHANNEL_ID={ch.entity.id}\nCHANNEL_NAME={ch.name}\nDIARY_DIR={folder}\n"
        "# модель расшифровки: turbo (точнее) или small (быстрее на слабом компе)\n"
        "WHISPER_MODEL=turbo\nWHISPER_LANG=ru\n",
        encoding="utf-8")
    print(f"\nГотово. Канал «{ch.name}», папка {folder}.\nТеперь запускай ярлык «Дневник» на рабочем столе.")


if __name__ == "__main__":
    main()
