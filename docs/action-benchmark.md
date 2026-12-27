# CueRove real-video action evaluation

Historical checkpoint: the model policy and test counts below describe that evaluation round. See [current recognition repair](recognition-repair.md) for the retained Quality pipeline and latest checks.

## Collection and independent reference labels

**72 silent source videos** were downloaded from the official [KTH action dataset](https://www.csc.kth.se/cvap/actions/), using selected members of its six action archives. The selected actions are boxing, hand clapping, hand waving, walking, jogging and running, across six people and two scenarios. Source checksums and the published one-based frame intervals are retained in [the source/query manifest](action-benchmark-cases.json). All 72 files were checked for video and absence of audio tracks. The source media is retained locally and excluded from the prepared project bundle. KTH makes the dataset available for non-commercial use; cite Schuldt, Laptev and Caputo, ICPR 2004 when publishing research based on it.

Eight full-frame samples across the first published action interval of every source were visually reviewed before inference labels were scored. This was a sampled inspection, not a frame-by-frame review of the full recordings. Published inclusive frames a–b become source seconds (a−1)/fps through b/fps. Twelve edited review reels combine six such intervals each, with two-second black gaps; their 72 inserted-event ranges are recorded in [the timeline CSV](action-benchmark-timings.csv). These are constructed stress tests, not newly downloaded continuous multi-action scenes.

## Experimental controls

People 11/12 supplied 24 development videos. People 02/03 supplied the first 24 held-out videos for the initial prompt trial. After that trial failed multi-action testing, people 05/06 supplied a further 24 untouched-by-that-trial sources for the retained implementation. Every source has a present query and three negative queries: a different action, dropping plates, and slapping another person. The KTH corpus contains no positive plate-dropping or interpersonal slapping examples. Its class-based waving/clapping negatives can be semantically ambiguous. These are project-level splits; pretrained-model exposure to KTH is unknown.

## Recognition trials: rejected changes remain visible

Each development row below represents 24 positive and 72 negative presence checks, not 96 independent source videos. Results were recorded before choosing further evaluations.

| Development strategy | Found actions / 24 | Missed actions | False matches / 72 negatives |
|---|---:|---:|---:|
| baseline | 15 | 9 | 9 |
| fit | 14 | 10 | 3 |
| guarded-crop | 8 | 16 | 1 |
| native-fit | 21 | 3 | 10 |
| simple-crop | 20 | 4 | 9 |

`fit` preserves the full frame with padding while retaining the original three-image question. `native-fit` supplies eight padded frames through the documented video processor. `simple-crop` asks a shorter yes/no question with the original center crops. `guarded-crop` adds the absent/unclear rejection instruction to that shorter question. Native video preprocessing emitted a documented bicubic fallback in the installed processor stack. None of these recognition variants was enabled in the application.

The shorter question looked promising in isolated clips, including the first held-out split:

| First held-out strategy | Found / 24 | Missed | False matches / 72 |
|---|---:|---:|---:|
| baseline | 15 | 9 | 9 |
| simple-crop | 17 | 7 | 6 |

However, complete searches of eight constructed reels contradicted that apparent gain. Each reel was searched for four present actions plus three absent descriptions. The real X-CLIP ranker, visual checking and interval grouping ran for **112 query runs and 1218 window decisions** across both strategies. A predicted occurrence counts as located only when its intersection-over-union with the reference range reaches 0.30. This is deliberately more demanding than merely overlapping a frame somewhere in a long result. Each query has zero or one reference event, so at most one returned occurrence can match it; other returned occurrences count as false matches.

| Multi-action strategy | Located / 32 expected events | Missed events | False returned occurrences | Absent queries returning any hit / 24 |
|---|---:|---:|---:|---:|
| baseline | 8 | 24 | 30 | 0 |
| simple-crop | 7 | 25 | 72 | 8 |

**Decision: retain the original recognition question.** The simpler question increased spurious matches around black gaps/cuts and did not improve temporal retrieval. The guarded variant reduced false positives at the cost of many more missed positives. Padding and the native-video trial also require broader evidence before a production change. No action-specific forced acceptance or threshold bypass was added.

## Fixes implemented and validated

1. **Processing-device routing.** Selecting CUDA now sends both visual retrieval and the action checker to the selected GPU; earlier only retrieval followed that setting. Search, related checks and timestamp refinement use the selected device. CPU remains supported. Unsupported/unavailable devices fail before loading weights.

2. **Shot-specific evidence ranges.** A successful within-shot retry now retains its sampled first/last frame indices. Search, related results and refinement translate that span into source time before grouping. One adjacent sampled position of context is retained at each side, clamped to the source interval, because a cut lies between samples. An initial full-window positive retains its full range. Rejected intervals do not acquire a positive range. This does not establish an exact cut, exact onset or new recognition capability. Exported checks retain both the original interval and the bounded evidence range.

On two development reels, before/after localization was compared with identical model decisions, rankings and source samples. Four present and three absent queries per reel produced 28 comparative query runs. Only time bounds were changed:

| Localization | Located / 8 reference events | Missed | False returned occurrences | Mean best temporal IoU for present queries |
|---|---:|---:|---:|---:|
| before | 3 | 5 | 7 | 0.243 |
| shot-bounds | 4 | 4 | 8 | 0.332 |

The earlier cached crying example still produces a range covering source time 124 seconds after localization. The reported face-slap example remains missed. Neither example is part of the shareable media collection.

## Retained implementation and device verification

Current public-runner results for all 72 videos: **49/72 present actions found**, **23 missed**, and **30/216 negative queries accepted**. These are isolated action-interval results, not the multi-action temporal score above.

The CPU/GPU parity check used the same 24 queries across six selected source intervals: **24/24 decisions agreed**. With four CPU threads, median checker time was 3.516s on CPU and 0.292s on the laptop GPU, excluding model loading and source sampling. These local measurements are not a general speed guarantee. Model weights and answer parsing were unchanged.

**63 automated tests passed locally.** New regressions cover device validation, batch placement, UI device routing, retained shot evidence, source-time bracketing and benchmark integrity/counting. The local review page separately loaded all 12 H.264 videos and exercised one action-seek button per video. No model outcome is substituted by these mocked/UI tests.

## Reproduce locally

The benchmark requires the labeled source files under a local media root; it does not download or redistribute them. Matching checksums are verified before inference. On this workspace the media root is the local action-benchmark folder. After setup:

```powershell
./.venv/Scripts/python.exe benchmark_visual.py --media-root PATH_TO_LOCAL_BENCHMARK --split all --device cuda --output evaluation.json
```

Use `--device cpu` when CUDA is unavailable. The source manifest specifies archive URLs, member filenames, checksums, first action spans, split assignments and query labels. [Structured summary](action-benchmark-results.json) accompanies this report. Full raw experimental results and the playable reference page remain in the local work folder; the source bundle excludes source videos, sampled frame sheets and private recordings. GitHub remains untouched.

## Remaining limitations

The controlled, low-resolution KTH collection is useful for exposing basic failures but does not validate everyday object interactions, interpersonal contact, crowded/color video or arbitrary language descriptions. The model confuses some motions and misses many short events, especially in multi-action footage. Broader held-out natural video and stronger temporal-model comparisons remain necessary. No claim of production readiness, perfect action recognition or a resolved slap detector is made.

## Additional local model and sampling experiment

The original source for the reported slap was located by matching the upload content identity. Denser source frames show the brief hand-to-face movement around 43.0–43.1 seconds, between the old cached sample times. Resampling makes that movement visible but did not make either tested model accept the slapping description. Thus the failure involves both sparse coverage and recognition; it is not presented as a solved detector.

The official [Qwen3-VL-2B-Instruct checkpoint](https://huggingface.co/Qwen/Qwen3-VL-2B-Instruct) was evaluated locally at pinned revision `89644892e4d85e24eaac8bacfd4f463576704203`, using its native video input, explicit pixel budgeting, CUDA/bfloat16 and the same strict Yes/No parser. The 4,255,140,312-byte weight file matched the publisher's SHA256. The roughly 9GB official SmolVLM2-2.2B files were ruled out on available storage before downloading weights.

These are additional **development-only** evaluations on 24 source videos, with 24 positive and 72 negative queries per row:

| Qwen trial | Found / 24 | Missed | False matches / 72 |
|---|---:|---:|---:|
| 8 frames, 224px | 15 | 9 | 0 |
| 32 frames, 224px | 17 | 7 | 0 |
| 32 frames, higher-detail source views | 18 | 6 | 0 |

The larger model reduced false positives on these development clips, but it still missed the required example and was not taken through an independent acceptance benchmark for deployment. Native eight-frame, denser 32-frame and higher-detail source crops/padded views of the private example still rejected the slapping query. Focused three/four-frame checks with the original model also failed, including motion-selected views that contained the inspected movement. Controls involving absent plates and non-slapping sections remained negative in this diagnostic.

**Decision: no model replacement and no new dense-source inference path enabled.** These trials do not establish that larger models or denser views cannot help; they establish that the tested configurations did not solve this example. The unused experimental 4.3GB weight file was removed after recording results, rather than becoming an application dependency. Dataset videos, configurations, pinned metadata, download/evaluation scripts and results were retained locally. No pre-existing model was removed. [Structured additional experiment summary](stronger-visual-comparison.json).
