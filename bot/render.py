from html import escape

from .db import ACCEPTED, PENDING, REJECTED, Application
from .questions import QUESTIONS

STATUS_TEXT = {
    PENDING: "⏳ На рассмотрении",
    ACCEPTED: "✅ Принята",
    REJECTED: "❌ Отклонена",
}
STATUS_EMOJI = {PENDING: "⏳", ACCEPTED: "✅", REJECTED: "❌"}


def contact_line(user_id: int, username: str | None, full_name: str) -> str:
    name = escape(full_name)
    if username:
        return f"@{escape(username)} ({name})"
    # Без юзернейма — ссылка на профиль по ID
    return f'<a href="tg://user?id={user_id}">{name}</a> (юзернейма нет)'


def answers_block(answers: dict[str, str]) -> str:
    return "\n".join(f"<b>{escape(q.label)}:</b> {escape(answers.get(q.key, '—'))}" for q in QUESTIONS)


def render_application(app: Application) -> str:
    lines = [
        f"📝 <b>Заявка #{app.id} на тестера SukaRise</b>",
        "",
        f"👤 <b>Связь:</b> {contact_line(app.user_id, app.username, app.full_name)}",
        f"🆔 <b>ID:</b> <code>{app.user_id}</code>",
        "",
        answers_block(app.answers),
        "",
        f"🕒 {escape(app.created_at)}",
        f"<b>Статус:</b> {STATUS_TEXT[app.status]}",
    ]
    if app.reviewer:
        lines.append(f"<b>Рассмотрел:</b> {escape(app.reviewer)}")
    return "\n".join(lines)


def topic_name(app: Application) -> str:
    who = f"@{app.username}" if app.username else app.full_name
    return f"{STATUS_EMOJI[app.status]} #{app.id} {who}"[:128]
