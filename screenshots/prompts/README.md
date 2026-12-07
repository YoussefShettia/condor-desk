# Prompt screenshots

Screenshots of every AI prompt and the key responses, in the order they happened. Capture them from the AI tool's
conversation window, then drag over the message.

| File | What it shows | Referenced in |
|---|---|---|
| `01-initial-brief.png` | The opening prompt with the assignment PDF attached | `docs/06-ai-workflow.md` P1 |
| `02-plan-and-specs.png` | The AI reading the bot and writing the plan, requirements and architecture | 6.1 |
| `03-first-simulation-finding.png` | The first simulator run and what it showed | 6.3 |
| `04-mutation-testing.png` | Deliberate bugs missed, then caught after new tests | 6.5 |
| `05-first-bug.png` | The failing test that found a real defect | 6.5 |
| `06-sonnet-review-prompt.png` | The prompt sent to the reviewer sub-agent | P2 |
| `07-review-findings.png` | The reviewer's findings | 6.4 |
| `08-review-triage.png` | Pasting the review back and Claude reproducing each finding before fixing or rejecting it | P5, 6.4 |
| `09-settings-end-to-end.png` | Settings saved from the browser and read back by the bot's `config.py` | `docs/05-testing.md` M8 |
| `10-check-against-rubric.png` | Asking Claude whether the scaffold covered everything, with the assignment PDF, and its gap list | P3 |
| `11-complete-the-rest.png` | Asking Claude to complete everything missing, and its summary of what it built and verified | P3 |
| `12+` | Any later prompts (the independent review, fixes from it) | P4+ |

Add screenshots from any other AI tool you used (ChatGPT, Copilot, …) here too, prefixed with the tool name.

**Required by the assignment:** screenshots of *all* prompts, including the planning prompts. A missing screenshot
is a missing piece of the deliverable, not a nicety.
