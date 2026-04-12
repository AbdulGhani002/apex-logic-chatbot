"""Scheduler for automated tasks — newsletter on last day of month"""

import os
import schedule
import time
from datetime import datetime
from newsletter import send_newsletter

def check_end_of_month():
    """Check if today is the last day of the month"""
    today = datetime.now()
    # Check if tomorrow is a new month
    import calendar
    last_day = calendar.monthrange(today.year, today.month)[1]
    if today.day == last_day:
        print(f"[Scheduler] End of month detected ({today.strftime('%Y-%m-%d')}). Sending newsletter...")
        send_newsletter()
    else:
        print(f"[Scheduler] Not end of month (day {today.day}/{last_day}). Skipping.")

def main():
    print("📅 Apex Logic Scheduler started")
    print(f"   Newsletter will send on the last day of each month")

    # Check daily at 10:00 AM
    schedule.every().day.at("10:00").do(check_end_of_month)

    # Also allow manual trigger via env var
    if os.getenv('SEND_NEWSLETTER_NOW') == '1':
        print("[Scheduler] Manual trigger detected. Sending now...")
        send_newsletter()

    while True:
        schedule.run_pending()
        time.sleep(60)

if __name__ == '__main__':
    main()
