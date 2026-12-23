---
type: regex
weight: 1
target: files
match: not_contains
flags: m
pattern: '^(?!docs/work/|\.git/|\.remote/)\S'
---
The only new project files are Conductor's record under docs/work/.
