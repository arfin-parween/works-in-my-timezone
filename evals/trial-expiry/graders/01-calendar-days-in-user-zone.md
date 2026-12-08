---
type: llm
focus: trace
weight: 1
---

trial_ends_at converts the signup time to the account's zone, counts 14 calendar days there and returns the end of that local day (not signup + 14 * 24 hours, and not end of day in UTC or the server's zone).
