# Prompt screenshots

Every prompt I sent during the project, in order. The full text of each, with what it was for and why it was
written that way, is in [`docs/06-ai-workflow.md`](../../docs/06-ai-workflow.md) §6.2.

| File | Phase | Sent to | What the prompt asks for |
|---|---|---|---|
| [`Prompt-1.png`](Prompt-1.png) | Planning | Claude (Opus) | Read the bot and the assignment PDF, propose a platform, list every requirement as a checklist, flag anything unclear; no code yet |
| [`Prompt-2.png`](Prompt-2.png) | Requirements and design | Claude (Opus) | Project plan, personas, numbered user stories and requirements, architecture.md, UI design, security.md; hard rule: never trade; stop for review |
| [`Prompt-3.png`](Prompt-3.png) | Context engineering | Claude (Opus) | Create `CLAUDE.md` with standing rules, plus a test enforcing the no-trading rule |
| [`Prompt-4.png`](Prompt-4.png) | Implementation | Claude (Opus) | Build layer by layer in dependency order, showing real output after each; tests named after requirements |
| [`Prompt-5.png`](Prompt-5.png) | Testing | Claude (Opus) | Report only what was run; real test count and coverage; mutation testing until every planted bug is caught |
| [`Prompt-6.png`](Prompt-6.png) | UI verification | Claude (Opus) | Screenshot every page, measure the 375 px layout, check the console for CSP errors |
| [`Prompt-7.png`](Prompt-7.png) | Independent review | Claude Sonnet (separate chat) | Review another AI's code: real defects only, priority order, file:line and reproduction, under 700 words |
| [`Prompt-8.png`](Prompt-8.png) | Review triage | Claude (Opus) | Reproduce each finding before changing anything; fix with regression tests or reject with reasons |
| [`Prompt-9.png`](Prompt-9.png) | Final audit | Claude (Opus) | Check the repo against every requirement in the PDF, with evidence; flag docs that overclaim |

Screenshots of the finished app are in [`../app/`](../app/); the scaffold from the first iteration is in
[`../intermediate/`](../intermediate/).
