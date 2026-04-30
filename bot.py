import telebot
from telebot import types
import sqlite3
import os

# ---------- CONFIG ----------
TOKEN = os.getenv("TOKEN")
ADMIN_ID = 8030883585

if not TOKEN:
    raise Exception("TOKEN is missing!")

bot = telebot.TeleBot(TOKEN)

# ---------- DB ----------
conn = sqlite3.connect("bot.db", check_same_thread=False)
cursor = conn.cursor()

cursor.execute("CREATE TABLE IF NOT EXISTS users (user_id INTEGER PRIMARY KEY, wallet INTEGER DEFAULT 0)")
cursor.execute("CREATE TABLE IF NOT EXISTS servers (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, name TEXT)")
cursor.execute("""CREATE TABLE IF NOT EXISTS payments (
id INTEGER PRIMARY KEY AUTOINCREMENT,
user_id INTEGER,
type TEXT,
plan TEXT,
price INTEGER,
status TEXT)""")

conn.commit()

pending_qr = {}

# ---------- MENUS ----------
def main_menu():
    m = types.ReplyKeyboardMarkup(resize_keyboard=True)
    m.add("🛒 خرید سرویس جدید", "📦 سرویس های من")
    m.add("💰 شارژ کیف پول", "👤 حساب کاربری")
    m.add("👥 دعوت دوستان", "📞 پشتیبانی")
    return m

def admin_menu():
    m = types.ReplyKeyboardMarkup(resize_keyboard=True)
    m.add("📊 آمار", "💳 پرداخت‌ها")
    m.add("📨 پیام همگانی", "🔙 خروج")
    return m

def back():
    m = types.ReplyKeyboardMarkup(resize_keyboard=True)
    m.add("🔙 بازگشت")
    return m

# ---------- START ----------
@bot.message_handler(commands=['start'])
def start(message):
    uid = message.from_user.id

    cursor.execute("SELECT * FROM users WHERE user_id=?", (uid,))
    if not cursor.fetchone():
        cursor.execute("INSERT INTO users (user_id) VALUES (?)", (uid,))

        args = message.text.split()
        if len(args) > 1:
            try:
                ref = int(args[1])
                if ref != uid:
                    cursor.execute("UPDATE users SET wallet=wallet+5000 WHERE user_id=?", (ref,))
                    bot.send_message(ref, "🎉 کاربر جدید از لینک شما\n💰 +5000 تومان")
            except:
                pass

    conn.commit()
    bot.send_message(message.chat.id, "✨ خوش اومدی به ویرا نت", reply_markup=main_menu())

# ---------- BUY ----------
@bot.message_handler(func=lambda m: m.text == "🛒 خرید سرویس جدید")
def buy(message):
    m = types.ReplyKeyboardMarkup(resize_keyboard=True)
    m.add("1 گیگ - 400", "2 گیگ - 780")
    m.add("5 گیگ - 1800", "10 گیگ - ناموجود")
    m.add("🔙 بازگشت")
    bot.send_message(message.chat.id, "پلن انتخاب کن:", reply_markup=m)

@bot.message_handler(func=lambda m: m.text and "گیگ" in m.text)
def plan(message):
    if "ناموجود" in message.text:
        bot.send_message(message.chat.id, "❌ موجود نیست")
        return

    try:
        price = int(message.text.split("-")[1].strip())
    except:
        bot.send_message(message.chat.id, "❌ خطا در انتخاب پلن")
        return

    cursor.execute("INSERT INTO payments (user_id,type,plan,price,status) VALUES (?,?,?,?,?)",
                   (message.from_user.id, "buy", message.text, price, "pending"))
    conn.commit()

    pid = cursor.lastrowid
    send_payment(message.chat.id, price, pid)

# ---------- WALLET ----------
@bot.message_handler(func=lambda m: m.text == "💰 شارژ کیف پول")
def wallet(message):
    msg = bot.send_message(message.chat.id, "مبلغ رو بفرست:", reply_markup=back())
    bot.register_next_step_handler(msg, wallet_amount)

def wallet_amount(message):
    if message.text == "🔙 بازگشت":
        bot.send_message(message.chat.id, "برگشتی", reply_markup=main_menu())
        return

    if not message.text.isdigit():
        bot.send_message(message.chat.id, "❌ فقط عدد بفرست")
        return

    price = int(message.text)

    cursor.execute("INSERT INTO payments (user_id,type,price,status) VALUES (?,?,?,?)",
                   (message.from_user.id, "wallet", price, "pending"))
    conn.commit()

    pid = cursor.lastrowid
    send_payment(message.chat.id, price, pid)

# ---------- PAYMENT ----------
def send_payment(chat_id, price, pid):
    bot.send_message(chat_id, f"""
💳 اطلاعات پرداخت

`123456789012323`

💰 مبلغ: {price} تومان
🧾 کد: #{pid}

⚠️ رسید یادت نره
""", parse_mode="Markdown")

# ---------- PHOTO HANDLER ----------
@bot.message_handler(content_types=['photo'])
def handle_photos(message):

    if message.chat.id == ADMIN_ID:
        if not pending_qr:
            return

        pid = list(pending_qr.keys())[0]

        cursor.execute("SELECT user_id,type,plan,price FROM payments WHERE id=?", (pid,))
        res = cursor.fetchone()
        if not res:
            return

        uid, ptype, plan, price = res

        if ptype == "wallet":
            cursor.execute("UPDATE users SET wallet=wallet+? WHERE user_id=?", (price, uid))
            bot.send_message(uid, "💰 کیف پول شارژ شد")
        else:
            cursor.execute("INSERT INTO servers (user_id,name) VALUES (?,?)", (uid, plan))
            bot.send_photo(uid, message.photo[-1].file_id, caption="🎉 سرویس فعال شد")

        cursor.execute("UPDATE payments SET status='done' WHERE id=?", (pid,))
        conn.commit()

        del pending_qr[pid]
        return

    cursor.execute("SELECT id FROM payments WHERE user_id=? AND status='pending' ORDER BY id DESC LIMIT 1",
                   (message.from_user.id,))
    res = cursor.fetchone()

    if not res:
        return

    pid = res[0]

    markup = types.InlineKeyboardMarkup()
    markup.add(
        types.InlineKeyboardButton("✅ تایید", callback_data=f"ok_{pid}"),
        types.InlineKeyboardButton("❌ رد", callback_data=f"no_{pid}")
    )

    bot.send_photo(ADMIN_ID, message.photo[-1].file_id,
                   caption=f"پرداخت #{pid}",
                   reply_markup=markup)

    bot.send_message(message.chat.id, "✅ رسید ثبت شد")

# ---------- CALLBACK ----------
@bot.callback_query_handler(func=lambda call: True)
def call_handler(call):
    data = call.data

    if data.startswith("ok_"):
        pid = int(data.split("_")[1])
        pending_qr[pid] = True
        bot.send_message(ADMIN_ID, f"QR برای #{pid} بفرست")

    elif data.startswith("no_"):
        pid = int(data.split("_")[1])

        cursor.execute("UPDATE payments SET status='rejected' WHERE id=?", (pid,))
        cursor.execute("SELECT user_id FROM payments WHERE id=?", (pid,))
        res = cursor.fetchone()

        if res:
            uid = res[0]
            bot.send_message(uid, "❌ رسید رد شد\n📞 @ViraNet0")

        conn.commit()

# ---------- SERVICES ----------
@bot.message_handler(func=lambda m: m.text == "📦 سرویس های من")
def my_services(message):
    cursor.execute("SELECT name FROM servers WHERE user_id=?", (message.from_user.id,))
    data = cursor.fetchall()

    if not data:
        bot.send_message(message.chat.id, "❌ سرویسی نداری")
        return

    for s in data:
        bot.send_message(message.chat.id, s[0])

# ---------- PROFILE ----------
@bot.message_handler(func=lambda m: m.text == "👤 حساب کاربری")
def profile(message):
    cursor.execute("SELECT wallet FROM users WHERE user_id=?", (message.from_user.id,))
    res = cursor.fetchone()
    wallet = res[0] if res else 0

    cursor.execute("SELECT COUNT(*) FROM servers WHERE user_id=?", (message.from_user.id,))
    count = cursor.fetchone()[0]

    bot.send_message(message.chat.id, f"""
👤 حساب کاربری

🆔 {message.from_user.id}
💰 {wallet} تومان
📦 {count} سرویس
""")

# ---------- INVITE ----------
@bot.message_handler(func=lambda m: m.text == "👥 دعوت دوستان")
def invite(message):
    link = f"https://t.me/ViraNetbot?start={message.from_user.id}"
    bot.send_message(message.chat.id, f"لینک دعوت:\n{link}\n🎁 هر نفر 5000 تومان")

# ---------- SUPPORT ----------
@bot.message_handler(func=lambda m: m.text == "📞 پشتیبانی")
def support(message):
    bot.send_message(message.chat.id, "📞 @ViraNet0")

# ---------- ADMIN ----------
@bot.message_handler(commands=['admin'])
def admin(message):
    if message.from_user.id == ADMIN_ID:
        bot.send_message(message.chat.id, "پنل ادمین", reply_markup=admin_menu())

@bot.message_handler(func=lambda m: m.text == "📊 آمار")
def stats(message):
    if message.from_user.id != ADMIN_ID:
        return

    cursor.execute("SELECT COUNT(*) FROM users")
    users = cursor.fetchone()[0]

    bot.send_message(message.chat.id, f"👤 کاربران: {users}")

@bot.message_handler(func=lambda m: m.text == "📨 پیام همگانی")
def bc(message):
    if message.from_user.id != ADMIN_ID:
        return

    msg = bot.send_message(message.chat.id, "متن رو بفرست:")
    bot.register_next_step_handler(msg, send_bc)

def send_bc(message):
    cursor.execute("SELECT user_id FROM users")
    users = cursor.fetchall()

    for u in users:
        try:
            bot.send_message(u[0], message.text)
        except:
            pass

    bot.send_message(message.chat.id, "ارسال شد")

# ---------- BACK ----------
@bot.message_handler(func=lambda m: m.text == "🔙 بازگشت")
def back_handler(message):
    bot.send_message(message.chat.id, "برگشتی", reply_markup=main_menu())

print("Bot Running...")
bot.infinity_polling()