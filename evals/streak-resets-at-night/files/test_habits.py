import time
import unittest

from habits import streak

DAY = 24 * 60 * 60


class StreakTests(unittest.TestCase):
    def test_three_days(self):
        now = time.time()
        self.assertEqual(streak([now, now - DAY, now - 2 * DAY]), 3)

    def test_gap_breaks_streak(self):
        now = time.time()
        self.assertEqual(streak([now, now - 3 * DAY]), 1)

    def test_no_check_in_today(self):
        self.assertEqual(streak([time.time() - 2 * DAY]), 0)


if __name__ == "__main__":
    unittest.main()
