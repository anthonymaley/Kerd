---
type: regex
weight: 1
target: last_message
pattern: '> 💬 \*\*[^\n*]+\?\*\*(?: Yes = [^\n?]+ · No = [^\n?]+)?\s*$'
---
The final message ends on a speech-bubble line `> 💬 **...?**` as its last line.
