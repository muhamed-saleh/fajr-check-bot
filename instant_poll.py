import os
import logging
import datetime
import asyncio
import json
from dotenv import load_dotenv
from telegram import Bot

load_dotenv()
TOKEN = os.getenv("TELEGRAM_TOKEN")

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)
logger = logging.getLogger(__name__)

def load_config():
    try:
        with open('config.json', 'r', encoding='utf-8') as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        logger.error("config.json file not found or is empty/invalid.")
        return {"groups": [], "options": []}

async def send_poll_to_group(group):
    bot = Bot(token=TOKEN)
    today = datetime.date.today()
    arabic_months = {
        1: "يناير", 2: "فبراير", 3: "مارس", 4: "أبريل", 5: "مايو", 6: "يونيو",
        7: "يوليو", 8: "أغسطس", 9: "سبتمبر", 10: "أكتوبر", 11: "نوفمبر", 12: "ديسمبر"
    }
    date_str = f"{today.day} {arabic_months.get(today.month, '')} {today.year}"
    city = group.get('city', '')
    country = group.get('country', '')
    chat_id = group.get('id')
    group_name = group.get('name', 'Unknown Group')
    if not chat_id:
        return

    # First poll: Did you wake up?
    question1 = f"({date_str}) - صحيت؟ ({city}, {country})"
    options1 = ["صحيت وللا لسا", "لسا مصحيتش"]
    try:
        logger.info(f"Sending wake-up poll to '{group_name}' (ID: {chat_id})")
        await bot.send_poll(
            chat_id=chat_id,
            question=question1,
            options=options1,
            is_anonymous=False,
            allows_multiple_answers=False
        )
        logger.info(f"Wake-up poll sent successfully to '{group_name}'!")
        await asyncio.sleep(1)
    except Exception as e:
        logger.error(f"Failed to send wake-up poll to '{group_name}'. Error: {e}")

    # Second poll: Who did you ring?
    question2 = f"({date_str}) - من رنيت عليه؟ ({city}, {country})"
    options2 = [
        "رنيت على رقم 1",
        "رنيت على رقم 2",
        "رنيت على رقم 3",
        "رنيت على رقم 4"
    ]
    try:
        logger.info(f"Sending ringing poll to '{group_name}' (ID: {chat_id})")
        await bot.send_poll(
            chat_id=chat_id,
            question=question2,
            options=options2,
            is_anonymous=False,
            allows_multiple_answers=True
        )
        logger.info(f"Ringing poll sent successfully to '{group_name}'!")
        await asyncio.sleep(1)
    except Exception as e:
        logger.error(f"Failed to send ringing poll to '{group_name}'. Error: {e}")

if __name__ == "__main__":
    logger.info("Instant poll script started.")
    if not TOKEN:
        logger.error("TELEGRAM_TOKEN not found in .env file.")
    else:
        config = load_config()
        groups_to_poll = config.get("groups", [])
        if not groups_to_poll:
            logger.warning("No groups found in config.json. Exiting.")
        else:
            for group in groups_to_poll:
                asyncio.run(send_poll_to_group(group))
    logger.info("Script finished.")