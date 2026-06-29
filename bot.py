import logging
import os
import requests
import base64
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
from dotenv import load_dotenv

# .env faylini yuklash
load_dotenv()

# Konfiguratsiya
TOKEN = os.getenv("BOT_TOKEN")
IMGBB_KEY = os.getenv("IMGBB_KEY")

# Logging sozlamalari
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Start komandasi"""
    await update.message.reply_text(
        "👋 Salom! Menga rasm yuboring, men uni ImgBB ga yuklayman.\n\n"
        "📌 Rasm yuborganingizdan so'ng, yuklangan linkni olasiz."
    )

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Yordam komandasi"""
    await update.message.reply_text(
        "🤖 Bot haqida:\n\n"
        "📸 Rasm yuboring - ImgBB ga yuklayman\n"
        "📊 Statistika - /stats\n"
        "ℹ️ Yordam - /help"
    )

async def stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Statistika"""
    # Oddiy statistika
    stats_text = "📊 Bot statistikasi:\n\n"
    stats_text += f"👥 Foydalanuvchilar: {len(context.bot_data.get('users', set()))}\n"
    stats_text += f"📸 Yuklangan rasmlar: {context.bot_data.get('total_uploads', 0)}"
    await update.message.reply_text(stats_text)

async def handle_photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Rasmni qabul qilish va yuklash"""
    user = update.effective_user
    photo = update.message.photo[-1]  # Eng katta rasm
    
    # Foydalanuvchini saqlash
    if 'users' not in context.bot_data:
        context.bot_data['users'] = set()
    context.bot_data['users'].add(user.id)
    
    # Yuklash jarayoni haqida xabar
    status_msg = await update.message.reply_text("⏳ Rasm yuklanmoqda...")
    
    try:
        # Rasm hajmini tekshirish (10MB)
        if photo.file_size > 10 * 1024 * 1024:
            await status_msg.edit_text("❌ Rasm hajmi 10MB dan katta!")
            return
        
        # Telegram'dan rasmni yuklab olish
        file = await context.bot.get_file(photo.file_id)
        image_bytes = await file.download_as_bytearray()
        
        # ImgBB ga yuklash
        url = upload_to_imgbb(image_bytes)
        
        if url:
            await status_msg.edit_text(f"✅ Rasm yuklandi!\n\n🔗 {url}")
            
            # Statistikani yangilash
            context.bot_data['total_uploads'] = context.bot_data.get('total_uploads', 0) + 1
            
            logger.info(f"User {user.id} uploaded image: {url}")
        else:
            await status_msg.edit_text("❌ Yuklashda xatolik yuz berdi.\nIltimos, qayta urinib ko'ring.")
            logger.error(f"User {user.id} upload failed")
            
    except Exception as e:
        logger.error(f"Error: {e}")
        await status_msg.edit_text("❌ Xatolik yuz berdi. Iltimos, qayta urinib ko'ring.")

def upload_to_imgbb(image_bytes):
    """Rasmni ImgBB ga yuklash"""
    try:
        # Base64 ga kodlash
        base64_image = base64.b64encode(image_bytes).decode('utf-8')
        
        # API so'rovi
        response = requests.post(
            "https://api.imgbb.com/1/upload",
            data={
                "key": IMGBB_KEY,
                "image": base64_image
            },
            timeout=30
        )
        
        if response.status_code == 200:
            data = response.json()
            if data.get("success"):
                return data["data"]["url"]
        
        logger.error(f"ImgBB response: {response.text}")
        return None
        
    except Exception as e:
        logger.error(f"ImgBB upload error: {e}")
        return None

async def handle_other(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Rasm bo'lmagan xabarlar"""
    await update.message.reply_text("📷 Iltimos, rasm yuboring!")

async def error_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Xatoliklarni qayta ishlash"""
    logger.error(f"Update {update} caused error {context.error}")
    if update and update.effective_message:
        await update.effective_message.reply_text("❌ Xatolik yuz berdi. Iltimos, qayta urinib ko'ring.")

def main():
    """Botni ishga tushirish"""
    if not TOKEN or not IMGBB_KEY:
        print("❌ Xatolik: TOKEN yoki IMGBB_KEY topilmadi!")
        print("Iltimos, .env faylini sozlang.")
        return
    
    # Application yaratish
    application = Application.builder().token(TOKEN).build()
    
    # Handlerlar
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("stats", stats))
    application.add_handler(MessageHandler(filters.PHOTO, handle_photo))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_other))
    
    # Xatolik handleri
    application.add_error_handler(error_handler)
    
    # Botni ishga tushirish
    print("🤖 Bot ishga tushdi...")
    print(f"📊 Token: {TOKEN[:10]}...")
    application.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == "__main__":
    main()
