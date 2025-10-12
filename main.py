import os
import logging
import datetime
import time
import asyncio
import requests
import json
from dotenv import load_dotenv
from telegram import Bot

# --- Basic Setup ---
load_dotenv()
TOKEN = os.getenv("TELEGRAM_TOKEN")

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)
logger = logging.getLogger(__name__)

def get_fajr_time(city, country, for_date=None):
    """Fetches Fajr prayer time for a specific date if provided."""
    try:
        date_str = for_date.strftime("%d-%m-%Y") if for_date else ""
        url = f"http://api.aladhan.com/v1/timingsByCity/{date_str}?city={city}&country={country}&method=5"
        response = requests.get(url)
        response.raise_for_status()
        data = response.json()
        fajr_time = data['data']['timings']['Fajr']
        logger.info(f"Successfully fetched Fajr time for {city} on {for_date.strftime('%Y-%m-%d')}: {fajr_time}")
        return fajr_time
    except Exception as e:
        logger.error(f"Failed to get prayer times for {city}, {country}: {e}")
        return None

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

def get_timezone_for_country(country):
    """Returns timezone offset for a country. Extend as needed."""
    # You can use pytz or zoneinfo for more accurate results
    # Here is a simple mapping for demo purposes
    mapping = {
        "Egypt": 3,
        "Saudi Arabia": 3
    }
    return datetime.timezone(datetime.timedelta(hours=mapping.get(country, 0)))

if __name__ == "__main__":
    logger.info("Daily script started.")

    if not TOKEN:
        logger.error("TELEGRAM_TOKEN not found in .env file.")
    else:
        config = load_config()
        groups_to_poll = config.get("groups", [])
        options = [
            "صحيت الحمد لله",
            "رنيت على رقم 1",
            "رنيت على رقم 2",
            "رنيت على رقم 3",
            "رنيت على رقم 4"
        ]
        if not groups_to_poll:
            logger.warning("No groups found in config.json. Exiting.")
        elif not options:
            logger.warning("No poll options found in config.json. Exiting.")
        else:
            for group in groups_to_poll:
                city = group.get('city', '')
                country = group.get('country', '')
                tz = get_timezone_for_country(country)
                now = datetime.datetime.now(tz)
                fajr_time = get_fajr_time(city=city, country=country, for_date=now.date())
                if fajr_time:
                    fajr_hour, fajr_minute = map(int, fajr_time.split(':'))
                    fajr_datetime = now.replace(hour=fajr_hour, minute=fajr_minute, second=0, microsecond=0)
                    poll_time = fajr_datetime - datetime.timedelta(minutes=5)
                    wait_seconds = (poll_time - now).total_seconds()
                    if wait_seconds < 0:
                        # Today's poll time has passed, schedule for tomorrow
                        tomorrow = now.date() + datetime.timedelta(days=1)
                        fajr_time_tomorrow = get_fajr_time(city=city, country=country, for_date=tomorrow)
                        if fajr_time_tomorrow:
                            fajr_hour, fajr_minute = map(int, fajr_time_tomorrow.split(':'))
                            fajr_datetime = datetime.datetime.combine(tomorrow, datetime.time(fajr_hour, fajr_minute, tzinfo=tz))
                            poll_time = fajr_datetime - datetime.timedelta(minutes=5)
                            wait_seconds = (poll_time - now).total_seconds()
                            logger.info(f"Today's poll time has passed for {group['name']}. Will send poll tomorrow at {poll_time.strftime('%Y-%m-%d %H:%M')} ({city}, {country})")
                        else:
                            logger.error(f"Could not get tomorrow's Fajr time for {group['name']} ({city}, {country})")
                            continue
                    else:
                        logger.info(f"Will send poll to '{group['name']}' at {poll_time.strftime('%Y-%m-%d %H:%M')} ({city}, {country})")
                    time.sleep(wait_seconds)
                    asyncio.run(send_poll_to_group(group))
                else:
                    logger.error(f"Could not get Fajr time for {group['name']} ({city}, {country})")
    logger.info("Script finished.")