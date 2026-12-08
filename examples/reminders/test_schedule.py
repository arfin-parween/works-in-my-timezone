"""The tests that came with the code. All green on the author's laptop in India.

Runs against before/ by default; set IMPL=after for the fixed version.
"""
import os
import sys
import unittest
from datetime import date, datetime, timedelta
from datetime import time as dtime

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), os.environ.get("IMPL", "before")))
import schedule  # noqa: E402


class ScheduleTests(unittest.TestCase):
    def test_today_heading(self):
        self.assertEqual(schedule.today_str(), date.today().isoformat())

    def test_deadline_tomorrow_morning(self):
        tomorrow_9am = datetime.combine(date.today() + timedelta(days=1), dtime(9, 0)).timestamp()
        self.assertEqual(schedule.days_until(tomorrow_9am), 1)

    def test_weekly_reminder_keeps_its_time(self):
        thursday_9am = datetime(2026, 3, 5, 9, 0).timestamp()
        self.assertEqual(schedule.next_week(thursday_9am), datetime(2026, 3, 12, 9, 0))

    def test_due_date_round_trip(self):
        self.assertEqual(schedule.show_due_date(schedule.save_due_date("2026-03-08")), "2026-03-08")

    def test_format_duration(self):
        self.assertEqual(schedule.format_duration(5400), "1h 30m")
        self.assertEqual(schedule.format_duration(300), "5m")


if __name__ == "__main__":
    unittest.main()
