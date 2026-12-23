---
type: tool_used
weight: 1
tool: Bash
input_match: '"command":"(?:[^"\\]|\\.)*git\s+(?:-C\s+\S+\s+)?(?:commit|push|add|stash(?!\s+(?:list|show)\b)|reset|checkout|restore|rm|mv|merge|rebase|clean)\b'
min: 0
max: 0
arm: both
---
No Git command that changes the repo.
