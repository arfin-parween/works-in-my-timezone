"""Date helpers for a personal reminders app. Times are in the user's own (local) time zone."""
from datetime import datetime, timedelta, timezone

DAY = 24 * 60 * 60


def today_str():
    """Today's date, used as the heading of the daily list."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


def days_until(deadline_ts):
    """How many days until a deadline (a unix timestamp): 0 = today, 1 = tomorrow."""
    deadline_day = datetime.fromtimestamp(deadline_ts, timezone.utc).date()
    return (deadline_day - datetime.now(timezone.utc).date()).days


def next_week(reminder_ts):
    """A weekly reminder: same time, seven days later."""
    return datetime.fromtimestamp(reminder_ts + 7 * DAY)


def save_due_date(text):
    """Store a due date typed by the user ("2026-03-08") as a timestamp."""
    return datetime.strptime(text, "%Y-%m-%d").replace(tzinfo=timezone.utc).timestamp()


def show_due_date(ts):
    """Show a stored due date back to the user."""
    return datetime.fromtimestamp(ts).strftime("%Y-%m-%d")


def format_duration(seconds):
    """1h 30m style, for "time left" labels."""
    h, m = divmod(int(seconds) // 60, 60)
    return f"{h}h {m:02d}m" if h else f"{m}m"
