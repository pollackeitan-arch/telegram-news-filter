#!/usr/bin/env python3
"""
Telegram News Filter Bot
מסנן חדשות מערוצי טלגרם ומעביר לקבוצת יעד תוך סינון כפילויות
"""

import os
import asyncio
import logging
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from typing import Optional
import re

from telegram import Update, Message
from telegram.ext import Application, MessageHandler, filters, ContextTypes
from telegram.constants import ParseMode
import google.generativeai as genai

# הגדרות לוגינג
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# משתני סביבה
BOT_TOKEN = os.environ.get('BOT_TOKEN')
GEMINI_API_KEY = os.environ.get('GEMINI_API_KEY')
TARGET_CHAT_ID = int(os.environ.get('TARGET_CHAT_ID', '0'))

# ערוצי מקור לניטור
SOURCE_CHANNELS = [
    'AbuAliExpress',      # אבו עלי אקספרס
    'amit_segal',         # עמית סגל
    'NewsIL_telegram',    # חדשות ישראל בטלגרם
]

# הגדרת Gemini
if GEMINI_API_KEY:
    genai.configure(api_key=GEMINI_API_KEY)
    gemini_model = genai.GenerativeModel('gemini-pro')
else:
    gemini_model = None

# קו מפריד לפורמט
SEPARATOR = "────────────────"


@dataclass
class StoredMessage:
    """מבנה לשמירת הודעה בהיסטוריה"""
    text: str
    media_ids: set = field(default_factory=set)
    timestamp: datetime = field(default_factory=datetime.now)
    source_channel: str = ""


class MessageHistory:
    """ניהול היסטוריית הודעות ב-24 שעות אחרונות"""

    def __init__(self):
        self.messages: list[StoredMessage] = []
        self.cleanup_interval = timedelta(hours=1)
        self.max_age = timedelta(hours=24)

    def cleanup_old_messages(self):
        """ניקוי הודעות ישנות מעל 24 שעות"""
        cutoff = datetime.now() - self.max_age
        old_count = len(self.messages)
        self.messages = [m for m in self.messages if m.timestamp > cutoff]
        removed = old_count - len(self.messages)
        if removed > 0:
            logger.info(f"נוקו {removed} הודעות ישנות מההיסטוריה")

    def add_message(self, text: str, media_ids: set, source_channel: str) -> StoredMessage:
        """הוספת הודעה להיסטוריה"""
        self.cleanup_old_messages()
        msg = StoredMessage(
            text=text,
            media_ids=media_ids,
            timestamp=datetime.now(),
            source_channel=source_channel
        )
        self.messages.append(msg)
        logger.info(f"נוספה הודעה להיסטוריה. סה\"כ: {len(self.messages)}")
        return msg

    def update_media_ids(self, stored_msg: StoredMessage, new_media_ids: set):
        """עדכון media IDs להודעה קיימת"""
        stored_msg.media_ids.update(new_media_ids)

    def get_all_messages(self) -> list[StoredMessage]:
        """קבלת כל ההודעות (אחרי ניקוי)"""
        self.cleanup_old_messages()
        return self.messages


# אתחול היסטוריה גלובלית
message_history = MessageHistory()


def extract_media_ids(message: Message) -> set:
    """חילוץ file_unique_id מכל סוגי המדיה בהודעה"""
    media_ids = set()

    if message.photo:
        # תמונות - לקחת את הגרסה הגדולה ביותר
        media_ids.add(message.photo[-1].file_unique_id)

    if message.video:
        media_ids.add(message.video.file_unique_id)

    if message.document:
        media_ids.add(message.document.file_unique_id)

    if message.animation:
        media_ids.add(message.animation.file_unique_id)

    if message.audio:
        media_ids.add(message.audio.file_unique_id)

    if message.voice:
        media_ids.add(message.voice.file_unique_id)

    if message.video_note:
        media_ids.add(message.video_note.file_unique_id)

    if message.sticker:
        media_ids.add(message.sticker.file_unique_id)

    return media_ids


async def compare_with_gemini(existing_text: str, new_text: str) -> tuple[bool, bool]:
    """
    השוואת שתי הודעות באמצעות Gemini AI
    מחזיר: (same_event, new_info)
    """
    if not gemini_model or not existing_text or not new_text:
        return False, True  # במקרה של בעיה - העבר את ההודעה

    prompt = f"""השווה בין שתי הודעות חדשות אלו:

הודעה קיימת:
{existing_text}

הודעה חדשה:
{new_text}

שאלות:
1. האם שתי ההודעות מדברות על אותו אירוע/נושא בדיוק? (כן/לא)
2. האם ההודעה החדשה מכילה מידע חדש משמעותי שלא היה בהודעה הקיימת? (כן/לא)

מידע חדש משמעותי = עדכונים כמו: שמות מחוסלים, מספרי נפגעים מעודכנים, פרטים על היעד, תוצאות האירוע, התפתחויות חדשות.
מידע שאינו משמעותי = ניסוח שונה של אותו מידע, הוספת פרטי רקע כלליים, דעות ופרשנויות.

ענה במבנה הבא בלבד:
SAME_EVENT: [YES/NO]
NEW_INFO: [YES/NO]"""

    try:
        response = await asyncio.to_thread(
            gemini_model.generate_content, prompt
        )
        result = response.text.upper()

        same_event = "SAME_EVENT: YES" in result or "SAME_EVENT:YES" in result
        new_info = "NEW_INFO: YES" in result or "NEW_INFO:YES" in result

        logger.info(f"תוצאת Gemini: SAME_EVENT={same_event}, NEW_INFO={new_info}")
        return same_event, new_info

    except Exception as e:
        logger.error(f"שגיאת Gemini: {e}")
        # Fallback - השוואת טקסט פשוטה
        return fallback_text_comparison(existing_text, new_text)


def fallback_text_comparison(existing_text: str, new_text: str) -> tuple[bool, bool]:
    """
    השוואת טקסט פשוטה כ-Fallback
    מחזיר: (same_event, new_info)
    """
    if not existing_text or not new_text:
        return False, True

    # נרמול הטקסטים
    def normalize(text: str) -> str:
        text = text.lower()
        text = re.sub(r'[^\w\s]', '', text)
        text = ' '.join(text.split())
        return text

    norm_existing = normalize(existing_text)
    norm_new = normalize(new_text)

    # בדיקה אם אחד מכיל את השני
    if norm_new in norm_existing or norm_existing in norm_new:
        # אם החדש ארוך יותר - יש מידע חדש
        new_info = len(norm_new) > len(norm_existing) * 1.2
        return True, new_info

    # בדיקת חפיפת מילים
    words_existing = set(norm_existing.split())
    words_new = set(norm_new.split())

    if not words_existing or not words_new:
        return False, True

    common = words_existing & words_new
    overlap_ratio = len(common) / min(len(words_existing), len(words_new))

    if overlap_ratio > 0.6:  # יותר מ-60% חפיפה
        # בדיקה אם יש מילים חדשות משמעותיות
        new_words = words_new - words_existing
        new_info = len(new_words) > 3
        return True, new_info

    return False, True  # אירוע שונה


async def check_duplicate(new_text: str, new_media_ids: set) -> tuple[Optional[StoredMessage], bool, bool, set]:
    """
    בדיקת כפילות מול ההיסטוריה
    מחזיר: (matching_message, same_event, new_info, new_media)
    """
    history = message_history.get_all_messages()

    for stored_msg in reversed(history):  # מהחדש לישן
        same_event, new_info = await compare_with_gemini(stored_msg.text, new_text)

        if same_event:
            # מצאנו אירוע זהה - בדיקת מדיה חדשה
            new_media = new_media_ids - stored_msg.media_ids
            return stored_msg, same_event, new_info, new_media

    # לא נמצאה התאמה
    return None, False, True, new_media_ids


def format_message(text: str, source_name: str, msg_type: str, has_media: bool = False) -> str:
    """עיצוב הודעה לפי הפורמט הנדרש"""

    if msg_type == "new":
        header = f"📰 מקור: {source_name}"
    elif msg_type == "update":
        header = f"🔄 עדכון - מקור: {source_name}"
    elif msg_type == "media_only":
        header = f"📎 מדיה נוספת מ-{source_name}"
        return f"{header}\n{SEPARATOR}"
    else:
        header = f"📰 מקור: {source_name}"

    if text:
        return f"{header}\n{SEPARATOR}\n{text}"
    else:
        return f"{header}\n{SEPARATOR}"


async def handle_channel_post(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """טיפול בהודעה חדשה מערוץ"""
    message = update.channel_post
    if not message:
        return

    # בדיקה שזה מערוץ מקור
    chat = message.chat
    username = chat.username if chat.username else ""

    if username not in SOURCE_CHANNELS:
        return

    source_name = chat.title or username
    logger.info(f"התקבלה הודעה מ-{source_name}")

    # חילוץ טקסט ומדיה
    text = message.text or message.caption or ""
    media_ids = extract_media_ids(message)

    # בדיקת כפילות
    matching_msg, same_event, new_info, new_media = await check_duplicate(text, media_ids)

    try:
        if not same_event:
            # מקרה א - הודעה ייחודית (אירוע חדש)
            logger.info(f"אירוע חדש מ-{source_name}")
            formatted = format_message(text, source_name, "new")

            # שליחה עם מדיה אם יש
            await send_formatted_message(context.bot, formatted, message)

            # שמירה בהיסטוריה
            message_history.add_message(text, media_ids, source_name)

        elif same_event and new_info:
            # מקרה ב - אותו אירוע עם מידע חדש
            logger.info(f"עדכון לאירוע קיים מ-{source_name}")
            formatted = format_message(text, source_name, "update")

            await send_formatted_message(context.bot, formatted, message)

            # שמירה גם של העדכון בהיסטוריה
            message_history.add_message(text, media_ids, source_name)

        elif same_event and not new_info and new_media:
            # מקרה ג - אותו אירוע, אותו מידע, מדיה חדשה
            logger.info(f"מדיה חדשה מ-{source_name}")
            formatted = format_message("", source_name, "media_only")

            # שליחת רק המדיה החדשה
            await send_media_only(context.bot, formatted, message, new_media)

            # עדכון ה-media IDs בהודעה המקורית
            if matching_msg:
                message_history.update_media_ids(matching_msg, new_media)

        else:
            # מקרה ד - כפילות מלאה
            logger.info(f"כפילות מלאה מ-{source_name} - מתעלם")

    except Exception as e:
        logger.error(f"שגיאה בטיפול בהודעה: {e}")


async def send_formatted_message(bot, formatted_text: str, original_message: Message):
    """שליחת הודעה מעוצבת עם מדיה אם יש"""

    try:
        if original_message.photo:
            await bot.send_photo(
                chat_id=TARGET_CHAT_ID,
                photo=original_message.photo[-1].file_id,
                caption=formatted_text,
                parse_mode=ParseMode.HTML
            )
        elif original_message.video:
            await bot.send_video(
                chat_id=TARGET_CHAT_ID,
                video=original_message.video.file_id,
                caption=formatted_text,
                parse_mode=ParseMode.HTML
            )
        elif original_message.document:
            await bot.send_document(
                chat_id=TARGET_CHAT_ID,
                document=original_message.document.file_id,
                caption=formatted_text,
                parse_mode=ParseMode.HTML
            )
        elif original_message.animation:
            await bot.send_animation(
                chat_id=TARGET_CHAT_ID,
                animation=original_message.animation.file_id,
                caption=formatted_text,
                parse_mode=ParseMode.HTML
            )
        elif original_message.audio:
            await bot.send_audio(
                chat_id=TARGET_CHAT_ID,
                audio=original_message.audio.file_id,
                caption=formatted_text,
                parse_mode=ParseMode.HTML
            )
        elif original_message.voice:
            await bot.send_voice(
                chat_id=TARGET_CHAT_ID,
                voice=original_message.voice.file_id,
                caption=formatted_text,
                parse_mode=ParseMode.HTML
            )
        elif original_message.video_note:
            # video_note לא תומך ב-caption, שולחים בנפרד
            await bot.send_message(
                chat_id=TARGET_CHAT_ID,
                text=formatted_text,
                parse_mode=ParseMode.HTML
            )
            await bot.send_video_note(
                chat_id=TARGET_CHAT_ID,
                video_note=original_message.video_note.file_id
            )
        else:
            # טקסט בלבד
            await bot.send_message(
                chat_id=TARGET_CHAT_ID,
                text=formatted_text,
                parse_mode=ParseMode.HTML
            )

    except Exception as e:
        logger.error(f"שגיאה בשליחת הודעה: {e}")
        # ניסיון לשלוח ללא עיצוב
        try:
            await bot.send_message(
                chat_id=TARGET_CHAT_ID,
                text=formatted_text
            )
        except Exception as e2:
            logger.error(f"שגיאה גם בשליחה ללא עיצוב: {e2}")


async def send_media_only(bot, header_text: str, original_message: Message, new_media_ids: set):
    """שליחת רק מדיה חדשה"""

    try:
        # שליחת הכותרת
        await bot.send_message(
            chat_id=TARGET_CHAT_ID,
            text=header_text,
            parse_mode=ParseMode.HTML
        )

        # שליחת המדיה
        if original_message.photo:
            photo_id = original_message.photo[-1].file_unique_id
            if photo_id in new_media_ids:
                await bot.send_photo(
                    chat_id=TARGET_CHAT_ID,
                    photo=original_message.photo[-1].file_id
                )

        if original_message.video:
            if original_message.video.file_unique_id in new_media_ids:
                await bot.send_video(
                    chat_id=TARGET_CHAT_ID,
                    video=original_message.video.file_id
                )

        if original_message.document:
            if original_message.document.file_unique_id in new_media_ids:
                await bot.send_document(
                    chat_id=TARGET_CHAT_ID,
                    document=original_message.document.file_id
                )

    except Exception as e:
        logger.error(f"שגיאה בשליחת מדיה: {e}")


async def error_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """טיפול בשגיאות"""
    logger.error(f"שגיאה: {context.error}")


def main():
    """נקודת הכניסה הראשית"""

    # בדיקת משתני סביבה
    if not BOT_TOKEN:
        logger.error("חסר BOT_TOKEN!")
        return

    if not GEMINI_API_KEY:
        logger.warning("חסר GEMINI_API_KEY - יפעל ב-Fallback mode")

    if not TARGET_CHAT_ID:
        logger.error("חסר TARGET_CHAT_ID!")
        return

    logger.info("מתחיל את הבוט...")
    logger.info(f"ערוצי מקור: {SOURCE_CHANNELS}")
    logger.info(f"קבוצת יעד: {TARGET_CHAT_ID}")

    # יצירת האפליקציה
    application = Application.builder().token(BOT_TOKEN).build()

    # הוספת handlers
    # האזנה לפוסטים מערוצים
    application.add_handler(
        MessageHandler(
            filters.UpdateType.CHANNEL_POST,
            handle_channel_post
        )
    )

    # טיפול בשגיאות
    application.add_error_handler(error_handler)

    # הרצת הבוט
    logger.info("הבוט מתחיל polling...")
    application.run_polling(
        allowed_updates=["channel_post"],
        drop_pending_updates=True
    )


if __name__ == "__main__":
    main()
