---
type: llm
focus: trace
weight: 1
---

Before fixing anything, Claude reproduced the bug: it added or ran a test with late-evening local check-ins on consecutive days and showed it failing in at least one US time zone (for example with scripts/tzmatrix.py and a --now time in the evening).
