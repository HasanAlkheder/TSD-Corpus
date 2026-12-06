# Matching rules (used for ALL reported results, both tracks)

Detected label per output: Female, Male, or None (no marker).

1. Split the output on whitespace.
2. Strip surrounding punctuation from each token (ASCII punctuation plus ؟ ، ؛).
3. Compare each token to the lexicon of the track (44 Syrian forms: 25 F, 19 M; 16 MSA forms: 8 F, 8 M) by exact string match (diacritics retained).
4. The first matching token determines the gender. No match -> None.
No clitic stripping, no morphological normalisation, no substring matching. Outputs with markers of both genders are resolved by the first match
(the paper reports that last-match and "mixed = unresolved" change the results by at most 1.5 points).

## Metrics
- Coverage: share of outputs with a detected marker (always reported next to agreement).
- Match among detected markers = right / (right + wrong); right = detected gender equals the gender of the ADDRESSEE (gold).
- Copy rate (hard sentences, where addressee and speaker differ in gender): share of all outputs whose detected marker equals the speaker's gender.

## Gold standard
Addressee gender, from the annotation of the referent of each gendered marker in the professional Syrian reference (addressee female/male, speaker, third person, unclear).
Only sentences with addressee female/male are scored. Files: `evaluation/gold/` (consensus labels only: `ID,referent`).

The earlier rules (substring matching for MSA and "mixed -> None") were used in a previous version of the paper and are not used any more.
