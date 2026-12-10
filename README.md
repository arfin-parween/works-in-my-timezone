# works-in-my-timezone

**Day 5 of [30 Days of Claude Skills](https://github.com/arfin-parween/30-days-of-claude-skills)**

![Before and after: the same tests run in 8 time zones at 10:00 and 23:30; 10 of 16 runs fail before the fix, 16 of 16 pass after](assets/before-after.png)

The tests pass on your laptop. They'd fail for most of your users.

`works-in-my-timezone` makes Claude run your tests in 8 time zones and at risky clock times like 23:30, find the date bugs your own zone hides, and fix the code until every run passes.

Here's a small reminders app with AI-written code and tests, all green on a laptop in India:

```
8 time zones x 2 clock time(s) = 16 runs

                       2026-03-06T10:00  2026-03-06T23:30
UTC                                  ok                ok
Pacific/Honolulu              1 failing         3 failing
America/Los_Angeles           2 failing         4 failing
America/New_York              2 failing         4 failing
Europe/London                        ok                ok
Asia/Kolkata                         ok                ok
Australia/Sydney              1 failing         1 failing
Pacific/Auckland              1 failing         1 failing

10 of 16 runs failed.

Which tests fail where:
  ScheduleTests.test_due_date_round_trip
      fails in 6 run(s): Pacific/Honolulu, America/Los_Angeles, America/New_York
  ScheduleTests.test_deadline_tomorrow_morning
      fails in 5 run(s): Pacific/Honolulu at 23:30, America/Los_Angeles at 23:30, ...
  ScheduleTests.test_today_heading
      fails in 5 run(s): Pacific/Honolulu at 23:30, ..., Australia/Sydney at 10:00, Pacific/Auckland at 10:00
  ScheduleTests.test_weekly_reminder_keeps_its_time
      fails in 4 run(s): America/Los_Angeles, America/New_York
```

After the fix: **16 of 16 runs pass**, with the same tests.

## The four bugs

| Code | Who sees it |
|---|---|
| `datetime.now(timezone.utc).strftime("%Y-%m-%d")` as "today" | Americas in the evening, Australia and New Zealand in the morning: the list shows tomorrow's (or yesterday's) date |
| Deadline day taken from the UTC date | same hours: "due tomorrow" says "due today" |
| `reminder_ts + 7 * 86400` for "same time next week" | US users across the DST change: the 9:00 reminder fires at 10:00 |
| Due date typed as `2026-03-08`, stored as UTC midnight | everyone west of UTC, all day: it shows as the 7th |

None of these fail in India (UTC+5:30, no DST) during working hours, so the tests were green. The fix wasn't clever: "today" became the local date, the week became calendar arithmetic, and a due date stays a date. See [`examples/reminders`](examples/reminders).

Run it yourself (Linux, macOS or WSL):

```bash
git clone https://github.com/arfin-parween/works-in-my-timezone
cd works-in-my-timezone/examples/reminders
python3 ../../scripts/tzmatrix.py --cmd "python3 -m unittest test_schedule" --now 2026-03-06T10:00 2026-03-06T23:30
python3 ../../scripts/tzmatrix.py --cmd "IMPL=after python3 -m unittest test_schedule" --now 2026-03-06T10:00 2026-03-06T23:30
```

## How it works

[`scripts/tzmatrix.py`](scripts/tzmatrix.py) runs **your existing test command** once per zone and clock time:

- **Zones:** sets `TZ`. The default 8 cover negative and positive offsets, a half-hour offset (Kolkata), US, EU and southern-hemisphere DST, and the date line. It first checks the OS really applies each zone, so a typo can't give you a fake green.
- **Clock times:** `--now 2026-03-06T23:30` freezes the clock at that local time in every zone. This is automatic for Python (a `sitecustomize` shim covering `time` and `datetime`, pickle-safe) and Node (a `--require` shim for `Date`). Other runtimes get `FAKE_NOW` to plug into their own test clock ([how](references/time-traps.md#freezing-the-clock-in-other-runtimes)).
- **Report:** a zone × time grid, and for each failing test the exact places it fails. It reads failing test names from unittest, pytest, node --test, Jest, Vitest, go test and RSpec output.

Then Claude reads the pattern (UTC− zones at night = a UTC "today"; only DST zones = fixed-length days; ...), decides what each date means (whose day is it? an instant or a calendar date?), fixes the code, and runs the matrix again until it's green. The patterns and fixes for Python, JavaScript and SQL are in [the reference](references/time-traps.md).

It triggers when code handles dates, deadlines, schedules, reminders, billing periods or expiry, and on bug reports like *"only happens at night"*, *"only for some users"* or *"tests fail on CI but not locally"*.

## Install

**Claude Code** (all projects):

```bash
git clone https://github.com/arfin-parween/works-in-my-timezone ~/.claude/skills/works-in-my-timezone
```

For one project only, clone it into `.claude/skills/works-in-my-timezone` inside that project. To update: `git -C ~/.claude/skills/works-in-my-timezone pull`

**Claude.ai**: download the repo as a ZIP (Code → Download ZIP) and upload it under Settings → Capabilities → Skills.

## Requirements

Python 3.9+ (standard library only) on Linux, macOS, WSL or CI. On native Windows, Python and most runtimes ignore zone names like `America/New_York` in `TZ`, so the script stops instead of giving results that are really all your own zone. Use WSL (`wsl python3 ...`).

## Limits

- It moves the clock and zone of the test process, not of a database server or another service. Check those settings separately (covered in the reference).
- The Python shim patches `time` and `datetime`. Code that reads the clock in C extensions isn't moved. Test frameworks' own fake timers (Jest, Vitest, freezegun) take over while active.
- It finds bugs your tests can reach. If no test touches a date function, Claude writes one first.

## License

MIT
