# Isolation experiment: which component of SM produces copying?  (protocol)

Written before the runs. The file carries no independent timestamp; the UTC timestamp of the first request (23:42 on 1 December 2026) is stored with the outputs.

## Design
Four prompts that share the same system prompt (professional dubbing translator, target variety, no-MSA instruction, output-only constraint):
S (nothing added), SO (+ speaker name and gender), LO (+ list of gendered forms), SM (both).
Same 267 gold sentences (132 hard, 135 easy), same three models (GPT-4o, DeepSeek Flash, Gemini 2.5 Flash), temperature 0.3, one run of SO and LO.
S and SM are taken from the repeat runs of 1 December (runs 2 and 3), which are the closest in time.

## Outcome and contrasts
Primary outcome: copy rate on hard sentences (detected marker has the speaker's gender), final unified scorer.
Secondary: coverage, match among detected markers (hard and easy).
Contrasts (copy, hard): SO vs S, LO vs S, SM vs SO, SM vs LO. Exact paired McNemar test per model, Holm correction over the 12 tests (4 contrasts x 3 models), run 2 as the paired baseline and run 3 as a repetition.

## Readings fixed in advance
- LO close to SM and SO close to S: the list of forms drives the copying.
- SO close to SM and LO close to S: the speaker information drives it.
- Both raise copying, SM higher: both contribute (additive or interacting); we do not separate these two further.
- Neither raises copying but SM does: effect of the combination only.
"Close" means the difference is below 5 points in the three-model mean and not significant after Holm; otherwise we report the difference as it is.
The experiment is a single run per model per condition; run-to-run SD is about 2.7 points (Section on repeated runs). It is reported as a diagnostic, not as a confirmatory test.

## Deviation recorded during the run (2 December 2026)
Gemini 2.5 Flash returned HTTP 404 on OpenRouter ("no provider serves this model anymore") when the isolation run reached it; no Gemini 2.5 Flash output was produced.
The third model is therefore Gemini 2.5 Flash-Lite (google/gemini-2.5-flash-lite). It is a different model and is reported under its own name.
It has no earlier repeat runs, so S and SM were run for it in the same batch as SO and LO (1,068 requests). For GPT-4o and DeepSeek Flash, S and SM come from repeat runs 2 and 3 of 1 December.
