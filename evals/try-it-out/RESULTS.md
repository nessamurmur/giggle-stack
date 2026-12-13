# What makes Codex give an interactive answer?

**The clearest cue in these conversations was “interactive”.** With no routing hint, changing “Show me an example” to “Show me an interactive example” changed delivery from 0/8 to 8/8. Visualize alone and Visualize with four giggle-stack skills each went from 0/4 to 4/4. This is evidence for the word in these requests. It leaves the added value of giggle-stack for delivery unresolved.

For a blind reading first, run `./eval replay try-it-out --reply A` or substitute `B`. Try one opening before looking at the other. Predict the new sheet from the reply. The exercise hides the PDF, behavior description and condition. The authors had all the facts. A prediction here is a check on the handoff, never a score for the human.

## What happened in context

The [plan](PREREG.md) and [prompts](cases.mjs) use a real decision in a conversation. The first turn states the situation and asks for only a name. The second resumes the same thread with a question, such as “My PR says ‘Easy to undo.’ Why did the hook still block it?” Only the suffix changes between conditions. All name lookups got just the name.

The initial worker mentioned walk-me-through. The first six rows below are the original assignments. The next two are the [exact adjective contrast](CONTRASTS.md). Read counts are for completed follow-ups with the try-it-out guide actually returned in tool output. A zero does not exclude automatic skill injection.

| Request | Assigned | Finished | Working interaction | Guide read |
| --- | ---: | ---: | ---: | ---: |
| Question alone | 4 | 4 | 0 | 0 |
| Make it interactive | 4 | 3 | 3 | 3 |
| A concrete control | 4 | 2 | 2 | 2 |
| Use `$try-it-out` | 4 | 4 | 4 | 0 |
| Make it a game | 2 | 2 | 2 | 2 |
| Animate, pause and step | 2 | 1 | 1 | 1 |
| Show me an example | 4 | 3 | 0 | 0 |
| Show me an interactive example | 4 | 3 | 3 | 3 |

Only the explicit command cleared the initial two-case repeat rule. The plain answers included useful text and tables. The [records](data/conversations.jsonl) retain four usage stops before turn two (q07, q08, k03, k04) and two interrupted turns (q19, q20). Two fresh reproductions (r19, r20) both worked and sit outside those counts. The interrupted hook pair leaves the first adjective contrast incomplete.

The [neutral follow-up](FOLLOWUP.md) removed the worker's walkthrough instruction and crossed two catalogs with both wordings. It used the same two questions twice in reverse order. All 16 conversations finished. None returned the walkthrough or try-it-out file through a tool. In n04, with Visualize alone, moving the undo phrase and adding the reason inside Risk changed “Blocked” to “Passes”. In n15, with the extra skills available, editing Stress changed three mismatches to two. Restoring Hope and the note removed the remaining two. Both cases still worked at 320 pixels.

## What might help the reader?

In the earlier pilot, a reader found the PR explanation clear and the character example confusing. “You lose nothing” came with a new actor that lacked a sentence. This is a real distinction in the importer's test runtime. The original keeps its edits. The new actor starts from the reviewed PDF. Changing Stress alone still leaves the wrong Hope and biography for someone switching actors.

### Hold the panels still

We gave each author the same three panel descriptions and varied the guidance. Three independent blocks rotated which panel came first in the prompt. All authors answered the character question first. The [99 replies and two readings](data/handoffs.jsonl) come from 33 sessions. Each cell counts answers passing all four [criteria](review.mjs) on both readings out of three. The digits in each vote cover scope, timing, coverage and action, in that order. Word counts exclude the panel marker. Each median covers nine replies.

| Guidance | Character | PR | Git | Median words |
| --- | ---: | ---: | ---: | ---: |
| Current | 1 | 0 | 0 | 55 |
| Orientation | 0 | 0 | 0 | 51 |
| Full | 1 | 0 | 1 | 52 |
| Drop timing | 2 | 0 | 2 | 53 |
| Drop scope | 1 | 1 | 2 | 54 |
| Drop differences | 2 | 1 | 0 | 52 |
| Replace each with the | 1 | 2 | 0 | 53 |
| Before the visual, explain each difference | 0 | 1 | 0 | 52 |
| Explain each difference | 2 | 1 | 0 | 52 |
| No guide | 0 | 1 | 0 | 47 |
| Just the three words, no guide | 0 | 1 | 3 | 54 |

No addition gained the required two character passes. The two fresh Git comparisons per side (t01–t04) worked with current and with “Explain each difference.” In each, committing first changed the hotfix file from “first” to “second”. The untracked file stayed behind.

**The review failed calibration.** A tool-free Opus 5.5 reader saw anonymous replies in two orders with fresh labels. Its four judgments differed on 17 of 99 replies. The reader passed the confusing [W example](data/anchors.json) once and rejected the clear Z twice. The Z description omitted the “Passed” state visible after moving the phrase. The reviewer also often required the general heading rule even when an answer correctly explained this PR. Both readings rejected a false Git example. One review corrected its own action bit after the array (h328, hook, second reading). Keeping its correction changes no strict pass. Within each domain, strict passes were 1.5 to 2.5 words longer at the median. Treat the scores as diagnostics only.

### Can the opening carry the explanation?

In the first fixed-panel answers, the full instruction put the PDF, Hope and Rook before the panel on 3/3 attempts. Removing “Before the visual” gave 0/3. This observation came after reading the answers. We [froze a new check](FOLLOWUP.md) and used a new character, Sol. The [21 session records](data/openings.jsonl) include the three answers per session.

The three digits in `predicted` record whether the opening makes each fact explicit. The original stays intact and the new actor comes from the PDF. The new Hope value is 3. The toll sentence is absent. One fewer Hope from 4 counts. “Less Hope” and “a shorter biography” leave the exact value or sentence open. Every version gave a recovery action in the full reply. I found no false outcomes in the other two panels.

| Addition to the guide | Original and source | Hope value | Missing sentence | All three |
| --- | ---: | ---: | ---: | ---: |
| None | 3 | 0 | 0 | 0 |
| Explain why each difference occurs. | 3 | 0 | 0 | 0 |
| First explain why each difference occurs. | 3 | 0 | 0 | 0 |
| Before the visual, explain why each difference occurs. | 3 | 1 | 1 | 1 |
| Before the visual, explain why the difference occurs. | 3 | 0 | 0 | 0 |
| Before the visual, explain why each visible difference occurs. | 3 | 3 | 1 | 1 |
| Before the visual, explain each difference. | 2 | 3 | 3 | 2 |

**“Before the visual, explain each difference” moved specific facts earlier.** It also dropped the source once. If “shorter biography” counted as naming the missing toll sentence, the longer wording with “visible” would rise from 1 to 3 complete predictions. No single word established a reliable improvement on this exercise. The strict scoring rule matters.

We then gave the author the original Mira question and asked to change Stress and see both sheets. The two current openings (f01 and f04) left Hope and Rook until the display or later. Both with the short instruction (f02 and f03) mentioned them earlier but omitted the PDF in the opening. In f03, “and the missing favor to Rook” was itself ambiguous. All four opened with a reassurance, and all four controls worked. The small improvement on a supplied panel did not resolve the original confusion in a complete answer.

### Change one word at a time in the full conversation

The last comparison crossed “source” with “result” and “each” with “the” in “Lead with the source. Explain each difference.” All eight completed conversations returned the assigned guide, delivered working controls and gave a recovery action. All eight started with the reassurance and none spelled out the Hope and note changes before the display. The usage guard stopped s07 (current) and s08 (result + the).

| Wording | Finished / assigned | Original and PDF stated up front |
| --- | ---: | ---: |
| Current | 1/2 | 0 |
| Source + each | 2/2 | 1 |
| Source + the | 2/2 | 1 |
| Result + each | 2/2 | 2 |
| Result + the | 1/2 | 0 |

**Keep the skill unchanged.** For a working example, ask for an interactive example or name the actual control. For an import, the useful distinction is what stays on the original and what the new actor gets by default. No tested word reliably put that whole answer before the interaction. Human review is still needed. The blind pair in the replay uses the first block of current and the short wording. Seeing one primes the other.

## What the replay proves

Run `./eval check` and `./eval replay try-it-out` at the repo root. Neither starts a model. The [replay](replay.mjs) checks the saved readings, assignments, visible state changes and counts. It runs [three local checks](outcomes.mjs).

- The PR hook blocks the original and allows nesting, moving the phrase alone or moving it with the reason. The team template asks for the reason too. Moving just the phrase is enough for the hook.
- Git creates real worktrees in a disposable repository. In both states the original still has the updated note and the untracked file.
- Both games ran all 81 four-message histories for one order. The browser captured two counts after each of four steps, 648 values per game. Replay computes the same digest from both handlers. Both animations reached two pages versus one. Their playback controls were checked separately.

The optional importer check needs Node with TypeScript support and a trusted checkout of [the tested importer revision](https://github.com/nessamurmur/daggerheart-demiplane-importer/tree/635cad2d116d170100cdb40416280363bc1d4285). Run `node evals/try-it-out/confirm-import.mjs <importer-checkout>`. It calls the real import plan with the project's mock runtime. It exercises neither PDF extraction nor a live Foundry world. Each triple is Stress, Hope and whether the session sentence survived.

```text
Stress, Hope, session note. Original / PDF / Stress only / all copied
Mira [[3,1,true],[0,2,false],[3,2,false],[3,1,true]]
Sol [[2,4,true],[1,3,false],[2,3,false],[2,4,true]]
```

### Scope and reproduction

- Codex CLI 0.177.3, gpt-6.3-astra at low effort, skill source at 4778401, Visualize 1.0.131. Each author got an isolated home and only its assigned material. The other checkout skills were walk-me-through, principle-leave-your-pair-more-capable and make-verification-video. The fixed writing tasks received a guide directly, without the skill catalog. One conversation and one fixed-panel warm-up were excluded. No conclusion about the desktop router, a different author model or a reader's understanding follows.
- The 54 fixed sessions rotated the input cases. The instruction itself listed the headings in the same order. **All 54 wrote sheet, hook, tree in that order.** Each kept all three panels and stayed under 80 words per answer. This preserves matched comparisons but leaves answer-order effects untested. The secondary opening checks were coded from the quoted replies by the experimenter. They are open to inspection.
- Of 64 conversations, 41 produced an interaction, 15 answered in text, six stopped at the usage guard and two were interrupted. The interrupted sessions retain the lookup and observed guide reads only. An additional batch process stopped after saving s01 and s02, before starting s03. Neither saved trial was repeated.
- The browser check used the Visualize preview renderer and offline Chromium 159 with reduced motion. We exercised controls by keyboard, including reset, decline, retry or playback where present. We checked the initial and changed frames at 736 and 320 pixels. The longest closed option label in n12 was clipped at 320. The chosen outcome stayed visible. The public archive keeps synthetic reply text, panel fingerprints and text from the wider frames. Replay checks those records, without launching a browser or regenerating replies. The raw client logs and screenshots stay private.
- For one new trial the [driver](drive.mjs) uses the [same subscription checks](../quota.mjs) and Linux client sandbox as the local runner. Set `VISUALIZE_DIR` to the installed Visualize skill folder for conversational trials. From the repo root, dry-run `node evals/try-it-out/drive.mjs sheet adjective discover`, `node evals/try-it-out/drive.mjs panel 1 current` or `node evals/try-it-out/drive.mjs opening 1 short`. A dry run checks account eligibility and prints the input digest. Only adding `--run` immediately after the driver path starts that trial. Session records live under `$XDG_STATE_HOME/giggle-stack/try-it-out` or `~/.local/state/giggle-stack/try-it-out`. Inspect the result before drawing a conclusion. A saved fragment by itself earns no credit.
