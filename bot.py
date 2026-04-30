import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
import os
import random
from datetime import datetime

TOKEN = os.getenv("TOKEN")
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))

bot = telebot.TeleBot(TOKEN, parse_mode="Markdown")

# ================= MEMORY =================
state = {}
wallet = {}
pending = []
history = []
processed = set()

# ================= PLANS =================
PLANS = {
    "1": ("1GB / 30 روز", 400000),
    "2": ("2GB / 30 روز", 780000),
    "5": ("5GB / 30 روز", 1800000),
    "10": ("ناموجود", 0)
}

SUPPORT = "https://t.me/ViraNet0"

# ================= START =================
@bot.message_handler(commands=['start'])
def start(m):

    uid = m.chat.id
    wallet.setdefault(uid, 0)

    kb = InlineKeyboardMarkup(row_width=2)
    kb.add(
        InlineKeyboardButton("🛒 فروشگاه", callback_data="shop"),
        InlineKeyboardButton("💰 کیف پول", callback_data="wallet")
    )
    kb.add(
        InlineKeyboardButton("👥 دعوت", callback_data="invite"),
        InlineKeyboardButton("📦 سرویس‌ها", callback_data="my")
    )
    kb.add(
        InlineKeyboardButton("🆘 پشتیبانی", url=SUPPORT)
    )

    if uid == ADMIN_ID:
        kb.add(InlineKeyboardButton("⚙ پنل ادمین", callback_data="admin"))

    bot.send_message(uid,
"""
✨ پنل حرفه‌ای ویرا نت

از منو انتخاب کن 👇
""", reply_markup=kb)

# ================= SHOP =================
@bot.callback_query_handler(func=lambda c: c.data == "shop")
def shop(c):

    kb = InlineKeyboardMarkup()
    kb.add(
        InlineKeyboardButton("⚡ 1GB - 400K", callback_data="p_1"),
        InlineKeyboardButton("🚀 2GB - 780K", callback_data="p_2"),
        InlineKeyboardButton("🔥 5GB - 1.8M", callback_data="p_5"),
        InlineKeyboardButton("❌ 10GB - ناموجود", callback_data="none")
    )

    bot.edit_message_text("🛒 انتخاب سرویس:", c.message.chat.id, c.message.message_id, reply_markup=kb)

# ================= PLAN =================
@bot.callback_query_handler(func=lambda c: c.data.startswith("p_"))
def plan(c):

    uid = c.message.chat.id
    pid = c.data.split("_")[1]

    state[uid] = {"plan": pid}

    kb = InlineKeyboardMarkup()
    kb.add(
        InlineKeyboardButton("🎲 رندوم", callback_data="auto"),
        InlineKeyboardButton("✍️ دلخواه", callback_data="custom")
    )

    bot.edit_message_text("🏷 انتخاب نام سرویس", uid, c.message.message_id, reply_markup=kb)

# ================= NAME =================
@bot.callback_query_handler(func=lambda c: c.data == "auto")
def auto(c):

    uid = c.message.chat.id
    state[uid]["name"] = f"srv-{random.randint(1000,9999)}"
    ask_count(uid)


@bot.callback_query_handler(func=lambda c: c.data == "custom")
def custom(c):

    uid = c.message.chat.id
    state[uid]["wait_name"] = True
    bot.send_message(uid, "✍️ نام دلخواه را وارد کنید:")


@bot.message_handler(func=lambda m: m.chat.id in state and state[m.chat.id].get("wait_name"))
def set_name(m):

    uid = m.chat.id
    state[uid]["name"] = m.text
    state[uid]["wait_name"] = False
    ask_count(uid)

# ================= COUNT =================
def ask_count(uid):
    bot.send_message(uid, "🔢 تعداد را وارد کنید:")


@bot.message_handler(func=lambda m: m.chat.id in state and "name" in state[m.chat.id] and "count" not in state[m.chat.id])
def count(m):

    uid = m.chat.id

    try:
        c = int(m.text)
    except:
        bot.send_message(uid, "❌ عدد وارد کن")
        return

    name, price = PLANS[state[uid]["plan"]]

    total = price * c

    state[uid]["count"] = c
    state[uid]["total"] = total

    kb = InlineKeyboardMarkup()
    kb.add(
        InlineKeyboardButton("💰 کیف پول", callback_data="pay_wallet"),
        InlineKeyboardButton("💳 کارت", callback_data="pay_card")
    )

    bot.send_message(uid,
f"""
💳 پرداخت

🏷 {state[uid]['name']}
📦 {name}
🔢 {c}
💰 {total:,}

انتخاب روش 👇
""", reply_markup=kb)

# ================= WALLET =================
@bot.callback_query_handler(func=lambda c: c.data == "wallet")
def wallet_menu(c):

    uid = c.message.chat.id

    kb = InlineKeyboardMarkup()
    kb.add(InlineKeyboardButton("➕ افزایش موجودی", callback_data="add"))

    bot.edit_message_text(f"💰 موجودی: {wallet.get(uid,0):,}", uid, c.message.message_id, reply_markup=kb)

# ================= ADD WALLET =================
@bot.callback_query_handler(func=lambda c: c.data == "add")
def add(c):

    uid = c.message.chat.id
    state[uid] = {"wallet": True}
    bot.send_message(uid, "💳 مبلغ را وارد کنید:")

# ================= WALLET AMOUNT =================
@bot.message_handler(func=lambda m: m.chat.id in state and state[m.chat.id].get("wallet"))
def wallet_amount(m):

    uid = m.chat.id
    amount = int(m.text)

    state[uid]["amount"] = amount

    bot.send_message(uid,
f"""
💳 پرداخت

💰 {amount:,}

🏦 کارت:
1234-5678-9012-3456

👤 حسین حسینی

📌 رسید ارسال شود
""")

# ================= RECEIPT =================
@bot.message_handler(content_types=['photo'])
def receipt(m):

    uid = m.chat.id

    if uid in processed:
        bot.send_message(uid, "⛔ قبلاً ثبت شده")
        return

    processed.add(uid)

    pending.append({"uid": uid, "msg": m.message_id})

    bot.forward_message(ADMIN_ID, uid, m.message_id)

    kb = InlineKeyboardMarkup()
    kb.add(
        InlineKeyboardButton("✅ تایید", callback_data=f"ok_{uid}"),
        InlineKeyboardButton("❌ رد", callback_data=f"no_{uid}")
    )

    bot.send_message(ADMIN_ID, "📥 رسید جدید", reply_markup=kb)

    bot.send_message(uid, "⏳ رسید دریافت شد")

# ================= ADMIN =================
@bot.callback_query_handler(func=lambda c: c.data == "admin")
def admin(c):

    if c.message.chat.id != ADMIN_ID:
        return

    kb = InlineKeyboardMarkup()
    kb.add(
        InlineKeyboardButton("📥 در انتظار", callback_data="pend"),
        InlineKeyboardButton("📦 آرشیو", callback_data="hist")
    )

    bot.send_message(ADMIN_ID, "⚙ پنل", reply_markup=kb)

# ================= APPROVE =================
@bot.callback_query_handler(func=lambda c: c.data.startswith("ok_"))
def ok(c):

    uid = int(c.data.split("_")[1])

    bot.send_message(uid, "🎉 تایید شد")

    if uid in state and "total" in state[uid]:
        send_service(uid)

# ================= SERVICE =================
def send_service(uid):

    name = state[uid]["name"]
    count = state[uid]["count"]

    for i in range(count):

        cfg = f"CFG-{random.randint(10000,99999)}"

        bot.send_message(uid,
f"""
✨ سرویس فعال

🏷 {name}
⚙ {cfg}
"""
        )

# ================= RUN =================
bot.infinity_polling()
