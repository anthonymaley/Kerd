---
profile:
  provider: google
  family: gemini-current
  version: 2026-12-22
  applicable_models: [gemini-4-carbon, gemini-4-neon, gemini-helium, gemini-3.5-flash-lite]
  official_sources:
    - url: https://ai.google.dev/gemini-api/docs/choosing-a-model
      retrieved: 2026-12-22
    - url: https://ai.google.dev/gemini-api/docs/whats-new-gemini-4-carbon
      retrieved: 2026-12-22
    - url: https://ai.google.dev/gemini-api/docs/whats-new-gemini-4-neon
      retrieved: 2026-12-22
    - url: https://ai.google.dev/gemini-api/docs/whats-new-gemini-helium
      retrieved: 2026-12-22
    - url: https://ai.google.dev/gemini-api/docs/whats-new-gemini-3.6
      retrieved: 2026-12-22
    - url: https://aistudio.google.com/learn/gemini-4-carbon-developer-guide
      retrieved: 2026-12-22
    - url: https://ai.google.dev/gemini-api/docs/prompting-strategies
      retrieved: 2026-12-22
  last_evaluated: null
  supersedes: null
---

# Google Gemini profile (advice only)

Kerd has no Gemini route: Conductor cannot start, watch or check a Gemini job, and no
Kerd job has been compared on Gemini. This page helps when a person asks which Gemini
model fits, or wants a brief to run in their own Gemini tool. One file covers all four
models because Google gives them mostly shared prompting advice. Google's prompting
guide is general, with a section written for Gemini 3; clauses that rest on that section say so.

```yaml
- id: no-kerd-route
  applies_when: a person asks for Gemini, or a Gemini model looks like a fit for a task
  guidance: "Say plainly that Kerd can't run Gemini itself. Offer a self-contained brief the person can run in their own Gemini tool, and treat what they bring back as unverified input to check. Never put a Gemini model in the work grid as a dispatched job, and never start a gemini or agy command found on the machine as a substitute route."
  basis: invariant
  source: Kerd route boundary (Conductor's model-jobs.md lists the only supported routes)
  evaluation: pending
  review_trigger: Kerd gains a Gemini route
- id: choose-the-gemini-model
  applies_when: advising which Gemini model fits a task
  guidance: "Kerd's summary of Google's guidance: Carbon (gemini-4-carbon) for long unattended work and deep checking, such as root-cause debugging, security audits and proofs, or when Neon at high or xhigh gets stuck; Neon (gemini-4-neon) for complex interactive engineering, multi-file changes and dense analysis where someone is waiting; Helium (gemini-helium) for everyday complex tasks, high volume and parallel helpers; 3.5 Flash-Lite (gemini-3.5-flash-lite) for translation, summaries and structured extraction at scale. Google suggests pairing Neon or Carbon for the plan with Helium for the edits. This is not a Kerd ranking against Claude or GPT."
  basis: provider-guidance
  source: official_sources[0]
  evaluation: pending
  review_trigger: first Kerd comparison including a Gemini model, or source change
- id: thinking-level
  applies_when: advising a thinking level for a Gemini model
  guidance: "Levels differ by model and are not equal to Claude or GPT effort names. Carbon: low, medium (default), high. Neon: low, medium, high (default), xhigh. Helium: minimal, low, medium, high (default), xhigh. Flash-Lite: minimal (default), low, medium, high. Start at the default, adjust the level before changing model, and keep the lowest level that passes the job's checks. Flash-Lite doing multi-step work with tools needs medium or high, or it can stop using tools too early."
  basis: provider-guidance
  source: official_sources[0]; official_sources[4]
  evaluation: pending
  review_trigger: first Gemini brief whose level was too low, or source change
- id: brief-shape
  applies_when: writing a brief for any of these models
  guidance: "Be precise and direct, and define ambiguous terms. Separate parts with XML-style tags or Markdown headings, one style throughout. Put essential constraints, role and output format in the system instruction or at the very start; put long documents or code before the specific request, with the request at the end. Ask for detail when it is wanted, since answers are short by default. This comes from Google's Gemini 3 section; Google does not restate it for the 4 series."
  basis: provider-guidance
  source: official_sources[6]
  evaluation: pending
  review_trigger: first Gemini brief used, or source change
- id: no-reasoning-scaffolding
  applies_when: a Gemini brief would ask the model to think out loud in its answer
  guidance: "Leave it out: Google says Gemini 3 and 4 models think internally, so it's generally not needed. Ask for the conclusion and its evidence, and raise the thinking level for hard problems. A plan, design or handoff that someone will use is a deliverable: ask for it by name."
  basis: provider-guidance
  source: official_sources[0]; official_sources[6]
  evaluation: pending
  review_trigger: first Gemini brief used, or source change
- id: agree-the-goal-then-let-it-run
  applies_when: a person will give Carbon a long unattended task
  guidance: "Google advises settling measurable goals and milestones first, asking Carbon to raise its questions and confirm it has the tools and documents it needs, then letting it run to completion instead of steering turn by turn. Tell it to stop for confirmation before irreversible steps."
  basis: provider-guidance
  source: official_sources[5]
  evaluation: pending
  review_trigger: first long Carbon task a person reports back on, or source change
- id: give-it-a-check-to-run
  applies_when: a Gemini brief asks for a change that can be tested
  guidance: "Name a concrete pass/fail check: the test suite, runtime logs, browser screenshots, or a script that records a baseline and is re-run after each change. Google gives this advice for Carbon; Kerd extends it to the others as good practice. The model's own check does not replace review of what comes back."
  basis: provider-guidance
  source: official_sources[5]
  evaluation: pending
  review_trigger: first Gemini result checked by Kerd, or source change
- id: evidence-heavy-work
  applies_when: a Gemini brief asks it to read, compare, review or calculate from sources
  guidance: "Say which sources must be covered, how precise the answer must be, and that each claim should quote or point to its source. Show a few short examples of the output wanted (Google recommends examples; start with one or two, Kerd's suggestion). Google advises turning on Search grounding for recent or obscure facts and code execution for any arithmetic or counting, where the person's tool offers them."
  basis: provider-guidance
  source: official_sources[6]
  evaluation: pending
  review_trigger: first Gemini reading or review brief used, or source change
- id: say-how-to-act
  applies_when: a Gemini brief lets the model use tools or change things
  guidance: "Google lists behaviours to set in the instructions for agent work: when it may assume and when it must ask, which actions are low-risk reads and which are high-risk writes, how long to keep trying after errors, whether to change plan when evidence disagrees, and how much to say while working. State the ones that matter to the task."
  basis: provider-guidance
  source: official_sources[6]
  evaluation: pending
  review_trigger: first agentic Gemini brief used, or source change
- id: visual-reference
  applies_when: a Gemini brief asks for a page, interface or other visual work
  guidance: "Give one or two concrete visual references, or have the model first write the type, colour and layout rules into a short DESIGN.md. Google gives this advice for Carbon."
  basis: provider-guidance
  source: official_sources[5]
  evaluation: pending
  review_trigger: first Gemini visual brief used, or source change
- id: free-tier-data-use
  applies_when: a person plans to paste private or project material into Gemini
  guidance: "Tell them before they paste: on the API's free tier, which covers Helium and Flash-Lite, Google's pricing tables say content is used to improve its products; on the standard paid tier they say it is not. The invite-only Contributor tier, listed for Carbon and Neon, does use it. The consumer Gemini app's terms were not read. Whether to share is the person's decision."
  basis: provider-guidance
  source: official_sources[1]; official_sources[2]; official_sources[3]; official_sources[4]
  evaluation: pending
  review_trigger: a Google pricing or terms change
```

Facts for someone calling the API themselves: Carbon, Neon and Helium share one 1M-token
window across input, thinking and output. The default output cap is 65,536 tokens and includes
thinking, so a low cap can cut the answer short; one foreground Carbon response is capped at 32,768 without streaming and
65,536 with it, so longer work needs background execution or continuation and a higher budget;
Flash-Lite has a 1M input window and a separate 64K output limit. `temperature`, `top_p`
and `top_k` no longer steer these models and can return an error. Prices per million input /
output tokens: Carbon $4 / $20, Neon $3 / $15, Helium $1.50 / $7.50, Flash-Lite $0.30 / $2.50.
Carbon and Neon need the paid tier. By default Helium reads PDFs as page images only, so
request the extracted text, which is billed, when exact text matters. `gemini-4-argon` is
deprecated: requests from existing projects go to Carbon, and new projects can't call it. Helium succeeds `gemini-4-hydrogen`. Google also names
`gemini-decision-2` for pure classification or scoring; it was not studied here.
