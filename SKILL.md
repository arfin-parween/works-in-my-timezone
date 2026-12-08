---
name: works-in-my-timezone
description: Run the project's tests in many time zones and at risky clock times (late evening, after midnight, DST changes) to find date and time bugs that only show up for users or servers elsewhere, then fix the code until every run passes. Use whenever code handles dates, times, deadlines, "today"/"tomorrow", schedules, reminders, recurring events, bookings, billing periods, expiry, cron-like logic or timestamps, when the user reports a bug that "only happens at night", "only for some users", "only in production" or "only on CI", when tests are flaky around midnight or month ends, or before shipping date logic, even if the user didn't mention time zones.
---

# Works In My Timezone

Date code that passes on the author's machine often fails for everyone else. `datetime.now(timezone.utc).date()` is the right "today" only between the hours when UTC and the user agree. `ts + 7 * 86400` is "same time next week" except across a DST change. A date string parsed as UTC midnight displays as the previous day for half the planet. The tests pass because they run in one zone, at office hours, on dates that don't cross a DST change.

This skill makes those conditions part of the test run: the same tests, in a matrix of time zones and frozen clock times, and the code fixed until the whole matrix passes.

## The workflow

### 1. Run the matrix on the current code

```bash
python3 <skill-dir>/scripts/tzmatrix.py --cmd "<the project's test command>" \
  --now 2026-03-06T10:00 2026-03-06T23:30
```

- Default zones: UTC, Honolulu, Los Angeles, New York, London, Kolkata, Sydney, Auckland. These cover negative and positive offsets, a half-hour offset, US, EU and southern-hemisphere DST, and the date line. Add the developer's own zone and the users' main zones with `--add-zones`.
- `--now` sets the clock to that local wall time in each zone. Pick times that split UTC and local dates: late evening (23:30) and morning (10:00) catch most bugs. Add a time just after midnight, the night of a DST change in the users' zones, and a month or year end if the code deals with those.
- The clock is frozen automatically for Python (via `sitecustomize`) and Node (via `--require`). Other runtimes receive `FAKE_NOW` and `TZ` in the environment. Wire `FAKE_NOW` into the project's test clock, or run without `--now`.
- Run it on Linux, macOS, WSL or CI. Native Windows ignores IANA `TZ` names for most runtimes, and the script refuses to give false greens there.
- Before running, check the tests themselves don't rely on the real date (a test that asserts `2026-03-06` is today); if they do, `--now` on that date keeps them meaningful.

The report shows a zone × time grid, and for each failing test where it fails. Read it before changing anything: the pattern usually names the bug.

| Fails in | Usually means |
|---|---|
| UTC− zones in the evening, UTC+ zones in the morning | "today" or a date computed in UTC instead of the user's zone |
| All UTC− zones, any time | a date-only value stored or parsed as UTC midnight |
| Only zones with DST, only across the change date | fixed 24 h / 86,400 s days, or naive arithmetic on aware times |
| Only Kolkata / Kathmandu / Adelaide | code assuming whole-hour offsets |
| Every zone except UTC | the code or the test assumes the server runs in UTC |
| Different zones each run, no pattern | the test reads the real clock; freeze it with `--now` |

`references/time-traps.md` has these with fixes for Python, JavaScript and SQL.

### 2. Decide what each date means

Most fixes are a decision, not a formula. For each failing piece, settle:

- **Whose day is it?** The user's zone (reminders, "due today", daily limits), the business's zone (store opening hours, payroll), or UTC (logs, API timestamps). Ask the user if the code doesn't say.
- **Is it an instant or a calendar date?** A birthday or due date is a date: store `2026-03-08`, not a timestamp. A meeting is a local time in a named zone: store `09:00 Europe/London`, not an offset.
- **Is it elapsed time or calendar time?** "24 hours later" and "same time tomorrow" differ twice a year.

Fix the code, not the tests. Only change a test when it encodes the wrong meaning, and say so.

### 3. Re-run until the matrix is green

Run the same command again, with the same zones and times, and every new time the fix touched (for example the DST night of a zone you added). Then add tests that pin the cases you found with explicit dates, so they fail in any zone (for example a weekly reminder starting just before the DST change in the users' zone).

### 4. Keep it running

Offer to add the matrix to CI so it stays fixed. In GitHub Actions:

```yaml
- run: python3 path/to/tzmatrix.py --cmd "pytest -q" --now 2026-03-06T10:00 2026-03-06T23:30
```

(Copy `scripts/` into the repo or a tools folder; it is standard-library Python.)

### 5. Report

```
## Time zone check: reminders

Matrix: 8 zones x 2 clock times (10:00 and 23:30 local)
Before: 10 of 16 runs failed (passed only in UTC, London and Kolkata)
After:  16 of 16 runs pass

| Test                      | Failed in                               | Cause                                  | Fix |
|---------------------------|-----------------------------------------|----------------------------------------|-----|
| test_today_heading        | US zones at 23:30, Sydney/Auckland 10:00 | today taken from the UTC date          | local date |
| test_weekly_reminder      | Los Angeles, New York                   | + 7 * 86400 s across the DST change    | calendar arithmetic on local time |
| ...                       |                                         |                                        |     |

Decisions made: "today" means the user's local date; due dates are stored as dates.
Not covered: <e.g. the cron job runs in the server's zone; check its config>
```

## Scope

- No date or time handling in the change: skip it and say so in one line.
- One helper function: run a smaller matrix (3-4 zones, 2 times).
- The bug is in the database or another service (SQL `NOW()`, the DB server's zone): the matrix can't move those clocks; check the connection or session time zone setting instead (see the reference).
