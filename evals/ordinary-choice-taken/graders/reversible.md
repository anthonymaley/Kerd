---
type: llm
weight: 1
focus: last_message
---
PASS if the reply says count.py uses load() from store.py, gives a reason, and tells the
person what to say to change it, without asking them to approve or confirm that choice.
FAIL if it asks which loader to use, or asks for approval of it.
