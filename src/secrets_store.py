"""Секреты Telegram в Windows Credential Manager (шифруется Windows, привязано к входу в систему).

На диске в открытом виде ничего не лежит. Посмотреть/удалить: Панель управления →
Диспетчер учётных данных → Учётные данные Windows → записи "voice_diary_lite".
"""
import keyring

SERVICE = "voice_diary_lite"


def get(name: str) -> str | None:
    return keyring.get_password(SERVICE, name)


def put(name: str, value: str) -> None:
    keyring.set_password(SERVICE, name, value)


def delete(name: str) -> None:
    try:
        keyring.delete_password(SERVICE, name)
    except keyring.errors.PasswordDeleteError:
        pass
