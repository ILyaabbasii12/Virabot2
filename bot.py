import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
import os
import random

# ---------------- SAFE INIT ----------------
TOKEN = os.getenv("TOKEN")
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))

if not TOKEN:
    raise Exception("TOKEN is not set in environment variables")

bot = telebot.TeleBot(TOKEN, parse_mode="Markdown")

# ---------------- MEMORY (temporary) ----------------
orders = {}
services = {}

# ================= START =================
@bot.message_handler(commands=['start'])
def start(message):

    markup = InlineKeyboardMarkup(row_width=1)
    markup.add(
        InlineKeyboardButton("🛒 ورود به فروشگاه", callback_data="shop"),
        InlineKeyboardButton("📦 سرویس‌های من", callback_data="my")
    )

    text = f"""
✨ *به پنل حرفه‌ای سرویس‌های دیجیتال خوش آمدید* ✨

سلام {message.from_user.first_name} 👋

این سیستم برای ارائه سرویس‌های سریع، پایدار و کاملاً اتوماتیک طراحی شده ⚡

──────────────────
✔ تحویل فوری پس از تایید
✔ مدیریت کامل سرویس‌ها
✔ پشتیبانی هوشمند

از منوی زیر انتخاب کنید 👇
"""

    bot.send_message(message.chat.id, text, reply_markup=markup)


# ================= SHOP =================
@bot.callback_query_handler(func=lambda c: c.data == "shop")
def shop(call):

    markup = InlineKeyboardMarkup(row_width=1)
    markup.add(
        InlineKeyboardButton("⚡ پلن اقتصادی - 10GB", callback_data="plan_10"),
        InlineKeyboardButton("🚀 پلن حرفه‌ای - 50GB", callback_data="plan_50"),
        InlineKeyboardButton("🔥 پلن ویژه - 100GB", callback_data="plan_100"),
        InlineKeyboardButton("↩️ بازگشت", callback_data="back")
    )

    text = """
🛒 *انتخاب پلن سرویس*

تمام سرویس‌ها بلافاصله پس از تایید پرداخت فعال می‌شوند.

لطفاً یکی از پلن‌ها را انتخاب کنید 👇
"""

    bot.edit_message_text(text, call.message.chat.id, call.message.message_id, reply_markup=markup)


# ================= PLAN =================
@bot.callback_query_handler(func=lambda c: c.data.startswith("plan_"))
def plan(call):

    plan = call.data

    markup = InlineKeyboardMarkup(row_width=1)
    markup.add(
        InlineKeyboardButton("🎲 نام خودکار", callback_data=f"auto_{plan}"),
        InlineKeyboardButton("✍️ نام دلخواه", callback_data=f"custom_{plan}"),
        InlineKeyboardButton("↩️ بازگشت", callback_data="shop")
    )

    text = """
🏷 *مرحله بعد: انتخاب نام سرویس*

نام سرویس برای مدیریت شما استفاده می‌شود.

✔ حالت خودکار: نام حرفه‌ای تولید می‌شود
✔ حالت دلخواه: شما تعیین می‌کنید
"""

    bot.edit_message_text(text, call.message.chat.id, call.message.message_id, reply_markup=markup)


# ================= AUTO NAME =================
@bot.callback_query_handler(func=lambda c: c.data.startswith("auto_"))
def auto_name(call):

    user_id = call.message.chat.id
    name = f"srv-{random.randint(1000,9999)}"

    orders[user_id] = {"name": name}

    send_payment(user_id, name)


# ================= CUSTOM NAME STEP =================
@bot.callback_query_handler(func=lambda c: c.data.startswith("custom_"))
def custom_name(call):

    user_id = call.message.chat.id
    orders[user_id] = {"waiting_name": True}

    bot.send_message(user_id, "✍️ لطفاً نام دلخواه سرویس را ارسال کنید:")


@bot.message_handler(func=lambda m: m.chat.id in orders and orders[m.chat.id].get("waiting_name"))
def get_custom_name(message):

    user_id = message.chat.id
    name = message.text.strip()

    orders[user_id]["name"] = name
    orders[user_id]["waiting_name"] = False

    send_payment(user_id, name)


# ================= PAYMENT MESSAGE =================
def send_payment(user_id, name):

    text = f"""
💳 *اطلاعات پرداخت*

──────────────────
🏷 سرویس: `{name}`
💰 مبلغ: (طبق پلن انتخابی)

🏦 کارت:
`حسین حسینی`

──────────────────
📌 پس از پرداخت، تصویر رسید را ارسال کنید.

⏳ بررسی رسید سریع انجام می‌شود.
"""

    bot.send_message(user_id, text)


# ================= RECEIPT =================
@bot.message_handler(content_types=['photo'])
def receipt(message):

    user_id = message.chat.id

    bot.send_message(user_id,
        "⏳ رسید دریافت شد...\n\nدر حال بررسی توسط ادمین هستیم ✔"
    )

    markup = InlineKeyboardMarkup()
    markup.add(
        InlineKeyboardButton("✅ تایید", callback_data=f"ok_{user_id}"),
        InlineKeyboardButton("❌ رد", callback_data=f"no_{user_id}")
    )

    bot.forward_message(ADMIN_ID, user_id, message.message_id)
    bot.send_message(ADMIN_ID, "🧾 رسید جدید", reply_markup=markup)


# ================= APPROVE =================
@bot.callback_query_handler(func=lambda c: c.data.startswith("ok_"))
def approve(call):

    uid = int(call.data.split("_")[1])

    name = orders.get(uid, {}).get("name", "unknown")
    config = f"CONFIG-{random.randint(10000,99999)}"

    services.setdefault(uid, []).append({
        "name": name,
        "config": config
    })

    bot.send_message(uid,
f"""
🎉 *پرداخت تایید شد*

──────────────────
🏷 سرویس: {name}

⚙ کانفیگ:
`{config}`

──────────────────
🚀 سرویس شما فعال شد و آماده استفاده است.
"""
    )


# ================= MY SERVICES =================
@bot.callback_query_handler(func=lambda c: c.data == "my")
def my(call):

    uid = call.message.chat.id
    user_services = services.get(uid, [])

    if not user_services:
        bot.send_message(uid, "📭 هنوز سرویسی ندارید.")
        return

    text = "📦 *سرویس‌های شما:*\n\n"
    for s in user_services:
        text += f"🔹 {s['name']}\n"

    bot.send_message(uid, text)


# ================= BACK (simple reload) =================
@bot.callback_query_handler(func=lambda c: c.data == "back")
def back(call):
    start(call.message)


# ================= RUN =================
print("Bot is running...")
bot.infinity_polling(timeout=10, long_polling_timeout=5)
