# Recognition repair: measured changes and remaining failures

The revised Quality pipeline improves the selected interaction and temporal-search checks. The reported private hand-to-face moment now appears as **Related, 41–44 seconds** in a real browser search for `slaps`. It is not labeled as a confirmed slap. There are still misses and false matches.

## Implemented changes

- **General Quality checker:** pinned SmolVLM2-2.2B at `be92141c8d0ceb98596a923c308ac2bbb4a7c466`, with all eight sampled frames together. Fast retains the original pinned 500M checker. Model and revision identities are recorded in result exports. [Publisher model card](https://huggingface.co/HuggingFaceTB/SmolVLM2-2.2B-Instruct).
- **Finer source sampling:** Quality searches automatically upgrade selected coarse samples to overlapping two-second sections, preserving source identities and source time. New preparation defaults to two seconds. Existing uploaded sources do not need to be reimported during the same session.
- **Temporal evidence:** the checker measures its Yes/No token preference. A .7 seed can use an overlapping .6 context response; an isolated response needs .9. Context extends one seed and cannot propagate through an indefinite weak chain. Single-section sources require a .7 seed. Strict affirmative parsing still applies. These scores are internal model preferences, **not calibrated probabilities of correctness**.
- **Scoped waving expert:** development checks showed that the smaller model retained some unqualified waving motions missed by the larger model. Quality routes only simple waving descriptions to its original three-frame expert, with a frozen .55 preference threshold. Negation, side/count/object qualifiers, complex descriptions and mixed equivalent descriptions retain the general checker. This does not equate raising arms with waving. A proposed clapping route was rejected after adding false matches on validation people.
- **Honest related results:** bare `slaps` and `slaps someone` receive grammatical action descriptions. Hand-to-face contact is a related description, never an equivalent or forced slap label. Empty exact searches can produce a separate Related result with a clear explanation and button. The automatic result view still starts with the exact-action group.
- **Traceable decisions:** exports retain raw window acceptance, model support, checker identity and whether temporal filtering retained each window. Grouped matches now retain the strongest section's representative identity rather than the first section's identity.

## Paired excerpt regression

The final comparison reran the old Fast checker and new component checks on the same timestamp-decoded original intervals. There are 768 source/query cases over **192 labeled intervals from 92 recordings**: 120 UT excerpts derived from 20 continuous recordings, plus 72 KTH source recordings. This is not 192 independent new recordings. Each interval has one present-action query and three negative queries.

| Collection | Policy | Present action found | Absent query accepted |
|---|---|---:|---:|
| UT | before | 74/120 | 16/360 |
| UT | after | 94/120 | 0/360 |
| KTH | before | 50/72 | 30/216 |
| KTH | after | 41/72 | 1/216 |


Across these selected interval checks, present-action detections changed from **124/192 to 135/192**, and false acceptances from **46/576 to 1/576**. The family rows matter: the new policy can trade recall for precision on KTH body motions. It should not be described as universally better. Whole-interval presence does not establish correct full-video timestamps.

All new general-checker rows came from real, unmocked production inference. The waving rows are replaced by 24 independently executed production-expert checks, which matched the frozen expert experiment. The aggregate combines those measured components according to the exact routing rule; it is not a third independent dataset. The clapping variant, globally applied background gate, and earlier isolated-only rule remain in [the policy record](recognition-repair-policy.json), including why they were rejected or superseded.

## Continuous recordings and timing

The four UT recordings used previously received the same eight exact descriptions. Real model responses were collected for all 1,752 two-second-window/query cases. A further 228 accepted responses were scored for answer preference. The implementation then replayed those recorded model decisions through production grouping and JSON export for 32 full-source query runs. **Replay does not constitute another round of fresh inference.**

| Policy | Temporal IoU ≥ .30: TP / FP / FN | Temporal IoU ≥ .50: TP / FP / FN |
|---|---|---|
| Earlier six-second default | 2 / 29 / 22 | 1 / 30 / 23 |
| Earlier checker, two-second sections | 16 / 51 / 8 | 12 / 56 / 12 |
| Revised recorded-response replay | 19 / 23 / 5 | 15 / 27 / 9 |

TP is a matched labeled event, FP an unmatched predicted range, and FN a missed event. Matching is one to one. Other published annotations remain ignored where appropriate. The labels and scoring convention are the same as [the prior continuous evaluation](video-expansion.md). At .30 overlap, false ranges fall by about 55% against the same-resolution earlier checker, while three additional events match. This is a project temporal metric, not the dataset's official spatiotemporal score.

Four additional **fresh full-source searches** exercised X-CLIP ranking, the production checker, temporal filtering and source ranges without inference mocks. Those cases include one unresolved punch miss and false ranges; they are retained in the [fresh execution record](recognition-repair-gold.json). They establish that the real path runs, not that every returned event is correct.

## The reported brief action and browser verification

The live test initially caught a real regression: an .88 hand-to-face response was suppressed because its overlapping response was .679. The retained seed/context rule preserves that evidence without a keyword or known-timestamp exception. A new full browser run uploaded and prepared the original recording, searched `slaps`, found the 41–44 second related interval, opened Related through the visible control and played the original source without rendering errors. Source bytes remained unchanged.

The exact slap description was still rejected. The interface therefore says **related hand-to-face contact**, rather than claiming confirmed slapping. Private frames, media identities, filenames and source footage are excluded from this package. [Sanitized browser result](recognition-repair-browser.json).

## Validation, installation and limits

All **84 automated tests** and Ruff checks passed locally. New tests cover integer token preservation with BF16 pixels, weak/qualified affirmative rejection, all-frame Quality checks, bounded temporal context, selected-source upgrades, negation/qualifier-safe routing, related-view clicking, representative evidence and exported checker identities. Automated interface tests use mocked inference; real model and browser executions above are separate.

The local Quality checkpoint was converted from publisher-verified FP32 shards to BF16 while streaming, retaining about 4.5 GB instead of a second 9 GB FP32 copy. [Source and converted checksums](recognition-repair-model-provenance.json). No training occurred. A local-only registry under `data/visual-models/` points to that checkpoint. On a new installation, the pinned upstream Quality checkpoint downloads about 9 GB; allow additional space for other models and caches. Weights and local paths are excluded from the source bundle. GPU inference was evaluated on the existing CUDA laptop environment; a fresh main installation and broad CPU Quality performance remain separate checks.

These datasets, labels and splits have been inspected and reused across investigations. They are regression evidence, not a pristine newly unseen test set. Pretraining overlap is unknown. Center crops, sparse samples, similar poses, object specificity and events shorter than a sampling gap remain limitations. Some clapping, boxing and other actions are missed; some unrelated ranges still pass. Quality and Fast expose different tradeoffs, and every result still requires review.

## Evidence

- [Summary](recognition-repair-summary.json) and [paired source/query outcomes](recognition-repair-cases.json).
- [Recorded-response production replay](recognition-repair-continuous.json), [fresh full-source execution](recognition-repair-gold.json).
- [Policy experiments and rejected alternatives](recognition-repair-policy.json), [browser verification](recognition-repair-browser.json).
- Local scripts, full model responses and rejected experiments remain under `work/recognition-repair/`. Downloaded research media remains in its existing local folders. No GitHub operation was performed.
