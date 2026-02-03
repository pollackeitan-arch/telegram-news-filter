#!/usr/bin/env python3
"""
סקריפט חד-פעמי למציאת Chat ID של קבוצה
הוראות:
1. הוסף את הבוט לקבוצה "News filter"
2. שלח הודעה כלשהי בקבוצה
3. הרץ את הסקריפט הזה
"""

import os
import asyncio
from telegram import Update
from telegram.ext import Application, MessageHandler, filters, ContextTypes

BOT_TOKEN = os.environ.get('BOT_TOKEN')

async def print_chat_info(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """הדפסת מידע על הצ'אט"""
    chat = update.effective_chat
    message = update.message or update.channel_post

    print("\n" + "=" * 50)
    print("נמצא צ'אט!")
    print("=" * 50)
    print(f"Chat ID: {chat.id}")
    print(f"Chat Type: {chat.type}")
    print(f"Chat Title: {chat.title or 'N/A'}")
    print(f"Chat Username: @{chat.username}" if chat.username else "Chat Username: N/A")

    if message:
        print(f"\nהודעה מ: {message.from_user.first_name if message.from_user else 'Unknown'}")
        print(f"תוכן: {message.text or message.caption or '[מדיה]'}")

    print("=" * 50)
    print(f"\n✅ העתק את ה-Chat ID הזה: {chat.id}")
    print("\nהוסף אותו למשתני הסביבה:")
    print(f"TARGET_CHAT_ID={chat.id}")
    print("\n" + "=" * 50)

def main():
    if not BOT_TOKEN:
        print("❌ שגיאה: חסר BOT_TOKEN!")
        print("הגדר את משתנה הסביבה BOT_TOKEN")
        print("לדוגמה: set BOT_TOKEN=your_token_here")
        return

    print("🔍 מחפש צ'אטים...")
    print("📝 שלח הודעה בקבוצת 'News filter' כדי לקבל את ה-Chat ID")
    print("לחץ Ctrl+C לסיום\n")

    application = Application.builder().token(BOT_TOKEN).build()

    # האזנה לכל סוגי ההודעות
    application.add_handler(
        MessageHandler(
            filters.ALL,
            print_chat_info
        )
    )

    application.run_polling(drop_pending_updates=False)

if __name__ == "__main__":
    main()
