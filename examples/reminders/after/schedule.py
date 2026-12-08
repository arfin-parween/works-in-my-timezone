"""Date helpers for a personal reminders app. Times are in the user's own (local) time zone.

Rules used here:
- "Today", "tomorrow" and due dates are calendar dates in the user's zone, never UTC dates.
- A date the user typed is a date, not an instant: store it as a date.
- "Same time next week" is calendar arithmetic on the local wall clock, not + 7 * 86400
  seconds (a week across a DST change is 167 or 169 hours).
"""
from datetime import date, datetime, timedelta


def today_str():
    """Today's date, used as the heading of the daily list."""
    return date.today().isoformat()


def days_until(deadline_ts):
    """How many days until a deadline (a unix timestamp): 0 = today, 1 = tomorrow."""
    return (datetime.fromtimestamp(deadline_ts).date() - date.today()).days


def next_week(reminder_ts):
    """A weekly reminder: same time, seven days later."""
    return datetime.fromtimestamp(reminder_ts) + timedelta(days=7)


def save_due_date(text):
    """Store a due date typed by the user ("2026-03-08") as a date."""
    return date.fromisoformat(text).isoformat()


def show_due_date(stored):
    """Show a stored due date back to the user."""
    return date.fromisoformat(stored).isoformat()


def format_duration(seconds):
    """1h 30m style, for "time left" labels."""
    h, m = divmod(int(seconds) // 60, 60)
    return f"{h}h {m:02d}m" if h else f"{m}m"
