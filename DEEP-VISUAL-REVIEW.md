# Deeper visual-app review

24 December 2026. Scope: visual search and supporting application behavior. Audio search was not implemented.

## Research applied

The practical standard is deliberate design, understandable implementation and task-based validation. [Implementation quality review](docs/code-review.md) records the verification approach. `DESIGN.md` records the intended workflow and visual constraints so later changes remain coherent.

## Reproduced defects and fixes

| Defect | Evidence | Fix |
|---|---|---|
| Equivalent-query fusion could tie sources regardless of their relevance | Regression initially returned the lower-scoring source first | Rank each description over the entire library before reciprocal-rank fusion; keep source-local indices only for frame lookup |
| Invalid time ranges or an empty sample array were accepted from cache | New invalid-cache cases initially failed | Validate finite nonnegative, ordered, positive intervals, duration limits, coverage and nonempty samples |
| Labels could display `00:60.0` | Minute-boundary regression initially failed | Round before splitting minutes and seconds |
| A one-frame AVI failed preparation | Generated one-frame fixture initially failed | Avoid unnecessary seeking at the current frame and reuse repeated samples |

Additional hardening: rebuild empty/corrupt sample files; reject or rebuild invalid visual vectors; validate cached MP4 output before reuse; tolerate broken thumbnail metadata; preserve the explicit “both” constraint in arm-raising paraphrases; require an unqualified Yes rather than a string beginning with “yes”; and expose result pages beyond the first twenty.

## Automated validation

31 tests pass. Coverage includes:

- Invalid video input, short videos, sample coverage and source-relative refinement offsets.
- Cache round trips, empty/corrupt files, invalid intervals and invalid vector normalization.
- Global cross-video fusion, equivalent-description constraints, direct/related separation and reference overlap exclusion.
- Same-named but distinct videos, source identity checks and JSON exports.
- Feedback persistence, updates, deletion, invalid corrections and concurrent independent writes.
- Actual MP4 encoding, decoded output duration/start content and recovery of damaged cached exports.
- Streamlit preparation/search flow and saving/removing feedback through rendered widgets.

These tests mix real generated-video decoding/encoding with controlled fake model outputs where the purpose is to test application logic. They do not demonstrate broad model accuracy.

## Real-model and browser checks

The real-model smoke workflow passed after the fixes: equivalent-query retrieval across two original silent synthetic videos, visual vectors, MP4 export, timestamp refinement and feedback. Both pretrained models executed on CPU. About 35.9 seconds for that small workflow including model loading; concurrent machine activity affects timing and it is not a footage-throughput benchmark.

Headless Microsoft Edge passed upload, preparation, real-model search, playback advancing, one-player behavior, a downloaded MP4, explicit broadening, moment similarity and reference-image search. Desktop and narrow-screen screenshots were inspected in this session. This is not cross-browser certification or a substitute for a person's usability test.

## Small semantic check using available user footage

Fifteen presence checks were run on three visually inspected cached intervals from the existing recording: standing with arms down, arms held overhead, and bending forward. Five descriptions included two absent object actions. Results:

- 2 of 3 annotated positive cases detected.
- 1 positive case missed: standing upright with both arms down at 24–30 seconds.
- All 12 annotated absent cases rejected in this small set.

Do not present this as a general accuracy percentage. It is one previously used development recording, a small imbalanced set, and cropped sampled frames rather than original-resolution source playback. Raw cases are in `VISUAL-STATE-CHECK.json`. No medical conclusions were drawn.

The failure is retained rather than removing constraints or tuning the expected label to make the test pass. Earlier investigation also found overextended bending ranges and wording sensitivity; these remain important model limitations.

## Remaining limits before claiming reliability

- Original source footage is needed for finer human-labelled boundary evaluation; cached samples cannot recover unseen frames.
- Need a broader held-out set containing opposite actions, different objects, people, settings, occlusion and absent events.
- Eight-frame sampling and center cropping can miss brief or peripheral events; the checker itself makes mistakes.
- Precise timing on variable-frame-rate media, CUDA execution, a clean-environment installation, and other browsers were not certified here.
- Keyboard and narrow-screen automated interactions do not prove full accessibility or usability compliance.
- There is no custom model training or automatic learning from feedback.

The application is better tested and more robust. The visual recognizer remains experimental; adding audio later should not erase or obscure these limitations.
