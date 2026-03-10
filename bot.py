import os
import json
import logging
from datetime import datetime, timedelta
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, filters, ContextTypes

logging.basicConfig(level=logging.INFO)

TOKEN    = os.environ.get("BOT_TOKEN")  # задаётся через переменные окружения на сервере
OWNER_ID = 277398871   # ты — всегда получаешь заказы
ADMIN_ID = 277398871   # заменить на ID админа когда будет

# Простое хранилище заказов в памяти (сбрасывается при рестарте)
# Для постоянного хранения позже подключим БД
orders = []

def save_order(data: dict):
    data["received_at"] = datetime.now().isoformat()
    orders.append(data)

def format_order(data: dict) -> str:
    extras = ", ".join(data.get("extras", [])) or "—"
    msg = (
        f"🌸 *НОВЫЙ ЗАКАЗ {data.get('order', '')}*\n\n"
        f"💐 Букет: {data.get('bouquet', '—')}\n"
        f"🔢 Количество: {data.get('qty', 1)}\n"
        f"🎁 Добавки: {extras}\n"
        f"💰 Сумма: ₹{data.get('total', 0):,}\n\n"
        f"👤 Получатель: {data.get('recipient', '—')}\n"
        f"📍 Адрес: {data.get('address', '—')}\n"
        f"📱 Телефон: {data.get('phone', '—')}\n"
        f"⏰ Время: {data.get('time', '—')}\n"
        f"💳 Оплата: {data.get('payment', '—')}\n"
    )
    if data.get("message"):
        msg += f"💌 Открытка: {data['message']}\n"
    msg += f"\n🕐 Принят: {data.get('received_at', '—')[:16].replace('T', ' ')}"
    return msg

# Обработка данных из Mini App
async def handle_web_app_data(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    try:
        raw = update.message.web_app_data.data
        data = json.loads(raw)
        save_order(data)

        text = format_order(data)

        # Подтверждение клиенту
        await update.message.reply_text(
            f"✅ Заказ *{data.get('order')}* принят!\n\n"
            f"Флорист свяжется с вами перед доставкой 📞",
            parse_mode="Markdown"
        )

        # Уведомление тебе (владелец)
        await ctx.bot.send_message(OWNER_ID, text, parse_mode="Markdown")

        # Уведомление админу (если отличается)
        if ADMIN_ID != OWNER_ID:
            await ctx.bot.send_message(ADMIN_ID, text, parse_mode="Markdown")

    except Exception as e:
        logging.error(f"Error handling web app data: {e}")

# /start
async def start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🌸 *BLOOM — Доставка цветов*\n\n"
        "Нажми кнопку ниже чтобы открыть магазин 👇",
        parse_mode="Markdown"
    )

# /stats — только для тебя
async def stats(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id not in [OWNER_ID, ADMIN_ID]:
        return

    now = datetime.now()
    day_ago   = now - timedelta(days=1)
    week_ago  = now - timedelta(days=7)
    month_ago = now - timedelta(days=30)

    def count_and_sum(since):
        filtered = [o for o in orders if datetime.fromisoformat(o["received_at"]) >= since]
        total = sum(o.get("total", 0) for o in filtered)
        return len(filtered), total

    d_cnt, d_sum = count_and_sum(day_ago)
    w_cnt, w_sum = count_and_sum(week_ago)
    m_cnt, m_sum = count_and_sum(month_ago)
    a_cnt, a_sum = len(orders), sum(o.get("total", 0) for o in orders)

    await update.message.reply_text(
        "📊 *Статистика заказов*\n\n"
        f"📅 За сегодня:  {d_cnt} заказов  |  ₹{d_sum:,}\n"
        f"📅 За неделю:  {w_cnt} заказов  |  ₹{w_sum:,}\n"
        f"📅 За месяц:   {m_cnt} заказов  |  ₹{m_sum:,}\n"
        f"📅 Всего:      {a_cnt} заказов  |  ₹{a_sum:,}\n",
        parse_mode="Markdown"
    )

# /orders — последние 5 заказов
async def recent_orders(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id not in [OWNER_ID, ADMIN_ID]:
        return
    if not orders:
        await update.message.reply_text("Заказов пока нет 🌱")
        return
    last5 = orders[-5:][::-1]
    for o in last5:
        await update.message.reply_text(format_order(o), parse_mode="Markdown")

def main():
    if not TOKEN:
        raise ValueError("❌ BOT_TOKEN не задан! Добавь в переменные окружения.")
    app = ApplicationBuilder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("stats", stats))
    app.add_handler(CommandHandler("orders", recent_orders))
    app.add_handler(MessageHandler(filters.StatusUpdate.WEB_APP_DATA, handle_web_app_data))
    print("🌸 BLOOM Bot started!")
    app.run_polling()

if __name__ == "__main__":
    main()
