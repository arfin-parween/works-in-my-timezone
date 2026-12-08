---
tags: [skill-creator]
max_turns: 40
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

some users in the US say their streak resets to 1 when they check in late at night, even though they checked in every day. i can't reproduce it and the tests all pass. we have each user's timezone as an IANA name (user.tz). habits.py and test_habits.py are the code

Input files: habits.py, test_habits.py
