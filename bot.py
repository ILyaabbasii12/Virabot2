import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
import os
import random
from datetime import datetime

TOKEN = os.getenv("TOKEN")

ADMIN_ID = 8030883585  # 👈 اینجا چت آیدی خودت رو بذار

bot = telebot.TeleBot(TOKEN, parse_mode="Markdown")

# ---------------- MEMORY ----------------
wallet = {}
orders = {}
services = {}
processed = set()

# ---------------- PLANS ----------------
PLANS = {
    "1": {"name": "1GB / 30 روز", "price": 400000},
    "2": {"name": "2GB / 30 روز", "price": 780000},
    "3": {"name": "3GB / 30 روز", "price": 110000},
    "5": {"name": "5GB / 30 روز", "price": 1800000}
}

# ================= START =================
@bot.message_handler(commands=['start'])
def start(message):

    uid = message.chat.id
    wallet.setdefault(uid, 0)

    markup = InlineKeyboardMarkup(row_width=2)
    markup.add(
        InlineKeyboardButton("🛒 فروشگاه", callback_data="shop"),
        InlineKeyboardButton("💰 کیف پول", callback_data="wallet")
    )
    markup.add(
        InlineKeyboardButton("📦 سرویس‌ها", callback_data="my"),
        InlineKeyboardButton("👥 دعوت", callback_data="invite")
    )

    # 🔥 فقط برای ادمین دکمه اضافه
    if uid == ADMIN_ID:
        markup.add(InlineKeyboardButton("⚙ پنل ادمین", callback_data="admin_panel"))

    bot.send_message(uid,
f"""
✨ *پنل حرفه‌ای ویرا نت*

سلام {message.from_user.first_name} 👋

از منو انتخاب کن 👇
""",
reply_markup=markup)

# ================= ADMIN PANEL =================
@bot.callback_query_handler(func=lambda c: c.data == "admin_panel")
def admin_panel(call):

    if call.message.chat.id != ADMIN_ID:
        return

    markup = InlineKeyboardMarkup(row_width=1)
    markup.add(
        InlineKeyboardButton("💰 درخواست‌های شارژ", callback_data="admin_wallet"),
        InlineKeyboardButton("🛒 سفارش‌ها", callback_data="admin_orders"),
        InlineKeyboardButton("↩️ بستن", callback_data="back")
    )

    bot.edit_message_text(
"""
⚙ *پنل ادمین*

مدیریت کامل سیستم 👇
""",
call.message.chat.id,
call.message.message_id,
reply_markup=markup
    )

# ================= SHOP =================
@bot.callback_query_handler(func=lambda c: c.data == "shop")
def shop(call):

    markup = InlineKeyboardMarkup(row_width=1)
    markup.add(
        InlineKeyboardButton("⚡ 1GB - 400,000", callback_data="plan_1"),
        InlineKeyboardButton("🚀 2GB - 780,000", callback_data="plan_2"),
        InlineKeyboardButton("🔥 5GB - 1,800,000", callback_data="plan_5")
    )

    bot.edit_message_text("🛒 انتخاب سرویس:", call.message.chat.id, call.message.message_id, reply_markup=markup)

# ================= PLAN =================
@bot.callback_query_handler(func=lambda c: c.data.startswith("plan_"))
def plan(call):

    uid = call.message.chat.id
    plan = call.data.split("_")[1]

    orders[uid] = {"plan": plan}

    bot.send_message(uid,
"""
🏷 نام سرویس را وارد کنید:
""")

# ================= NAME =================
@bot.message_handler(func=lambda m: m.chat.id in orders and "name" not in orders[m.chat.id])
def name(message):

    uid = message.chat.id
    orders[uid]["name"] = message.text

    bot.send_message(uid,
"""
🔢 تعداد سرویس را وارد کنید:
مثال: 1 یا 2 یا 3
""")

# ================= COUNT =================
@bot.message_handler(func=lambda m: m.chat.id in orders and "count" not in orders[m.chat.id])
def count(message):

    uid = message.chat.id

    try:
        count = int(message.text)
    except:
        bot.send_message(uid, "❌ عدد وارد کن")
        return

    order = orders[uid]
    plan = PLANS[order["plan"]]

    total = plan["price"] * count

    order["count"] = count
    order["total"] = total

    markup = InlineKeyboardMarkup()
    markup.add(
        InlineKeyboardButton("💳 کارت به کارت", callback_data="card"),
        InlineKeyboardButton("💰 کیف پول", callback_data="wallet_pay")
    )

    bot.send_message(uid,
f"""
💳 *پرداخت*

🏷 {order['name']}
🔢 {count}
💰 {total:,} تومان

روش پرداخت را انتخاب کن 👇
""",
reply_markup=markup)

# ================= WALLET =================
@bot.callback_query_handler(func=lambda c: c.data == "wallet")
def wallet_menu(call):

    uid = call.message.chat.id

    markup = InlineKeyboardMarkup()
    markup.add(
        InlineKeyboardButton("➕ افزایش موجودی", callback_data="add_wallet")
    )

    bot.edit_message_text(
f"""
💰 کیف پول

موجودی: {wallet.get(uid,0):,} تومان
""",
uid,
call.message.message_id,
reply_markup=markup)

# ================= ADD WALLET =================
@bot.callback_query_handler(func=lambda c: c.data == "add_wallet")
def add_wallet(call):

    uid = call.message.chat.id
    orders[uid] = {"type": "wallet"}

    bot.send_message(uid, "💳 مبلغ را به تومان وارد کنید:")

# ================= WALLET AMOUNT =================
@bot.message_handler(func=lambda m: m.chat.id in orders and orders[m.chat.id].get("type") == "wallet")
def wallet_amount(message):

    uid = message.chat.id

    amount = int(message.text)
    orders[uid]["amount"] = amount

    bot.send_message(uid,
f"""
💳 پرداخت

💰 مبلغ: {amount:,} تومان

🏦 کارت:
1234-5678-9012-3456

👤 حسین حسینی

📌 رسید ارسال کنید
""")

# ================= RECEIPT =================
@bot.message_handler(content_types=['photo'])
def receipt(message):

    uid = message.chat.id

    if uid in processed:
        bot.send_message(uid, "⛔ قبلاً ارسال شده")
        return

    processed.add(uid)

    bot.forward_message(ADMIN_ID, uid, message.message_id)

    markup = InlineKeyboardMarkup()
    markup.add(
        InlineKeyboardButton("✅ تایید", callback_data=f"ok_{uid}"),
        InlineKeyboardButton("❌ رد", callback_data=f"no_{uid}")
    )

    bot.send_message(ADMIN_ID, "📥 رسید جدید", reply_markup=markup)

    bot.send_message(uid, "⏳ رسید دریافت شد")

# ================= APPROVE =================
@bot.callback_query_handler(func=lambda c: c.data.startswith("ok_"))
def approve(call):

    uid = int(call.data.split("_")[1])

    if uid in orders and "amount" in orders[uid]:
        wallet[uid] = wallet.get(uid,0) + orders[uid]["amount"]

        bot.send_message(uid,
f"""
🎉 تایید شد

💰 کیف پول شارژ شد:
{orders[uid]["amount"]:,} تومان
""")

    else:
        order = orders.get(uid, {})

        config = f"CFG-{random.randint(10000,99999)}"

        bot.send_message(uid,
f"""
🎉 سرویس آماده شد

🏷 {order.get('name','')}

⚙ {config}
""")

# ================= REJECT =================
@bot.callback_query_handler(func=lambda c: c.data.startswith("no_"))
def reject(call):

    uid = int(call.data.split("_")[1])

    bot.send_message(uid,
"""
❌ رد شد

برای اطلاعات بیشتر پیام بده
@ViraNet0
"""
    )

# ================= RUN =================
bot.infinity_polling()
