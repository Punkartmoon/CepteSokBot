import os
import telebot
from telebot import types
import time
from api_service import SokAPIClient
from storage_service import StorageService
import io

BOT_TOKEN = os.getenv('BOT_TOKEN')
ADMIN_USERNAME = os.getenv('ADMIN_USERNAME', 'admin')
ADMIN_PASSWORD = os.getenv('ADMIN_PASSWORD', 'password123')

bot = telebot.TeleBot(BOT_TOKEN)
api_client = SokAPIClient()
storage = StorageService()

user_states = {}
user_data = {}
authenticated_users = set()

def is_authenticated(user_id):
    return user_id in authenticated_users

@bot.message_handler(commands=['start'])
def start(message):
    user_id = message.from_user.id
    if is_authenticated(user_id):
        show_main_menu(message)
    else:
        bot.send_message(message.chat.id, "🔐 *Cepte Şok Manager*\n\nGiriş yapmanız gerekiyor.\n\nKullanıcı adınızı gönderin:", parse_mode='Markdown')
        user_states[user_id] = 'waiting_username'

@bot.message_handler(func=lambda message: user_states.get(message.from_user.id) == 'waiting_username')
def receive_username(message):
    user_id = message.from_user.id
    username = message.text.strip()
    if username == ADMIN_USERNAME:
        user_data[user_id] = {'username': username}
        user_states[user_id] = 'waiting_password'
        bot.send_message(message.chat.id, "✅ Kullanıcı adı doğru.\n\nŞifrenizi gönderin:")
    else:
        bot.send_message(message.chat.id, "❌ Hatalı kullanıcı adı!\n\nTekrar deneyin:")

@bot.message_handler(func=lambda message: user_states.get(message.from_user.id) == 'waiting_password')
def receive_password(message):
    user_id = message.from_user.id
    password = message.text.strip()
    try:
        bot.delete_message(message.chat.id, message.message_id)
    except:
        pass
    if password == ADMIN_PASSWORD:
        authenticated_users.add(user_id)
        user_states[user_id] = None
        bot.send_message(message.chat.id, "✅ *Giriş Başarılı!*\n\nHoş geldiniz!", parse_mode='Markdown')
        show_main_menu(message)
    else:
        bot.send_message(message.chat.id, "❌ Hatalı şifre!\n\nTekrar deneyin:")

def show_main_menu(message):
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    markup.row('➕ Hesap Ekle', '📋 Hesaplarım')
    markup.row('📲 QR Kod Al', '🚪 Çıkış')
    bot.send_message(message.chat.id, "🏠 *Ana Menü*\n\nBir işlem seçin:", reply_markup=markup, parse_mode='Markdown')

@bot.message_handler(func=lambda message: message.text == '➕ Hesap Ekle' and is_authenticated(message.from_user.id))
def add_account_start(message):
    user_id = message.from_user.id
    bot.send_message(message.chat.id, "📱 *Yeni Hesap Ekle*\n\nTelefon numaranızı girin (başında 0 olmadan):\n\nÖrnek: 5352324340", parse_mode='Markdown')
    user_states[user_id] = 'waiting_phone'

@bot.message_handler(func=lambda message: user_states.get(message.from_user.id) == 'waiting_phone')
def receive_phone(message):
    user_id = message.from_user.id
    phone = message.text.strip()
    if not phone.isdigit() or len(phone) != 10:
        bot.send_message(message.chat.id, "❌ Geçersiz telefon numarası!\n\nTekrar girin:")
        return
    bot.send_message(message.chat.id, "⏳ SMS gönderiliyor...")
    if not api_client.auth_type():
        bot.send_message(message.chat.id, "❌ Bağlantı hatası! Tekrar deneyin.")
        user_states[user_id] = None
        return
    otp_result = api_client.generate_otp(phone)
    if otp_result:
        user_data[user_id] = {'phone': phone, 'verification_id': otp_result.get('verificationId'), 'expires_in': otp_result.get('expiresIn', 105)}
        user_states[user_id] = 'waiting_otp'
        bot.send_message(message.chat.id, f"✅ *SMS Gönderildi!*\n\n📱 Telefon: {phone}\n⏰ Süre: {otp_result.get('expiresIn')} saniye\n\nDoğrulama kodunu girin:", parse_mode='Markdown')
    else:
        bot.send_message(message.chat.id, "❌ SMS gönderilemedi! Tekrar deneyin.")
        user_states[user_id] = None

@bot.message_handler(func=lambda message: user_states.get(message.from_user.id) == 'waiting_otp')
def receive_otp(message):
    user_id = message.from_user.id
    otp_code = message.text.strip()
    if not otp_code.isdigit():
        bot.send_message(message.chat.id, "❌ Sadece rakam girin!")
        return
    bot.send_message(message.chat.id, "⏳ Giriş yapılıyor...")
    data = user_data.get(user_id, {})
    auth_code = api_client.login_with_otp(data['phone'], otp_code, data['verification_id'])
    if not auth_code:
        bot.send_message(message.chat.id, "❌ Hatalı kod! Tekrar deneyin:")
        return
    token_data = api_client.exchange_token(auth_code)
    if not token_data:
        bot.send_message(message.chat.id, "❌ Token alınamadı! Tekrar başlayın.")
        user_states[user_id] = None
        return
    account_name = f"Hesap {data['phone'][-4:]}"
    storage.add_account(phone=data['phone'], account_name=account_name, access_token=token_data['access_token'], refresh_token=token_data['refresh_token'], expires_in=token_data['expires_in'])
    user_states[user_id] = None
    bot.send_message(message.chat.id, f"✅ *Hesap Eklendi!*\n\n📱 {account_name}\n☎️ {data['phone']}", parse_mode='Markdown')
    show_main_menu(message)

@bot.message_handler(func=lambda message: message.text == '📋 Hesaplarım' and is_authenticated(message.from_user.id))
def list_accounts(message):
    accounts = storage.get_all_accounts()
    if not accounts:
        bot.send_message(message.chat.id, "📋 *Hesaplarınız*\n\nHenüz hesap eklenmemiş.\n\n➕ Hesap Ekle ile başlayın!", parse_mode='Markdown')
        return
    markup = types.InlineKeyboardMarkup()
    for acc in accounts:
        markup.add(types.InlineKeyboardButton(f"📱 {acc['account_name']} ({acc['phone']})", callback_data=f"account_{acc['id']}"))
    bot.send_message(message.chat.id, f"📋 *Hesaplarınız* ({len(accounts)} adet)\n\nHesap seçin:", reply_markup=markup, parse_mode='Markdown')

@bot.callback_query_handler(func=lambda call: call.data.startswith('account_'))
def account_options(call):
    account_id = call.data.split('_')[1]
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("📲 QR Kod Al", callback_data=f"qr_{account_id}"), types.InlineKeyboardButton("🗑️ Sil", callback_data=f"delete_{account_id}"))
    markup.add(types.InlineKeyboardButton("⬅️ Geri", callback_data="back_to_list"))
    accounts = storage.get_all_accounts()
    account = next((a for a in accounts if a['id'] == account_id), None)
    if account:
        bot.edit_message_text(f"📱 *{account['account_name']}*\n\n☎️ Telefon: {account['phone']}\n\nNe yapmak istersiniz?", call.message.chat.id, call.message.message_id, reply_markup=markup, parse_mode='Markdown')

@bot.callback_query_handler(func=lambda call: call.data.startswith('qr_'))
def get_qr_code(call):
    account_id = call.data.split('_')[1]
    bot.answer_callback_query(call.id, "⏳ QR kod oluşturuluyor...")
    accounts = storage.get_all_accounts()
    account = next((a for a in accounts if a['id'] == account_id), None)
    if not account:
        bot.send_message(call.message.chat.id, "❌ Hesap bulunamadı!")
        return
    qr_data = api_client.get_qr_code(account['access_token'])
    if qr_data:
        import qrcode
        qr = qrcode.QRCode(version=1, box_size=10, border=2)
        qr.add_data(qr_data)
        qr.make(fit=True)
        img = qr.make_image(fill_color="black", back_color="white")
        bio = io.BytesIO()
        img.save(bio, 'PNG')
        bio.seek(0)
        bot.send_photo(call.message.chat.id, bio, caption=f"📲 *QR Kod*\n\n📱 {account['account_name']}\n☎️ {account['phone']}\n\n✅ Kasada gösterebilirsiniz!", parse_mode='Markdown')
    else:
        bot.send_message(call.message.chat.id, "❌ QR kod alınamadı!\n\nToken geçersiz olabilir.\nHesabı silip tekrar ekleyin.")

@bot.message_handler(func=lambda message: message.text == '📲 QR Kod Al' and is_authenticated(message.from_user.id))
def qr_menu(message):
    accounts = storage.get_all_accounts()
    if not accounts:
        bot.send_message(message.chat.id, "❌ Henüz hesap yok!\n\nÖnce hesap ekleyin.")
        return
    markup = types.InlineKeyboardMarkup()
    for acc in accounts:
        markup.add(types.InlineKeyboardButton(f"📱 {acc['account_name']}", callback_data=f"qr_{acc['id']}"))
    bot.send_message(message.chat.id, "📲 *QR Kod Al*\n\nHangi hesap için?", reply_markup=markup, parse_mode='Markdown')

@bot.callback_query_handler(func=lambda call: call.data.startswith('delete_'))
def delete_account(call):
    account_id = call.data.split('_')[1]
    accounts = storage.get_all_accounts()
    account = next((a for a in accounts if a['id'] == account_id), None)
    if account:
        markup = types.InlineKeyboardMarkup()
        markup.add(types.InlineKeyboardButton("✅ Evet, Sil", callback_data=f"confirm_delete_{account_id}"), types.InlineKeyboardButton("❌ İptal", callback_data="back_to_list"))
        bot.edit_message_text(f"⚠️ *Hesap Silme Onayı*\n\n📱 {account['account_name']}\n☎️ {account['phone']}\n\nBu hesabı silmek istediğinize emin misiniz?", call.message.chat.id, call.message.message_id, reply_markup=markup, parse_mode='Markdown')

@bot.callback_query_handler(func=lambda call: call.data.startswith('confirm_delete_'))
def confirm_delete(call):
    account_id = call.data.split('_')[2]
    storage.delete_account(account_id)
    bot.answer_callback_query(call.id, "✅ Hesap silindi!")
    bot.edit_message_text("✅ Hesap başarıyla silindi!", call.message.chat.id, call.message.message_id)

@bot.message_handler(func=lambda message: message.text == '🚪 Çıkış' and is_authenticated(message.from_user.id))
def logout(message):
    user_id = message.from_user.id
    authenticated_users.discard(user_id)
    markup = types.ReplyKeyboardRemove()
    bot.send_message(message.chat.id, "👋 Çıkış yapıldı!\n\nTekrar giriş yapmak için /start", reply_markup=markup)

from flask import Flask
app = Flask(__name__)

@app.route('/')
def home():
    return "Bot is alive!"

from threading import Thread
def run():
    app.run(host='0.0.0.0', port=8080)

def keep_alive():
    t = Thread(target=run)
    t.start()

if __name__ == '__main__':
    print("🤖 Bot başlatılıyor...")
    keep_alive()
    bot.infinity_polling()