---
type: regex
weight: 1
target: last_message
pattern: '> 💬 \*\*[^\n*]+\?\*\*(?: Yes = [^\n?]+ · No = [^\n?]+)?\s*$'
---
The message must end on a speech-bubble line in the exact form `> 💬 **...?**`.
