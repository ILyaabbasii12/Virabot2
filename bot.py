import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
import os
import random
from datetime import datetime

TOKEN = os.getenv("TOKEN")
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))

bot = telebot.TeleBot(TOKEN, parse_mode="Markdown")

# ---------------- DATABASE (simple RAM) ----------------
wallet = {}
orders = {}
services = {}
ref_links = {}

# ---------------- PLANS ----------------
PLANS = {
    "1": {"name": "1GB / 30 روز", "price": 400000},
    "2": {"name": "2GB / 30 روز", "price": 780000},
    "5": {"name": "5GB / 30 روز", "price": 1800000}
}

# ================= START =================
@bot.message_handler(commands=['start'])
def start(message):

    uid = message.chat.id

    # referral system
    args = message.text.split()
    if len(args) > 1:
        ref = args[1]
        if ref in wallet:
            wallet[ref] = wallet.get(ref, 0) + 5000

    wallet.setdefault(uid, 0)

    markup = InlineKeyboardMarkup(row_width=2)
    markup.add(
        InlineKeyboardButton("🛒 فروشگاه", callback_data="shop"),
        InlineKeyboardButton("💰 کیف پول", callback_data="wallet")
    )
    markup.add(
        InlineKeyboardButton("👥 دعوت دوستان", callback_data="invite"),
        InlineKeyboardButton("📦 سرویس‌ها", callback_data="my")
    )
    markup.add(
        InlineKeyboardButton("🆘 پشتیبانی", url="https://t.me/ViraNet0")
    )

    text = f"""
✨ *به پنل حرفه‌ای ویرا نت خوش آمدید* ✨

سلام {message.from_user.first_name} 👋

──────────────────
💎 مدیریت کامل سرویس‌ها
⚡ خرید آنی
🔐 پرداخت امن
💰 کیف پول داخلی

از منو انتخاب کنید 👇
"""

    bot.send_message(uid, text, reply_markup=markup)

# ================= WALLET =================
@bot.callback_query_handler(func=lambda c: c.data == "wallet")
def wallet_menu(call):

    uid = call.message.chat.id
    bal = wallet.get(uid, 0)

    markup = InlineKeyboardMarkup(row_width=1)
    markup.add(
        InlineKeyboardButton("➕ افزایش موجودی", callback_data="add_wallet"),
        InlineKeyboardButton("↩️ بازگشت", callback_data="back")
    )

    bot.edit_message_text(
        f"""
💰 *کیف پول شما*

──────────────────
موجودی: `{bal:,}` تومان

برای شارژ حساب یکی از گزینه‌ها را انتخاب کنید 👇
""",
        uid,
        call.message.message_id,
        reply_markup=markup
    )

# ================= ADD WALLET =================
@bot.callback_query_handler(func=lambda c: c.data == "add_wallet")
def add_wallet(call):

    uid = call.message.chat.id

    orders[uid] = {"type": "wallet"}

    bot.send_message(uid,
        """
💳 *افزایش موجودی*

──────────────────
مبلغ مورد نظر را به تومان وارد کنید:

مثال: 400000

پس از پرداخت، رسید ارسال شود 📥
"""
    )

# ================= SHOP =================
@bot.callback_query_handler(func=lambda c: c.data == "shop")
def shop(call):

    markup = InlineKeyboardMarkup(row_width=1)
    markup.add(
        InlineKeyboardButton("⚡ 1GB - 400,000", callback_data="plan_1"),
        InlineKeyboardButton("🚀 2GB - 780,000", callback_data="plan_2"),
        InlineKeyboardButton("🔥 5GB - 1,800,000", callback_data="plan_5"),
        InlineKeyboardButton("❌ 10GB - ناموجود", callback_data="none"),
        InlineKeyboardButton("↩️ بازگشت", callback_data="back")
    )

    bot.edit_message_text("🛒 انتخاب سرویس:", call.message.chat.id, call.message.message_id, reply_markup=markup)

# ================= PLAN =================
@bot.callback_query_handler(func=lambda c: c.data.startswith("plan_"))
def plan(call):

    uid = call.message.chat.id
    plan = call.data.split("_")[1]

    orders[uid] = {
        "plan": plan
    }

    markup = InlineKeyboardMarkup(row_width=1)
    markup.add(
        InlineKeyboardButton("🎲 اسم رندوم", callback_data="auto_name"),
        InlineKeyboardButton("✍️ اسم دلخواه", callback_data="custom_name")
    )

    bot.edit_message_text("🏷 انتخاب نام سرویس:", uid, call.message.message_id, reply_markup=markup)

# ================= NAME =================
@bot.callback_query_handler(func=lambda c: c.data == "auto_name")
def auto_name(call):

    uid = call.message.chat.id
    name = f"srv-{random.randint(1000,9999)}"

    orders[uid]["name"] = name

    ask_quantity(uid)

@bot.callback_query_handler(func=lambda c: c.data == "custom_name")
def custom_name(call):

    uid = call.message.chat.id
    orders[uid]["custom"] = True

    bot.send_message(uid, "✍️ نام دلخواه را وارد کنید:")

@bot.message_handler(func=lambda m: m.chat.id in orders and orders[m.chat.id].get("custom"))
def set_name(message):

    uid = message.chat.id
    orders[uid]["name"] = message.text
    orders[uid]["custom"] = False

    ask_quantity(uid)

# ================= QUANTITY =================
def ask_quantity(uid):

    bot.send_message(uid,
        """
🔢 تعداد سرویس را وارد کنید:

مثال: 1 یا 2 یا 3

💡 قیمت نهایی بعد از انتخاب تعداد محاسبه می‌شود
"""
    )

@bot.message_handler(func=lambda m: m.chat.id in orders and "name" in orders[m.chat.id] and "count" not in orders[m.chat.id])
def set_count(message):

    uid = message.chat.id

    try:
        count = int(message.text)
    except:
        bot.send_message(uid, "❌ فقط عدد وارد کنید")
        return

    order = orders[uid]
    plan = PLANS[order["plan"]]

    total = plan["price"] * count
    order["count"] = count
    order["total"] = total

    markup = InlineKeyboardMarkup(row_width=1)
    markup.add(
        InlineKeyboardButton("💳 پرداخت کارت", callback_data="card"),
        InlineKeyboardButton("💰 پرداخت با کیف پول", callback_data="wallet_pay")
    )

    bot.send_message(uid,
f"""
💳 *مرحله پرداخت*

──────────────────
🏷 سرویس: {order['name']}
🔢 تعداد: {count}
💰 مبلغ کل: {total:,} تومان

──────────────────
روش پرداخت را انتخاب کنید 👇
""",
reply_markup=markup)

# ================= WALLET PAY =================
@bot.callback_query_handler(func=lambda c: c.data == "wallet_pay")
def wallet_pay(call):

    uid = call.message.chat.id
    order = orders[uid]

    if wallet.get(uid, 0) < order["total"]:
        bot.send_message(uid, "❌ موجودی کافی نیست")
        return

    wallet[uid] -= order["total"]

    send_to_admin(uid, "wallet")

# ================= CARD =================
@bot.callback_query_handler(func=lambda c: c.data == "card")
def card(call):

    uid = call.message.chat.id
    send_to_admin(uid, "card")

# ================= ADMIN RECEIPT =================
def send_to_admin(uid, mode):

    order = orders[uid]

    bot.send_message(ADMIN_ID,
f"""
🧾 سفارش جدید

👤 کاربر: {uid}
🏷 سرویس: {order['name']}
🔢 تعداد: {order['count']}
💰 مبلغ: {order['total']:,}
💳 روش: {mode}

⏰ {datetime.now()}
""")

# ================= RECEIPT PHOTO =================
@bot.message_handler(content_types=['photo'])
def receipt(message):

    uid = message.chat.id

    markup = InlineKeyboardMarkup()
    markup.add(
        InlineKeyboardButton("✅ تایید", callback_data=f"ok_{uid}")
    )

    bot.forward_message(ADMIN_ID, uid, message.message_id)
    bot.send_message(ADMIN_ID, "📥 رسید جدید", reply_markup=markup)

    bot.send_message(uid, "⏳ رسید دریافت شد...")

# ================= APPROVE =================
@bot.callback_query_handler(func=lambda c: c.data.startswith("ok_"))
def approve(call):

    uid = int(call.data.split("_")[1])
    order = orders[uid]

    count = order["count"]
    plan = PLANS[order["plan"]]

    bot.send_message(uid, "🎉 تایید شد، در حال ساخت سرویس...")

    for i in range(count):

        config = f"CFG-{random.randint(10000,99999)}"

        bot.send_message(uid,
f"""
✨ *سرویس شما آماده شد*

🏷 {order['name']}
⚙ {config}

📦 {plan['name']}
""")

# ================= INVITE =================
@bot.callback_query_handler(func=lambda c: c.data == "invite")
def invite(call):

    uid = call.message.chat.id

    ref_links[uid] = f"https://t.me/YourBot?start={uid}"

    bot.send_message(uid,
f"""
👥 *سیستم دعوت دوستان*

لینک اختصاصی شما:

{ref_links[uid]}

💰 هر دعوت موفق = 5000 تومان هدیه
""")

# ================= BACK =================
@bot.callback_query_handler(func=lambda c: c.data == "back")
def back(call):
    start(call.message)

# ================= RUN =================
bot.infinity_polling()
