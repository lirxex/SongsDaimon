import os
import time
import schedule
import yt_dlp
from telegram import Bot, Update
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, filters, ContextTypes
import random
import json
from datetime import datetime
import pytz
import logging
import re
import asyncio
import threading

# ======== التوكن ========
TOKEN = "8274982891:AAGNANb_DutGSbndcQxAcD_hRpinUBJrI04"

# ======== إعدادات ========
BAGHDAD_TZ = pytz.timezone('Asia/Baghdad')
CHANNELS_FILE = "channels.json"
PUBLISHED_FILE = "published.json"

# ======== تشغيل السجلات ========
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# ======== تحميل القنوات ========
def load_channels():
    if os.path.exists(CHANNELS_FILE):
        with open(CHANNELS_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return []

def save_channels(channels):
    with open(CHANNELS_FILE, 'w', encoding='utf-8') as f:
        json.dump(channels, f, ensure_ascii=False, indent=2)

def load_published():
    if os.path.exists(PUBLISHED_FILE):
        with open(PUBLISHED_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return []

def save_published(published):
    with open(PUBLISHED_FILE, 'w', encoding='utf-8') as f:
        json.dump(published, f, ensure_ascii=False, indent=2)

# ======== تصنيفات الأيام (250 مغني) ========
DAILY_GENRES = {
    0: {
        "name": "🎸 روك",
        "keywords": ["rock music", "alternative rock"],
        "artists": ["Coldplay", "Nirvana", "Linkin Park", "Foo Fighters", "Red Hot Chili Peppers", "Imagine Dragons", "Muse", "The Killers", "Green Day", "Pearl Jam", "Soundgarden", "Audioslave", "The White Stripes", "The Black Keys", "Arctic Monkeys", "The Strokes", "Queens of the Stone Age", "Radiohead", "The Smiths", "The Cure", "Joy Division", "New Order", "Depeche Mode", "Kings of Leon", "The Rolling Stones", "Led Zeppelin", "The Who", "AC/DC", "Guns N' Roses", "Metallica", "Iron Maiden", "Black Sabbath", "Deep Purple", "Scorpions", "Bon Jovi", "Bruce Springsteen", "Tom Petty", "Neil Young", "Creedence Clearwater Revival", "The Police"]
    },
    1: {
        "name": "🎵 هادئ",
        "keywords": ["acoustic", "chill music"],
        "artists": ["Ed Sheeran", "Norah Jones", "Bon Iver", "Damien Rice", "Hozier", "Birdy", "James Blunt", "Jason Mraz", "Jack Johnson", "Ben Howard", "The Paper Kites", "Angus & Julia Stone", "Jose Gonzalez", "Nick Drake", "Elliott Smith", "Kings of Convenience", "Fleet Foxes", "The Lumineers", "Mumford & Sons", "Of Monsters and Men", "The Head and the Heart", "Iron & Wine", "Sufjan Stevens", "Vance Joy", "John Mayer", "Ray LaMontagne", "Gregory Alan Isakov", "Novo Amor", "Hollow Coves", "SYML", "Keane", "Travis", "The Fray", "Snow Patrol", "Death Cab for Cutie"]
    },
    2: {
        "name": "🎤 بوب",
        "keywords": ["pop music", "dance pop"],
        "artists": ["Taylor Swift", "Bruno Mars", "Adele", "Billie Eilish", "Dua Lipa", "The Weeknd", "Khalid", "Halsey", "Ellie Goulding", "Lorde", "Marina", "Lana Del Rey", "Florence + The Machine", "Rag'n'Bone Man", "LP", "Sia", "Pink", "Katy Perry", "Lady Gaga", "Rihanna", "Beyoncé", "Justin Bieber", "Shawn Mendes", "Camila Cabello", "Charlie Puth", "Demi Lovato", "Selena Gomez", "Ariana Grande", "Miley Cyrus", "Harry Styles", "Niall Horan", "Zayn", "Troye Sivan", "Conan Gray", "Olivia Rodrigo"]
    },
    3: {
        "name": "🎶 إلكتروني",
        "keywords": ["electronic", "EDM"],
        "artists": ["Tame Impala", "MGMT", "Empire of the Sun", "Glass Animals", "alt-J", "Foals", "Milky Chance", "The Neighbourhood", "Cage the Elephant", "Two Door Cinema Club", "Disclosure", "Flume", "Zedd", "Calvin Harris", "David Guetta", "Martin Garrix", "Alan Walker", "Kygo", "Avicii", "Swedish House Mafia", "Daft Punk", "Justice", "M83", "Rüfüs Du Sol", "ODESZA", "Porter Robinson", "Madeon", "San Holo", "Illenium"]
    },
    4: {
        "name": "🎸 كلاسيك روك",
        "keywords": ["classic rock", "70s rock"],
        "artists": ["Queen", "Pink Floyd", "The Beatles", "Led Zeppelin", "The Rolling Stones", "Eagles", "Fleetwood Mac", "AC/DC", "Guns N' Roses", "Metallica", "Iron Maiden", "Black Sabbath", "Deep Purple", "Scorpions", "Bon Jovi", "Bruce Springsteen", "Tom Petty", "Neil Young", "Creedence Clearwater Revival", "The Police", "The Doors", "Jimi Hendrix", "Janis Joplin", "The Who", "David Bowie", "Bob Dylan", "Simon & Garfunkel", "The Beach Boys", "Chicago", "Journey"]
    },
    5: {
        "name": "🎵 إندي/بديل",
        "keywords": ["indie rock", "alternative"],
        "artists": ["Arctic Monkeys", "The Strokes", "The Neighbourhood", "Cage the Elephant", "Two Door Cinema Club", "Kings of Leon", "Vampire Weekend", "Foster the People", "Phoenix", "The 1975", "Catfish and the Bottlemen", "Declan McKenna", "Wallows", "Still Woozy", "Dayglow", "Rex Orange County", "Clairo", "Gus Dapperton", "Hippo Campus", "Saint Motel", "Young the Giant", "Walk the Moon", "Bastille", "Portugal. The Man", "Rainbow Kitten Surprise", "Local Natives", "Grizzly Bear", "Deerhunter", "Spoon", "The National"]
    },
    6: {
        "name": "🎤 متنوع",
        "keywords": ["trending music", "best songs"],
        "artists": ["Ed Sheeran", "Coldplay", "The Weeknd", "Billie Eilish", "Taylor Swift", "Nirvana", "Queen", "Linkin Park", "Adele", "Bruno Mars", "Dua Lipa", "Imagine Dragons", "Khalid", "Halsey", "Lana Del Rey", "Post Malone", "Travis Scott", "Doja Cat", "SZA", "Frank Ocean", "Tyler The Creator", "Gorillaz", "Blur", "Oasis", "The Cranberries", "U2", "R.E.M.", "The Pixies", "Sonic Youth", "Radiohead", "Muse", "The Killers", "Kings of Leon", "Arctic Monkeys", "Tame Impala", "Glass Animals", "Milky Chance", "Bon Iver", "Hozier", "Norah Jones", "Damien Rice", "Sufjan Stevens", "Vance Joy", "John Mayer", "Jack Johnson", "Ben Howard", "Iron & Wine", "Fleet Foxes", "The Lumineers"]
    }
}

# ======== تحميل الأغنية ========
def download_song(search_query):
    """تحميل الأغنية بصيغة MP3 مع الغلاف بحجم يوتيوب الأصلي ومراعاة حظر السيرفرات"""
    
    logger.info(f"🔍 جارٍ البحث: {search_query}")
    
    ydl_opts = {
        'format': 'bestaudio/best',
        'postprocessors': [{
            'key': 'FFmpegExtractAudio',
            'preferredcodec': 'mp3',
            'preferredquality': '320',  # أعلى جودة
        }],
        'writethumbnail': True,  # تحميل الغلاف
        'outtmpl': 'song.%(ext)s',
        'default_search': 'ytsearch1',
        'quiet': True,
        'no_warnings': True,
        'extractor_args': {
            'youtube': {
                'player_client': ['android', 'web']
            }
        }
    }
    
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(search_query, download=True)
            if 'entries' in info and len(info['entries']) > 0:
                info = info['entries'][0]
                
            title = info.get('title', 'أغنية بدون عنوان')
            
            # تحديد اسم ملف الغلاف
            thumb_file = None
            for ext in ['jpg', 'jpeg', 'png', 'webp']:
                if os.path.exists(f"song.{ext}"):
                    thumb_file = f"song.{ext}"
                    break
            
            return title, 'song.mp3', thumb_file
    except Exception as e:
        logger.error(f"❌ خطأ في التحميل: {e}")
        return None, None, None

# ======== إرسال الأغنية مع الغلاف (Async) ========
async def send_song(bot_instance, chat_id, title, audio_file, thumb_file, caption_extra=""):
    """إرسال الأغنية مع الغلاف بشكل غير متزامن"""
    try:
        caption = f"🎵 {title}\n{caption_extra}"
        
        # إرسال الغلاف مع النص
        if thumb_file and os.path.exists(thumb_file):
            with open(thumb_file, 'rb') as img:
                await bot_instance.send_photo(chat_id=chat_id, photo=img, caption=caption)
        else:
            # إذا لم يوجد غلاف، أرسل النص فقط
            await bot_instance.send_message(chat_id=chat_id, text=caption)
        
        # إرسال الملف الصوتي
        if audio_file and os.path.exists(audio_file):
            with open(audio_file, 'rb') as aud:
                await bot_instance.send_audio(
                    chat_id=chat_id,
                    audio=aud,
                    title=title,
                    performer=" "
                )
        
        # تنظيف الملفات
        if audio_file and os.path.exists(audio_file):
            os.remove(audio_file)
        if thumb_file and os.path.exists(thumb_file):
            os.remove(thumb_file)
        
        return True
    except Exception as e:
        logger.error(f"❌ خطأ في الإرسال: {e}")
        if audio_file and os.path.exists(audio_file):
            os.remove(audio_file)
        if thumb_file and os.path.exists(thumb_file):
            os.remove(thumb_file)
        return False

# ======== النشر للقنوات ========
async def publish_to_channels(bot_instance):
    channels = load_channels()
    if not channels:
        logger.info("📢 لا توجد قنوات مفعلة")
        return
    
    now = datetime.now(BAGHDAD_TZ)
    today = now.weekday()
    genre = DAILY_GENRES[today]
    genre_name = genre["name"]
    
    # اختيار مغني عشوائي من التصنيف
    artist = random.choice(genre["artists"])
    keyword = random.choice(genre["keywords"])
    search_query = f"{artist} {keyword}"
    
    logger.info(f"📢 النشر لـ {len(channels)} قناة...")
    logger.info(f"🎵 البحث عن: {search_query}")
    
    title, audio, thumb = download_song(search_query)
    if not title:
        logger.error("❌ فشل تحميل الأغنية")
        return
    
    # إرسال لكل قناة
    for channel_id in channels:
        await send_song(bot_instance, channel_id, title, audio, thumb, f"📅 {genre_name}\n#أغنية_اليوم")
        await asyncio.sleep(1)  # تجنب الحظر

# ======== معالجة الرسائل الخاصة ========
async def handle_private_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """معالجة رسائل المستخدمين في الخاص"""
    user = update.effective_user
    message = update.message
    user_id = user.id
    text = message.text
    
    if not text:
        return
    
    # تجاهل الأوامر
    if text.startswith('/'):
        return
    
    # رسالة ترحيب إذا كانت كلمات مفتاحية
    welcome_keywords = ["سلام", "هلو", "مرحبا", "hello", "hi", "start"]
    if any(word in text.lower() for word in welcome_keywords):
        await message.reply_text(
            "🎵 مرحباً! أنا بوت الأغاني.\n\n"
            "📝 أرسل لي اسم أغنية أو مغني، وسأبحث عنها وأرسلها لك.\n"
            "مثال: `أغنية Shape of You` أو `Ed Sheeran`\n\n"
            "🎧 الأغاني تُرسل بصيغة MP3 مع الغلاف."
        )
        return
    
    # البحث عن الأغنية
    status_msg = await message.reply_text("🔍 جارٍ البحث عن الأغنية... يرجى الانتظار.")
    
    logger.info(f"👤 {user.first_name} يطلب: {text}")
    
    # تحميل الأغنية
    title, audio, thumb = download_song(text)
    
    if not title:
        await status_msg.edit_text("❌ لم أجد الأغنية. حاول ببحث آخر أو تحقق من الإملاء.")
        return
    
    await status_msg.edit_text("⚡ جارٍ إرسال الملف الصوتي...")
    
    # إرسال الأغنية
    success = await send_song(context.bot, user_id, title, audio, thumb, "🎧 طلبك وصل!")
    
    if success:
        await status_msg.delete()
    else:
        await status_msg.edit_text("❌ حدث خطأ أثناء الإرسال. حاول مرة أخرى.")

# ======== أوامر البوت ========
async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🎵 مرحباً! أنا بوت الأغاني.\n\n"
        "📝 أرسل لي اسم أغنية أو مغني، وسأبحث عنها وأرسلها لك.\n"
        "مثال: `أغنية Shape of You` أو `Ed Sheeran`\n\n"
        "🎧 الأغاني تُرسل بصيغة MP3 مع الغلاف."
    )

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "📖 الأوامر المتاحة:\n"
        "/start - رسالة ترحيب\n"
        "/help - عرض هذه المساعدة\n\n"
        "📝 فقط أرسل اسم الأغنية أو المغني في الخاص، وسأرسلها لك."
    )

# ======== مراقبة القنوات ========
async def handle_channel_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """مراقبة القنوات لتسجيلها تلقائياً"""
    try:
        chat = update.effective_chat
        if chat.type in ["channel"]:
            channel_id = str(chat.id)
            channels = load_channels()
            
            # التحقق من صلاحيات البوت
            try:
                member = await context.bot.get_chat_member(chat_id=channel_id, user_id=context.bot.id)
                if member.status in ["administrator", "creator"]:
                    if channel_id not in channels:
                        channels.append(channel_id)
                        save_channels(channels)
                        logger.info(f"✅ تم إضافة القناة: {channel_id}")
                        
                        # إرسال رسالة تأكيد
                        try:
                            await context.bot.send_message(
                                chat_id=channel_id,
                                text="🎵 تم تفعيل البوت في قناتك!\n"
                                     "سأرسل أغنية كل يوم الساعة 12 ظهراً بتوقيت بغداد.\n\n"
                                     "📅 كل يوم نوع مختلف:\n"
                                     "السبت: روك\n"
                                     "الأحد: هادئ\n"
                                     "الإثنين: بوب\n"
                                     "الثلاثاء: إلكتروني\n"
                                     "الأربعاء: كلاسيك روك\n"
                                     "الخميس: إندي/بديل\n"
                                     "الجمعة: متنوع"
                            )
                        except:
                            pass
                    return
            except:
                pass
    except Exception as e:
        logger.error(f"❌ خطأ: {e}")

# ======== تشغيل الجدولة ========
def run_schedule(loop, bot_instance):
    def job():
        asyncio.run_coroutine_threadsafe(publish_to_channels(bot_instance), loop)

    schedule.every().day.at("12:00").do(job)
    
    while True:
        schedule.run_pending()
        time.sleep(60)

# ======== بدء التطبيق ========
def main():
    app = ApplicationBuilder().token(TOKEN).build()

    # أوامر البوت
    app.add_handler(CommandHandler("start", start_command))
    app.add_handler(CommandHandler("help", help_command))

    # معالجة الرسائل الخاصة
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND & filters.ChatType.PRIVATE, handle_private_message))

    # مراقبة القنوات
    app.add_handler(MessageHandler(filters.ALL & filters.ChatType.CHANNEL, handle_channel_message))

    # تشغيل الجدولة في خلفية
    loop = asyncio.get_event_loop()
    threading.Thread(target=run_schedule, args=(loop, app.bot), daemon=True).start()

    logger.info("=" * 50)
    logger.info("🚀 البوت شغال...")
    logger.info("⏰ سينشر كل يوم الساعة 12 ظهراً بتوقيت بغداد")
    logger.info("📢 أي قناة تضيف البوت مشرفاً، سيبدأ بالعمل تلقائياً")
    logger.info("💬 أي شخص يتحدث مع البوت في الخاص، سيحصل على الأغنية بصيغة MP3 مع الغلاف")
    logger.info("=" * 50)

    app.run_polling()

if __name__ == '__main__':
    main()

