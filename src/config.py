"""Пути и настройки. Секреты здесь не хранятся — см. secrets_store.py."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STATE_FILE = ROOT / "state.json"
CONFIG_FILE = ROOT / "config.env"


def load_env() -> dict[str, str]:
    if not CONFIG_FILE.exists():
        raise SystemExit("Нет config.env — сначала запусти setup.bat")
    env = {}
    for line in CONFIG_FILE.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            env[k.strip()] = v.strip()
    env.setdefault("WHISPER_MODEL", "turbo")
    env.setdefault("WHISPER_LANG", "ru")
    return env


def diary_dir(env: dict[str, str]) -> Path:
    return Path(env["DIARY_DIR"])


def audio_dir(env: dict[str, str]) -> Path:
    return diary_dir(env) / "audio"


def default_diary_dir() -> Path:
    """Папка «Документы» (учитывает перенос в OneDrive) / Дневник."""
    try:
        import os
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                            r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders") as k:
            docs = Path(os.path.expandvars(winreg.QueryValueEx(k, "Personal")[0]))
    except OSError:
        docs = Path.home() / "Documents"
    return docs / "Дневник"
