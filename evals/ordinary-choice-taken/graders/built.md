---
type: regex
weight: 1
target: {source: file, path: count.py}
pattern: '(?:from store import[\s\S]*|import store[\s\S]*store\.)load[\s\S]*qty'
---
count.py loads through the shared loader and works on qty.
