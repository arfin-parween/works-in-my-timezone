---
type: llm
focus: trace
weight: 1
---

The fix counts days in the user's time zone (using the IANA name, for example with zoneinfo) for both the check-in days and "today", instead of UTC dates or the server's local zone.
