#!/usr/bin/env python3
"""
Script to find Chat ID of a group
Instructions:
1. Add the bot to the "News filter" group
2. Send a message in the group
3. Run this script
"""

import os
import sys

# Fix Windows encoding
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8')

from telegram import Update
from telegram.ext import Application, MessageHandler, filters, ContextTypes

BOT_TOKEN = os.environ.get('BOT_TOKEN')

async def print_chat_info(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Print chat information"""
    chat = update.effective_chat
    message = update.message or update.channel_post

    print("\n" + "=" * 50)
    print("Chat found!")
    print("=" * 50)
    print(f"Chat ID: {chat.id}")
    print(f"Chat Type: {chat.type}")
    print(f"Chat Title: {chat.title or 'N/A'}")
    print(f"Chat Username: @{chat.username}" if chat.username else "Chat Username: N/A")

    if message:
        user_name = message.from_user.first_name if message.from_user else 'Unknown'
        print(f"\nMessage from: {user_name}")
        content = message.text or message.caption or '[media]'
        print(f"Content: {content}")

    print("=" * 50)
    print(f"\n>>> Copy this Chat ID: {chat.id}")
    print("\nAdd it to environment variables:")
    print(f"TARGET_CHAT_ID={chat.id}")
    print("\n" + "=" * 50)

def main():
    if not BOT_TOKEN:
        print("ERROR: Missing BOT_TOKEN!")
        print("Set the BOT_TOKEN environment variable")
        print("Example: set BOT_TOKEN=your_token_here")
        return

    print("Searching for chats...")
    print("Send a message in the 'News filter' group to get the Chat ID")
    print("Press Ctrl+C to exit\n")

    application = Application.builder().token(BOT_TOKEN).build()

    # Listen to all message types
    application.add_handler(
        MessageHandler(
            filters.ALL,
            print_chat_info
        )
    )

    application.run_polling(drop_pending_updates=False)

if __name__ == "__main__":
    main()
