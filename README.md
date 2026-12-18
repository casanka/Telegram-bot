# SukaRise — бот заявок в тестеры

Telegram-бот: человек отвечает на 7 вопросов, заявка падает в группу с темами
(по отдельной теме на каждую заявку), там видно его @юзернейм для связи.
Админы группы жмут **✅ Принять / ❌ Отклонить** — бот сам пишет человеку о решении
и ставит статус в названии темы.

## Что умеет
- Анкета: имя, возраст, игровой ник, устройство, опыт, время в день, мотивация.
  Вопросы правятся в `bot/questions.py`.
- Перед отправкой человек видит свою анкету и может заполнить её заново или отменить.
- Одна активная заявка на человека, пока её не рассмотрят.
- В заявке: @юзернейм (если его нет — кликабельная ссылка на профиль) и Telegram ID.
- Кнопки «Принять/Отклонить» работают только для админов группы.
- `/chatid` в группе или теме выдаёт ID, который нужно вписать в `.env`.

## Настройка группы
1. Создай группу, в настройках включи **Темы** (Topics).
2. Добавь бота в группу и сделай админом с правом **«Управление темами»**.
3. Напиши в группе `/chatid` — бот ответит ID группы (`-100...`). Впиши его в `GROUP_ID`.
4. Если нужно, чтобы все заявки шли в одну тему, а не каждая в свою — напиши `/chatid`
   внутри этой темы и впиши ID темы в `TOPIC_ID`.

## Запуск
```bash
cp .env.example .env      # впиши BOT_TOKEN и GROUP_ID
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
python -m bot
```

Или через Docker:
```bash
docker compose up -d --build
```

## Хостинг
Боту нужен сервер, который работает 24/7 (бот работает через polling, домен и вебхук не нужны).

| Вариант | Цена | Комментарий |
|---|---|---|
| **Любой дешёвый VPS** (Hetzner, Aeza, Timeweb и т.п.) | ~3–5 €/мес | Рекомендую. Ubuntu + Docker или systemd, полный контроль. |
| **Oracle Cloud Always Free** | бесплатно | Бесплатный VPS навсегда, но регистрация требует карту и иногда капризна. |
| **Railway / Fly.io** | от ~5 $/мес | Деплой из GitHub в пару кликов, но для SQLite нужен подключённый volume. |

### SillyDev (или любая панель Pterodactyl)
1. Создай сервер с яйцом **Python** (версия 3.10+).
2. В **Files** загрузи и распакуй архив с `main.py`, `requirements.txt`, `bot/` и `.env`.
3. В **Startup** поставь файл запуска `main.py` (и файл зависимостей `requirements.txt`, если такое поле есть).
4. **Console** → Start. В логе должно появиться `Start polling`.

### На VPS (Ubuntu) через systemd
```bash
sudo apt update && sudo apt install -y python3-venv git
sudo git clone https://github.com/casanka/Telegram-bot /opt/sukarise-bot
cd /opt/sukarise-bot
sudo python3 -m venv .venv && sudo .venv/bin/pip install -r requirements.txt
sudo cp .env.example .env && sudo nano .env
sudo cp deploy/sukarise-bot.service /etc/systemd/system/
sudo systemctl daemon-reload && sudo systemctl enable --now sukarise-bot
journalctl -u sukarise-bot -f   # логи
```

> Токен бота храни только в `.env` на сервере — не коммить его и не отправляй в чаты.
> Если токен утёк — перевыпусти его в @BotFather (`/revoke`).
