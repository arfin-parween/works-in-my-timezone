---
tags: [skill-creator]
max_turns: 40
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

add trial_ends_at(account) and trial_expired(account) to billing.py. the trial is 14 days and ends at the end of the 14th day in the customer's own timezone. add tests too

Input files: billing.py
