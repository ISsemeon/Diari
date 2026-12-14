"""Забор новых сообщений из канала через Telethon (вход от своего аккаунта)."""
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from telethon import TelegramClient
from telethon.sessions import StringSession
from telethon.tl.types import PeerChannel

import secrets_store as ss


@dataclass
class Entry:
    msg_id: int
    dt: datetime                 # местное время компьютера
    kind: str                    # "voice" | "text"
    text: str = ""
    audio: Path | None = None
    duration_s: int = 0
    error: str = ""
    forwarded: bool = False


async def fetch_new(channel_id: int, last_id: int, audio_dir: Path) -> list[Entry]:
    api_id, api_hash, session = ss.get("api_id"), ss.get("api_hash"), ss.get("session")
    if not (api_id and api_hash and session):
        raise SystemExit("Нет ключей или входа в Telegram — запусти setup.bat")
    client = TelegramClient(StringSession(session), int(api_id), api_hash)
    await client.connect()
    if not await client.is_user_authorized():
        await client.disconnect()
        raise SystemExit("Вход в Telegram слетел — запусти setup.bat заново")

    audio_dir.mkdir(parents=True, exist_ok=True)
    out: list[Entry] = []
    try:
        channel = await client.get_entity(PeerChannel(channel_id))
        async for msg in client.iter_messages(channel, min_id=last_id, reverse=True):
            fwd = msg.fwd_from.date if msg.fwd_from and msg.fwd_from.date else None
            dt = (fwd or msg.date).astimezone()
            if msg.voice or msg.audio:
                ext = (msg.file.ext or ".ogg") if msg.file else ".ogg"
                path = audio_dir / f"{dt:%Y-%m-%d_%H%M%S}_{msg.id}{ext}"
                if not path.exists():
                    await client.download_media(msg, file=str(path))
                dur = int(msg.file.duration or 0) if msg.file else 0
                out.append(Entry(msg.id, dt, "voice", text=msg.message or "",
                                 audio=path, duration_s=dur, forwarded=bool(fwd)))
            elif msg.message:
                out.append(Entry(msg.id, dt, "text", text=msg.message, forwarded=bool(fwd)))
    finally:
        await client.disconnect()
    return out
