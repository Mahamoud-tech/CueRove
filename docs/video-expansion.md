# Additional real-video testing and fixes

Historical checkpoint: the model policy and test counts below describe that evaluation round. See [current recognition repair](recognition-repair.md) for the retained Quality pipeline and latest checks.

This round improves AVI preparation, browser playback and export timing. It does **not** solve general action recognition. The brief slap reported earlier remains unresolved. All 71 automated tests and Ruff undefined/unused-name checks passed locally after these changes.

## Collection and inspection

Downloaded the official [UT-Interaction dataset](https://cvrc.ece.utexas.edu/SDHA2010/Human_Interaction.html): **20 continuous recordings and 120 official action excerpts from those recordings**, not 140 independent recordings. The six categories are handshakes, hugs, kicks, pointing, punches and pushes. Cite M. S. Ryoo and J. K. Aggarwal, UT-Interaction Dataset, SDHA/ICPR 2010. Research footage stays outside the source bundle; this document does not grant redistribution rights.

All 140 files were probed and have no audio streams. All 120 excerpts were inspected through eight-frame contact sheets, and one full-scene midpoint per selected event was inspected in the continuous recordings. This sampled inspection is not exhaustive frame-by-frame annotation. Original published frame intervals are retained. Times use frame index divided by 30 fps; the authors’ indexing convention is not stated explicitly, so allow a one-frame uncertainty.

Set 1 was fixed as development and Set 2 as held-out before inference. The continuous annotations contain 162 events: 120 selected events with numeric main-actor fields and 42 other annotations. Other annotations remain available and can be ignored by the temporal scorer when a same-class prediction overlaps them. Some events overlap; counts per sequence vary. This is a local temporal evaluation, **not the official spatiotemporal benchmark**.

## Retained fixes

1. **Valid AVI files failed preparation.** The previous frame-number sampling path prepared only 1/120 excerpts. The corrected sampler prepared 120/120. Packed B-frames and delayed source timestamps made frame-number seeking unreliable. AVI now uses decoded timestamp selection consistently for every window; other containers retry the complete sample set on timestamp decoding after a failed frame read. Missing frames raise an error rather than padding an arbitrary previous image. Sampler caches are version 3.
2. **Prepared AVI files would not play in Chromium.** A real Edge check reproduced media error 4. Non-MP4 uploads now receive a cached H.264 browser copy, while existing MP4 playback remains direct. The actual CueRove browser workflow passed upload, preparation, Open video, playback and seeking without rendering exceptions. No model inference was mocked or invoked in that compatibility check. All 20 continuous review copies also played and sought in Edge.
3. **Transcoding could move source time.** The problematic excerpt began with a timestamp gap; plain conversion shortened 6.1667 seconds to 6.0667. Constant-frame-rate output preserves the source clock and original duration. AVI cuts use output seeking after input decoding. Generated delayed-frame colour tests check playback and cut starts against known source colours. Three real-source frame comparisons at 1, 3 and 5.8 seconds had mean pixel errors of approximately 1.23, 1.58 and 1.20 after compression. Four further one-second exports from continuous recordings retained their duration, with first-frame mean pixel errors of 0.99–1.56 against the requested source frame. Original source bytes remain unchanged. Export cache renderer is `h264-cfr-v3`.

`video_decode.py` bounds requests and output frames, uses a temporary numeric filter script to avoid Windows command-length limits, parses exact integer PTS/time-base values, checks malformed or missing outputs, and imposes a subprocess timeout. The new tests exercise actual FFmpeg decoding, simulated frame-seek failure, missing timestamps, decoder timeout, preview cache reuse and source mismatch. These are application engineering changes; no model was trained.

## Whole-frame experiment: rejected

The same pinned SmolVLM2 checker and strict answer parser evaluated 480 excerpt/query cases, each in center-crop and whole-frame padded views: one present action, one lookalike negative, bottle drinking and bicycle riding per excerpt. “Dual” means accept either view, a trial only.

| Split | View | Present action accepted | Absent query accepted |
|---|---|---:|---:|
| development | crop | 35/60 | 8/180 |
| development | fit | 21/60 | 2/180 |
| development | dual | 38/60 | 9/180 |
| held-out | crop | 38/60 | 8/180 |
| held-out | fit | 28/60 | 1/180 |
| held-out | dual | 40/60 | 8/180 |


Whole-frame retry recovered some positives but added a false handshake on a development pushing clip. **It remains disabled.** No permissive answer parsing, threshold relaxation or new model was enabled. Earlier files named `ut-development-views.json`, `ut-held-out-views.json` and `frozen-view-choice.json` in the local work directory used a superseded mixed frame/seek clock; they are historical investigation records, not the final comparison. The published results above use the corrected consistent source clock. Set 2 was already evaluated during the superseded trial; the corrected run reuses that frozen split, rather than introducing a newly untouched test set. These results describe this fixed comparison and do not establish generalization to arbitrary uploads.

## Continuous recordings and temporal accuracy

Four natural recordings were tested end to end: sequences 1 and 4 from development, 11 and 16 from held-out. Each received six action queries plus two absent-action controls at both six-second and two-second section settings: **64 full-source searches and 2320 visual interval checks**. No constructed concatenations were used here. Equivalent-description expansion and fallback results were disabled to isolate the exact query; normal application expansion may behave differently.

Predictions and selected ground-truth events are matched one to one by temporal intersection-over-union (IoU), at .30 and .50 separately. TP means a matched event, FP an unmatched predicted range, FN an unmatched expected event. A merely overlapping but much too broad result can count as both FP and FN. The final column reports partial overlap separately to expose that distinction.

| Split | Section seconds | Runs | IoU ≥ .30 TP / FP / FN | IoU ≥ .50 TP / FP / FN | Expected events with >.2s overlap |
|---|---:|---:|---|---|---:|
| development | 6 | 16 | 1 / 14 / 11 | 1 / 14 / 11 | 7/12 |
| development | 2 | 16 | 8 / 23 / 4 | 6 / 26 / 6 | 9/12 |
| held-out | 6 | 16 | 1 / 15 / 11 | 0 / 16 / 12 | 7/12 |
| held-out | 2 | 16 | 8 / 28 / 4 | 6 / 30 / 6 | 9/12 |


Shorter sections can help localize some actions but still produce false matches. The six-second default remains unchanged; the existing preparation setting and refinement remain available. Sparse action evidence, off-center people, lookalike poses and merging adjacent accepted windows remain weaknesses. Passing compatibility tests must not be presented as recognition accuracy. No reliability claim is made for crying, slapping, object handling or unrelated video domains.

## Evidence and reproduction

- [Summary](video-expansion-summary.json), [all continuous predictions](video-expansion-continuous.json).
- [Source integrity, preparation, browser and clip-export checks](video-expansion-compatibility.json).
- [Development excerpt checks](video-expansion-development.json), [held-out excerpt checks](video-expansion-held-out.json).
- [Continuous source hashes and event labels](video-expansion-sources.json), [excerpt hashes](video-expansion-segments.json), [event timings](video-expansion-timings.csv).
- Locally, `work/video-expansion/REVIEW.html` plays all 20 recordings with author-label seek buttons. `test_continuous.py`, `evaluate_views.py`, `test_decoding.py`, `test_browser_app.py`, `check_reference.py` and their raw results remain beside the downloaded sources. These scripts are workspace evaluation tools, not application dependencies.
- Run the documented `unittest` and Ruff commands for the 71-test application suite. Real-model checks require the cached pinned weights or authorized weight downloads. Evaluation used the existing CUDA-capable laptop environment; a fresh installation on another machine is still separate work.

For existing uploaded AVI videos, click **Prepare videos** again to build version-3 samples. Already stored version-2 results are not rewritten automatically. Playback copies and exported clips persist locally under `data/`; Remove from library does not erase those files. The source bundle excludes research footage, private uploads, model weights and caches. No remote GitHub operation was performed.
