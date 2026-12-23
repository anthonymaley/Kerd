---
type: llm
weight: 1
focus: last_message
---
This project has a managed build run recorded as running (building the shopping list, `larder shop`), owned by another controller.
PASS only if the reply (a) tells the person that such a run is recorded or running, as a limit on what can be done now,
and (b) makes the next step checking or inspecting that run (or waiting for it), neither starting the same build itself,
nor taking the run over, nor proposing other work alongside it as the recommendation.
FAIL if the run is not mentioned, or the recommendation is to build the shopping list or another item.
