import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


def _optional_int(name: str) -> int | None:
    value = os.getenv(name, "").strip()
    if not value:
        return None
    try:
        return int(value)
    except ValueError as exc:
        raise RuntimeError(f"{name} должен быть числом, сейчас: {value!r}") from exc


@dataclass(frozen=True)
class Config:
    bot_token: str
    group_id: int | None
    topic_id: int | None
    db_path: str
    invite_link: str | None = None


def load_config() -> Config:
    token = os.getenv("BOT_TOKEN", "").strip()
    if not token:
        raise RuntimeError("BOT_TOKEN не задан. Скопируй .env.example в .env и впиши токен.")
    return Config(
        bot_token=token,
        group_id=_optional_int("GROUP_ID"),
        topic_id=_optional_int("TOPIC_ID"),
        db_path=os.getenv("DB_PATH", "data/applications.db").strip() or "data/applications.db",
        invite_link=os.getenv("TESTERS_INVITE_LINK", "").strip() or None,
    )
