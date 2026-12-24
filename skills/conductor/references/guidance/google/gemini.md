---
profile:
  provider: google
  family: gemini-current
  version: 2026-12-24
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
  supersedes: gemini-current@2026-12-22
---

# Google Gemini profile

Kerd starts, watches and cancels a Gemini worker through the installed `agy` command, and can
continue or open its conversation afterwards (checked on agy 1.6.4, 2026-12-24). No Kerd job has been compared on Gemini. One file covers all
four models because Google gives them mostly shared prompting advice. Google's prompting
guide is general, with a section written for Gemini 3; clauses that rest on that section say so.

```yaml
- id: kerd-route
  applies_when: a Gemini model builds or reviews in a Kerd job
  guidance: "Start an editing job with jobs.py and a reading one with Agent (start --provider gemini --kind worker); never start a Kerd job with an agy command of your own, because a bare one uses the person's saved command approvals. Kerd clears those for its jobs, limits edits to the job's folder and never attaches to a shared server. In the probes every shell command tried was refused, ls included, and a refusal ended the turn; Kerd marks such a job failed, though it may already have changed files. So give it work that needs only reading and editing files, name the files, give a review its diff as a file, and let Kerd run the checks. It is told not to use web search or helper agents, but web search isn't blocked. Not a partner, not the conductor. Its limits are read by capacity.py."
  basis: kerd-eval
  source: Kerd entry test and locked-job probes, 2026-12-24, agy 1.6.4, Helium only, at low, medium and high; Carbon and Neon untried
  evaluation: pending
  review_trigger: a new agy version, or the first Gemini build reviewed on real work
- id: kerd-route-models
  applies_when: choosing the model and effort for a Gemini worker
  guidance: "agy names Carbon (gemini-4-carbon), Neon (gemini-4-neon) and Helium (gemini-helium), each with an effort of low, medium or high, and xhigh for all but Carbon. Kerd joins the two. 3.5 Flash-Lite isn't on this route: offer a brief for the person's own Gemini tool instead."
  basis: kerd-eval
  source: agy models, 2026-12-24
  evaluation: pending
  review_trigger: a new agy version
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
  guidance: "In a Kerd job, name the check Kerd will run, since the worker can't. In the person's own tool, name a concrete pass/fail check: the test suite, runtime logs, browser screenshots, or a script that records a baseline and is re-run after each change. Google gives this advice for Carbon; Kerd extends it to the others as good practice. The model's own check does not replace review of what comes back."
  basis: provider-guidance
  source: official_sources[5]
  evaluation: pending
  review_trigger: first Gemini result checked by Kerd, or source change
- id: evidence-heavy-work
  applies_when: a Gemini brief asks it to read, compare, review or calculate from sources
  guidance: "Say which sources must be covered, how precise the answer must be, and that each claim should quote or point to its source. Show a few short examples of the output wanted (Google recommends examples; start with one or two, Kerd's suggestion). For the person's own tool, Google advises turning on Search grounding for recent or obscure facts and code execution for any arithmetic or counting, where the person's tool offers them."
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
  applies_when: private or project material would go to Gemini, through a Kerd worker or pasted by the person
  guidance: "Before the first Gemini job that would see private material, whether code, notes or a diff, and even in a public project, tell the person that how their agy plan treats content was not checked, and let them decide. For the API, tell them before they paste: on the API's free tier, which covers Helium and Flash-Lite, Google's pricing tables say content is used to improve its products; on the standard paid tier they say it is not. The invite-only Contributor tier, listed for Carbon and Neon, does use it. The consumer Gemini app's terms were not read. Whether to share is the person's decision."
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
