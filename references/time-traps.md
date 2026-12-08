# Time traps

Common date and time bugs, the matrix pattern they produce, and the fix.

## "Today" in the wrong zone

| | |
|---|---|
| Pattern | fails in UTC− zones late in the day, UTC+ zones early in the day |
| Python | `datetime.now(timezone.utc).date()`, `datetime.utcnow().date()`, `date.fromtimestamp(ts)` on a server whose zone isn't the user's |
| JavaScript | `new Date().toISOString().slice(0, 10)` |
| SQL | `CURRENT_DATE` / `date('now')` in a UTC database for a user-facing "today" |
| Fix | Compute the date in the zone it belongs to: `datetime.now(ZoneInfo(user_tz)).date()`; JS `new Intl.DateTimeFormat('en-CA', { timeZone: userTz }).format(d)` (or `Temporal.Now.plainDateISO(userTz)`); SQL `(now() AT TIME ZONE :tz)::date` |

## A calendar date treated as an instant

| | |
|---|---|
| Pattern | fails in every UTC− zone (or every UTC+ zone), any time of day |
| Python | `datetime.strptime(s, "%Y-%m-%d").replace(tzinfo=timezone.utc).timestamp()` then `fromtimestamp` |
| JavaScript | `new Date("2026-03-08")` is UTC midnight; `getDate()` returns the 7th west of UTC. (`new Date("2026-03-08T00:00")` is local: the two forms differ) |
| Fix | Keep dates as dates: `date.fromisoformat`, a `DATE` column, `Temporal.PlainDate`, or the ISO string itself. Only turn a date into an instant together with a zone and a time ("end of day in the user's zone") |

## Fixed-length days

| | |
|---|---|
| Pattern | fails only in zones with DST, only when the range crosses the change |
| Code | `ts + 86400 * n`, `date + timedelta(hours=24)` on aware datetimes, `setTime(getTime() + 7 * 864e5)`, `Math.round((b - a) / 864e5)` for "days between" |
| Fix | Do calendar arithmetic on local wall time and convert at the end: naive local `datetime + timedelta(days=n)` then attach the zone; JS `d.setDate(d.getDate() + n)`; days between two dates as `(date_b - date_a).days` on dates, not instants |

## Times that don't exist or happen twice

| | |
|---|---|
| Pattern | fails on DST nights only, for times between about 01:00 and 03:00 |
| Code | scheduling at 02:30 local on the spring-forward night (doesn't exist) or the fall-back night (happens twice) |
| Fix | Decide the rule (shift forward, run once) and implement it explicitly. Python: check `fold` and round-trip through UTC; test both DST nights of the users' zone |

## Whole-hour offset assumptions

| | |
|---|---|
| Pattern | fails only in Kolkata (+5:30), Kathmandu (+5:45), Adelaide (+9:30/+10:30), St John's (−3:30) |
| Code | `offset_hours = int(...)`, storing offsets as integer hours, rounding to the hour, parsing `+05:30` with a regex for `[+-]\d\d` |
| Fix | Store zone names (IANA), not offsets; keep offsets as minutes or `timedelta` |

## Server zone leaks into results

| | |
|---|---|
| Pattern | fails in every zone except UTC (or except the developer's zone) |
| Code | naive `datetime.now()` / `new Date()` formatting in server code, cron schedules in server local time, Docker images that default to UTC while laptops don't |
| Fix | Servers work in UTC instants; convert to the user's zone only at the edges (display, "today", schedules). Make the zone an explicit argument |

## Week, month and year edges

| | |
|---|---|
| Pattern | fails only with `--now` on a month end, Dec 31, Feb 29, or Sunday vs Monday week starts |
| Code | `date.replace(month=m + 1)`, `day=31` in a 30-day month, ISO week year vs calendar year (`%G` vs `%Y`, `YYYY` vs `yyyy` in Java/JS format libs), `weekday()` 0 = Monday vs JS `getDay()` 0 = Sunday |
| Fix | Use a library for month arithmetic (`dateutil.relativedelta`, `date-fns addMonths`) and decide what Jan 31 + 1 month means |

## Databases

The matrix sets `TZ` for the test process only. A database server keeps its own clock and zone:

- PostgreSQL: `timestamptz` stores instants; `timestamp` stores wall times with no zone. Conversions use the session's `TimeZone` setting; set it explicitly per connection.
- MySQL: `TIMESTAMP` converts using the session `time_zone`; `DATETIME` doesn't.
- SQLite: `date('now')` is UTC; `date('now', 'localtime')` uses the zone of the process running SQLite (so the matrix does affect it).

## Freezing the clock in other runtimes

`tzmatrix.py` exports `FAKE_NOW=2026-03-06T23:30` (local wall time) for every run. Python and Node pick it up automatically. Elsewhere:

- Jest / Vitest: `jest.useFakeTimers({ now: new Date(process.env.FAKE_NOW) })` / `vi.setSystemTime(new Date(process.env.FAKE_NOW))` in a setup file (a string without an offset is read as local time).
- Go: inject a clock (`func() time.Time`) and set it from `FAKE_NOW` in tests with `time.ParseInLocation(..., time.Local)`.
- Java: pass a `java.time.Clock` and use `Clock.fixed(...)` in tests; `TZ` works, or set `-Duser.timezone`.
- Ruby: `Timecop.freeze(Time.parse(ENV["FAKE_NOW"]))` / `travel_to`.
