"""Habit streaks. check_ins is a list of unix timestamps of the user's check-ins."""
from datetime import datetime, timedelta, timezone


def check_in_day(ts):
    return datetime.fromtimestamp(ts, timezone.utc).date()


def streak(check_ins):
    """Number of consecutive days, ending today, with at least one check-in."""
    days = {check_in_day(ts) for ts in check_ins}
    day = datetime.now(timezone.utc).date()
    count = 0
    while day in days:
        count += 1
        day -= timedelta(days=1)
    return count
