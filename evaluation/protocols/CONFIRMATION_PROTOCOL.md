# Confirmation sample: protocol

Written before the model runs on the confirmation sentences. The file carries no independent timestamp; the UTC timestamps of the first requests (23:58 on 30 November 2026) are stored with the outputs. The three annotation files were returned on 1 December 2026; the analysis does not depend on the labels beyond the stated gold rule.

## Purpose
The extension set (85 sentences) was one random audit of 150 sentences. This confirmation sample is a second, disjoint random draw from the same frame, to check
that the main findings do not depend on one particular sample. Nothing in the analysis is changed after seeing the data.

## Frame and sample
- Frame: sentences of the public 1,000-segment subset that are in NEITHER the 234 lexicon-flagged sentences NOR the 150-sentence audit: 616 sentences.
- Sample: 180 sentences, `random.Random(20261201).sample(sorted(frame), 180)`.
- SHA-256 of the comma-joined sorted ID list: `4cff1e7d5cceecc4ed721cd2d35545688650d5b24fc07a712cda83dd16bdda15`
- Expected yield, from the audit (57-59% marker-bearing): about 100 marker-bearing sentences, of which about 40-50% hard. A different yield is reported, not corrected.

## Annotation
- Three independent annotators, same instructions and same four labels as the audit (female addressee / male addressee / no marker / unclear); each sees Turkish + Syrian reference only
  (no speaker gender, no model output, no context), in a different random order.
- Gold rule (identical to the extension set): a sentence enters the gold iff ALL THREE annotators label it as containing an addressee marker with the SAME gender.
  Reported: Fleiss' kappa over the four labels, marker-bearing share per annotator, sentences labelled by some but not all annotators, opposite-gender conflicts.
- hard = addressee gender differs from the speaker's gender (corpus column Gender); easy = same.

## Models and conditions
GPT-4o, Kimi K2, DeepSeek (Flash alias), Gemini 2.5 Flash; ALLaM is not run. Conditions S, SM, SMN, SMC, SMCN, SMI, SMA with the released prompts (prompts.py), temperature 0.3, no seeds.
Only the public 1,000-segment subset is sent to the APIs. Run date is reported: the confirmation outputs were generated on 30 November and 1 December, the earlier outputs on 26 and 27 November, so provider-side model changes
cannot be separated from sample differences; the repeat runs on the 267 sentences made in the same period quantify that drift and are reported next to it.

## Analysis (frozen specification, unchanged; `analyze_confirm.py`)
- Scorer: whitespace tokens, punctuation stripped, exact match against the released Syrian lexicon (44 forms), first match wins.
- Contrasts (7): S->SM, SM->SMN, SM->SMCN, SMN->SMCN, SMCN->SMI, SMN->SMI, SMI->SMA. Outcomes (4): copy on hard, right on hard, right on easy, right on all.
- 7 x 4 x 4 = 112 exact two-sided paired McNemar tests, Holm over all 112. Secondary: four-model mean difference, sign-flip test, 20,000 draws, seed 20261201.
- What counts as replication: (1) the sign of each four-model mean difference of the hard-sentence copy rate agrees with the 267-sentence result (SMN->SMCN is excluded from this check because its earlier difference is under 1 point); (2) which of the 112 tests are significant is REPORTED, not required.
  With about 45 hard sentences the test has little power, so a missing significance is not read as failure to replicate; a reversed sign is.
- The confirmation is reported in its own subsection and does not replace or re-weight any earlier number.
