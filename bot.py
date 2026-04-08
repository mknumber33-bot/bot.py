import telebot
from telebot import types
import json
import os
import re
import time
from flask import Flask
from threading import Thread

# --- Flask Server (Render Uptime) ---
app = Flask('')

@app.route('/')
def home():
    return "Bot is running!"

def run():
    app.run(host='0.0.0.0', port=8080)

# --- সেটিংস (আপনার দেওয়া টোকেন ও আইডি) ---
API_TOKEN = '8052207157:AAGkJQIbAgJhLq30M1OGJLN7sMmQjYCR8yQ'
ADMIN_ID = 7137793215
OTP_GROUP_LINK = "https://t.me/tech_bd_by_mustafizur1"
OTP_GROUP_NAME = "tech_bd_by_mustafizur1"

bot = telebot.TeleBot(API_TOKEN)

# --- ডাটা লোড ও সেভ ---
def load_json(filename, default):
    if os.path.exists(filename):
        try:
            with open(filename, 'r') as f:
                return json.load(f)
        except: return default
    return default

def save_json(filename, data):
    with open(filename, 'w') as f:
        json.dump(data, f, indent=4)

numbers_store = load_json('bot_main_data.json', {})
user_wallets = load_json('wallets_data.json', {})
pending_orders = load_json('pending_orders.json', {})
user_numbers = load_json('user_numbers.json', {})
settings = load_json('bot_settings.json', {"rate": 5, "min": 50, "methods": "Bkash", "prefix": "OFF"})

# --- কিবোর্ডসমূহ ---
def main_keyboard():
    markup = types.ReplyKeyboardMarkup(row_width=2, resize_keyboard=True)
    markup.add('Get Number', 'Clear Prefix', 'My Balance', 'Withdraw')
    return markup

def admin_keyboard():
    markup = types.ReplyKeyboardMarkup(row_width=2, resize_keyboard=True)
    markup.add('➕ Add Country', '📥 Add Numbers')
    markup.add('💰 Manage Balance', '⚙️ Settings')
    markup.add('🗑 Delete Menu', '📊 Total Stats')
    markup.add('📢 Broadcast', '🔙 Back to User Menu')
    return markup

# --- কমান্ডস ---
@bot.message_handler(commands=['start'])
def start(message):
    uid = str(message.from_user.id)
    if uid not in user_wallets:
        user_wallets[uid] = {"balance": 0}
        save_json('wallets_data.json', user_wallets)
    bot.send_message(message.chat.id, "🎉 Welcome! You have full access now ✅", reply_markup=main_keyboard())

@bot.message_handler(commands=['admin'])
def admin(message):
    if message.from_user.id == ADMIN_ID:
        bot.send_message(message.chat.id, "🛠 **Admin Panel**", reply_markup=admin_keyboard())

# --- ব্রডকাস্ট লজিক ---
def send_broadcast(message):
    msg_text = message.text
    users = list(user_wallets.keys())
    bot.send_message(ADMIN_ID, f"📢 ব্রডকাস্ট শুরু হয়েছে {len(users)} জনের কাছে...")
    count = 0
    for user_id in users:
        try:
            bot.send_message(user_id, msg_text)
            count += 1
            time.sleep(0.05)
        except: pass
    bot.send_message(ADMIN_ID, f"✅ সফল! {count} জন ইউজার মেসেজ পেয়েছে।")

# --- মেইন টেক্সট হ্যান্ডলার ---
@bot.message_handler(func=lambda m: True)
def handle_text(message):
    uid = message.from_user.id
    text = message.text

    if text == 'Get Number':
        if not numbers_store:
            bot.send_message(message.chat.id, "❌ কোনো দেশ নেই।")
        else:
            markup = types.InlineKeyboardMarkup(row_width=2)
            for c in numbers_store.keys():
                markup.add(types.InlineKeyboardButton(text=f"🌍 {c}", callback_data=f"sel:{c}"))
            bot.send_message(message.chat.id, "Available countries:", reply_markup=markup)

    elif text == 'My Balance':
        bal = user_wallets.get(str(uid), {}).get("balance", 0)
        bot.send_message(message.chat.id, f"💰 **Balance:** {bal} TK")

    elif text == 'Clear Prefix':
        settings['prefix'] = "OFF"
        save_json('bot_settings.json', settings)
        bot.send_message(message.chat.id, "✅ Prefix cleared.")

    elif text == 'Withdraw':
        bot.send_message(message.chat.id, f"মিনিমাম উইথড্র {settings['min']} TK। আপনার বিকাশ/নগদ নম্বর এবং ব্যালেন্স লিখে পাঠান:")

    # অ্যাডমিন বাটনসমূহ
    elif uid == ADMIN_ID:
        if text == '⚙️ Settings':
            markup = types.InlineKeyboardMarkup(row_width=1)
            markup.add(
                types.InlineKeyboardButton(f"💰 Rate: {settings.get('rate', 5)} TK", callback_data="st:rate"),
                types.InlineKeyboardButton(f"🏧 Min: {settings.get('min', 50)} TK", callback_data="st:min")
            )
            bot.send_message(message.chat.id, "⚙️ **Settings Menu:**", reply_markup=markup)

        elif text == '💰 Manage Balance':
            m = bot.send_message(message.chat.id, "ইউজার আইডি এবং টাকার পরিমাণ দিন (উদা: 123456 50):")
            bot.register_next_step_handler(m, process_manage_bal)

        elif text == '🗑 Delete Menu':
            if not numbers_store: bot.send_message(message.chat.id, "❌ কোনো দেশ নেই।")
            else:
                markup = types.InlineKeyboardMarkup(row_width=2)
                for c in numbers_store.keys():
                    markup.add(types.InlineKeyboardButton(text=f"❌ {c}", callback_data=f"del:{c}"))
                bot.send_message(message.chat.id, "ডিলিট করার দেশ সিলেক্ট করুন:", reply_markup=markup)

        elif text == '➕ Add Country':
            m = bot.send_message(message.chat.id, "দেশের নাম দিন:")
            bot.register_next_step_handler(m, process_add_country)

        elif text == '📥 Add Numbers':
            markup = types.InlineKeyboardMarkup()
            for c in numbers_store.keys(): markup.add(types.InlineKeyboardButton(text=c, callback_data=f"adn:{c}"))
            bot.send_message(message.chat.id, "দেশ সিলেক্ট করুন:", reply_markup=markup)

        elif text == '📢 Broadcast':
            m = bot.send_message(message.chat.id, "সবাইকে পাঠানোর মেসেজটি লিখুন:")
            bot.register_next_step_handler(m, send_broadcast)

        elif text == '📊 Total Stats':
            total_n = sum(len(v) for v in numbers_store.values())
            bot.send_message(message.chat.id, f"📊 পরিসংখ্যান:\nইউজার: {len(user_wallets)}\nমোট নম্বর: {total_n}")

        elif text == '🔙 Back to User Menu':
            start(message)

# --- প্রসেস ফাংশনসমূহ ---
def process_manage_bal(message):
    try:
        parts = message.text.split()
        tid, amt = parts[0], float(parts[1])
        if tid in user_wallets:
            user_wallets[tid]["balance"] += amt
            save_json('wallets_data.json', user_wallets)
            bot.send_message(message.chat.id, f"✅ সফল। বর্তমান ব্যালেন্স: {user_wallets[tid]['balance']}")
        else: bot.send_message(message.chat.id, "❌ আইডি ভুল।")
    except: bot.send_message(message.chat.id, "❌ ভুল ফরম্যাট।")

def save_setting_val(message, key):
    try:
        settings[key] = float(message.text)
        save_json('bot_settings.json', settings)
        bot.send_message(message.chat.id, "✅ আপডেট সফল।")
    except: bot.send_message(message.chat.id, "❌ ভুল ইনপুট।")

# --- কলব্যাক হ্যান্ডলার (নাম্বার সিলেকশন ও কপি বাটন) ---
@bot.callback_query_handler(func=lambda call: True)
def callback_handler(call):
    uid = call.from_user.id
    
    if call.data.startswith('sel:') or call.data.startswith('change_num:'):
        country = call.data.split(':')[1]
        nums = numbers_store.get(country, [])
        
        if len(nums) >= 3:
            # লোডিং অ্যানিমেশন ও দ্রুত ফিডব্যাক
            bot.answer_callback_query(call.id, "🔄 Fetching numbers...")
            
            s_nums = nums[:3]
            numbers_store[country] = nums[3:]
            save_json('bot_main_data.json', numbers_store)
            
            for n in s_nums:
                clean_n = "".join(filter(str.isdigit, n))
                pending_orders[clean_n] = uid
                user_numbers[clean_n] = uid 
            save_json('pending_orders.json', pending_orders)
            save_json('user_numbers.json', user_numbers)

            prefix_val = settings.get('prefix', 'OFF')
            msg = (f"✅ **DID Ready!**\nPrefix: {prefix_val}\n\n"
                   f"নিচের বাটনে ক্লিক করলে নাম্বার কপি হয়ে যাবে 👇")
            
            markup = types.InlineKeyboardMarkup()
            # আধুনিক কপি বাটন
            for sn in s_nums:
                markup.add(types.InlineKeyboardButton(
                    text=f"🔥 📋 {sn}", 
                    copy_text=types.CopyTextButton(text=sn)
                ))
            
            markup.row(types.InlineKeyboardButton("🔄 Change Number", callback_data=f"change_num:{country}"), 
                       types.InlineKeyboardButton("🌍 Change Country", callback_data="get_back"))
            markup.add(types.InlineKeyboardButton("OTP Group ↗️", url=OTP_GROUP_LINK))
            
            bot.edit_message_text(msg, call.message.chat.id, call.message.message_id, parse_mode="Markdown", reply_markup=markup)
        else: 
            bot.answer_callback_query(call.id, "❌ পর্যাপ্ত নম্বর নেই!", show_alert=True)

    elif call.data.startswith('st:'):
        key = call.data.split(':')[1]
        m = bot.send_message(call.message.chat.id, f"নতুন মান দিন:")
        bot.register_next_step_handler(m, lambda msg: save_setting_val(msg, key))

    elif call.data.startswith('del:'):
        country = call.data.split(':')[1]
        if country in numbers_store:
            del numbers_store[country]
            save_json('bot_main_data.json', numbers_store)
            bot.edit_message_text(f"🗑 দেশ: **{country}** মুছে ফেলা হয়েছে।", call.message.chat.id, call.message.message_id)

    elif call.data == "get_back":
        # আবার দেশ সিলেকশন মেনুতে ফিরে যাওয়া
        if not numbers_store:
            bot.send_message(call.message.chat.id, "❌ কোনো দেশ নেই।")
        else:
            markup = types.InlineKeyboardMarkup(row_width=2)
            for c in numbers_store.keys():
                markup.add(types.InlineKeyboardButton(text=f"🌍 {c}", callback_data=f"sel:{c}"))
            bot.edit_message_text("Available countries:", call.message.chat.id, call.message.message_id, reply_markup=markup)

    elif call.data.startswith('adn:'):
        country = call.data.split(':')[1]
        m = bot.send_message(call.message.chat.id, f"📂 {country} এর জন্য ফাইল দিন।")
        bot.register_next_step_handler(m, lambda msg: process_num_file(msg, country))

# --- ওটিপি ক্যাচার (OTP Group Monitoring) ---
@bot.message_handler(func=lambda m: m.chat.username == OTP_GROUP_NAME or m.chat.title == OTP_GROUP_NAME)
def catch_otp(message):
    text = message.text or message.caption
    if not text: return
    match = re.search(r'\d{3}-\d{3}', text) or re.search(r'\b\d{5,6}\b', text)
    if not match: return
    otp_code = match.group(0)

    target_uid = None
    matched_num = None

    for full_num, uid in list(pending_orders.items()):
        if full_num[:4] in text or full_num[-4:] in text:
            target_uid = uid
            matched_num = full_num
            del pending_orders[full_num]
            save_json('pending_orders.json', pending_orders)
            break
    
    if not target_uid:
        for full_num, uid in list(user_numbers.items()):
            if full_num[:4] in text or full_num[-4:] in text:
                target_uid = uid
                matched_num = full_num
                break

    if target_uid:
        rate = settings.get('rate', 5)
        u_key = str(target_uid)
        if u_key not in user_wallets: user_wallets[u_key] = {"balance": 0}
        user_wallets[u_key]["balance"] += rate
        save_json('wallets_data.json', user_wallets)
        bot.send_message(target_uid, f"🔑 **New OTP Received!**\n📱 Num: `{matched_num}`\n📟 Code: `{otp_code}`\n💰 {rate} TK added!", parse_mode="Markdown")

def process_add_country(message):
    numbers_store[message.text] = []
    save_json('bot_main_data.json', numbers_store)
    bot.send_message(message.chat.id, f"✅ দেশ {message.text} যোগ হয়েছে।")

def process_num_file(message, country):
    try:
        f_info = bot.get_file(message.document.file_id)
        down_f = bot.download_file(f_info.file_path).decode('utf-8').splitlines()
        nums = [n.strip() for n in down_f if n.strip()]
        numbers_store[country].extend(nums)
        save_json('bot_main_data.json', numbers_store)
        bot.send_message(message.chat.id, f" ✅ {len(nums)} টি নম্বর যোগ হয়েছে।")
        
        # নোটিফিকেশন
        notif_msg = f"📢 **নতুন নম্বর এড করা হয়েছে!**\n🌍 দেশ: {country}\n🔥 দ্রুত কাজ শুরু করুন।"
        for u_id in user_wallets.keys():
            try: bot.send_message(u_id, notif_msg)
            except: pass
    except: bot.send_message(message.chat.id, "❌ ভুল ফাইল পাঠিয়েছেন।")

if __name__ == "__main__":
    Thread(target=run).start()
    print("বট সফলভাবে চালু হয়েছে...")
    bot.infinity_polling(skip_pending=True)