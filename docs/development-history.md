# CueRove build history and evidence

This is the consolidated application-development record assembled from the available conversation context, current source, saved tests and historical local reports. It is **not a verbatim export of the whole chat**, and it cannot certify coverage of unavailable messages or source-truncated content. It does not reconstruct missing text. Personal CV/education discussions and private media are outside this shareable software record.

Milestones are organized by development phase rather than invented commit timestamps. A request or proposal is not treated as an implemented feature without code or recorded evidence. Historical test counts describe their respective stages; historical test counts are retained below; current validation is in [the release report](release-three.md).

## Product direction and scope

The project began as an internship portfolio application for locating a described moment in video. The chosen direction expanded to speech phrase search inside the same recordings. The working name changed from CueRove to **CueRove**. The project uses pretrained models and adds the application engineering described in [the contribution map](engineering-contributions.md).

It currently runs locally on Windows, with a small session-based video library. Public hosting, a full fresh main-runtime installation on another machine, an independently labeled visual benchmark and broad non-English speech evaluation remain outstanding. The source bundle is prepared locally; GitHub upload is on hold until requested.

## Milestones

| Phase | User need or observed issue | Implemented work and evidence | Limit retained |
|---|---|---|---|
| Visual-search foundation | Describe an action and find where it occurs | Sample video windows, X-CLIP retrieval and SmolVLM2 checks; current code in `search_engine.py`, `verification.py`, `library.py` | Sampled frames can miss brief events or confuse opposite actions |
| Wording investigation | Different descriptions of raising/lifting hands produced different results | Conservative query normalization and separate related-state searches; historical local report `QUERY-BEHAVIOR.md`, current `query_language.py` | A held pose does not prove the raising movement occurred; no universal synonym coverage |
| Feedback and source correction | Results needed to be judged and corrected | Persistent ratings/notes, editable validated bounds, finer source-based intervals and source identities; historical `MULTI-VIDEO-REVIEW.md`, current tests and modules | Feedback is not automatic model training |
| Multiple recordings | Search more than one video without confusing sources | Upload limits, source selection, content identities and per-source temporal grouping | Session uploads are not a permanent media archive |
| Related/image/moment retrieval | Explore related descriptions and visually similar material | Separate result classes, reference-image search, projected-vector caching and self-overlap exclusion | Similarity is not confirmation of an action |
| Clip exports | Keep the actual matching portion | Source-matched H.264/AAC export, cached output validation and downloadable files | Re-encoding is not a lossless cut |
| Deeper visual review | Cross-source ranking, corrupt caches, one-frame clips and time labels had defects | Global equivalent-query fusion, cache validation/rebuilds, frame handling and timecode fixes; historical `DEEP-VISUAL-REVIEW.md`, retained regressions | The small visual development recording still had misses; no general accuracy claim |
| Speech-model integration | Search words heard inside a video | Pinned Quality/Fast profiles, isolated speech environment, audio extraction, word times and explicit no-audio/no-speech states | Speech does not include sound-event or speaker-identity search |
| Speech search and review | Repeated phrases, timestamps and transcripts had to be inspectable | Literal normalized phrase search, source-relative playback, transcript seeking, JSON/SRT and clip exports | No paraphrase search or guaranteed word alignment |
| Acoustic stress tests | Quiet, distant, filtered and clipped speech | Recorded LibriSpeech/AMI fixtures, modified existing recordings and non-speech controls; quiet-input gain capped for recognition only | Gain does not repair clipping or remove noise |
| Interface restructuring | The previous page was crowded and later looked too cinematic | Library/Find/Review separation, then three CueRove concepts; the final requested B direction became the graphite console with inline results/player | Browser emulation is not human usability or physical-device certification |
| State and compatibility fixes | Navigation, same-named sources and model API updates caused errors | Retained state, unique source labels, removed-upload suppression, structured X-CLIP projected-feature support, image validation and clean speech setup | Complete clean main installation remains unvalidated |
| Clickable import area | “Start with a video” looked clickable but was only a heading | Replaced it with a full-area upload control; removed its heading anchor; restored guidance, steps and file details | General drag-and-drop and screen-reader coverage still need further checks |
| Browser interaction testing | Clicks, outside taps, cancellation and keyboard paths needed testing | Twelve visible-browser scenarios; fixed query reversion and Library/Sources wording mismatch | This was automation, not a test with human participants |
| Online speech failure | An archival radio phrase was not recognized | Retained the failing example and transcript rather than reporting success; earlier local output `outputs/speech-test-nasa` | The original failure remains as baseline evidence |
| Recognition fix and comparison | Improve that failure without blindly changing every profile | Eight further downloads; 112 previous/candidate runs; Quality context windows, timing guard, preserved Fast segmentation, cache version 5, 15 final checks and browser confirmation | Some radio/distant speech and numeric-word queries remain missed |
| Sharing preparation | Make the project understandable and reviewable | README, screenshots, notices, setup scripts, tests, CI configuration, allowlisted source package and manifest | No remote publication or hosted-CI success is claimed |

## Issue and decision ledger

| Issue | Resolution or decision | Current status |
|---|---|---|
| Equivalent-query fusion could make less relevant sources tie | Rank/fuse globally before mapping back to source-local frames | Regression tested |
| Malformed or empty sample/vector caches | Validate and rebuild invalid data | Regression tested |
| Thumbnail metadata could break rendering | Handle invalid metadata and fall back safely | Regression tested |
| Time labels could round to `00:60.0` | Round before splitting minute/second fields | Regression tested |
| One-frame videos could fail sampling | Handle repeated samples and avoid unnecessary seeking | Regression tested |
| A response starting with “yes” could be accepted incorrectly | Require a strict affirmative action-check response | Regression tested |
| “Both arms” or singular/plural constraints could be discarded | Preserve meaningful qualifiers and do not equate movement with pose | Regression tested |
| Different files with the same filename confused source selection | Give each content source a distinct identity and display label | Application/UI tested |
| Removed files were silently re-added by a mounted uploader | Track removed upload tokens until a new upload occurs | Application/browser tested |
| Widget cleanup lost source, mode or language selections | Keep durable state independently of disposable widgets | Application/browser tested |
| New result values could reset a freshly typed query | Use stable input keys and restore saved queries after navigation | Application/browser tested |
| “More like this” changed a result widget after it was created | Apply a pending group before constructing the next results view | Regression/browser tested |
| Transformers structured video features were mistaken for patch tokens | Use projected pooled features and validate dimensions | Unit and real-model smoke tested |
| A newer PyAV decoder broke clean speech setup | Pin the working decoder and validate the isolated environment | Fresh speech setup/inference tested |
| Upload box did not open a picker | Use the actual uploader across the complete visible box | Browser pointer/keyboard/touch checks |
| Full-screen layout appeared to have two headers and excess top spacing | Remove framework header and empty stylesheet row; align library actions and remove repeated section label | [Desktop/phone browser spacing checks](header-spacing-review.md) |
| Preparation terminology looked like a file error; visible crying was missed across a shot change | Plain-language preparation states and a limited within-shot visual retry after strong sampled scene changes | [Preparation and scene review](preparation-and-scene-review.md) |
| A brief face slap was missed and similarity candidates looked like successful results | Keep empty action results visible, label possible matches as fallible, and separate other candidates; 22 real-model probes retain the unresolved recognition miss | [Brief-action review](brief-action-review.md) |
| Broader action footage exposed recognition and timing weaknesses | 72-source collection, 12 timed reels, full-search tests, a checksum-verified replay runner, device-routing and shot-evidence range corrections; rejected prompt/model trials retained | [Real-video action evaluation](action-benchmark.md) |
| Tiny speech islands lost sentence context | Context windows in Quality with original-time pauses | Comparative and browser tested |
| Added context could move the first word into leading silence | Narrow boundary-alignment timing guard | Unit and final real-speech checks |
| Applying Quality's context handling to Fast lost phrases/repetitions | Reject that candidate for Fast and preserve its prior segmentation | Comparative and final-policy checks |
| Old cached transcripts could hide processing improvements | Bump cache processing version to 5 | Cache regression checks; re-preparation required |
| Dependency advisories remain | Upgrade compatible dependencies and retain the unresolved findings explicitly | Three main-runtime advisories documented |

## Verification record

| Evidence | What it establishes | What it does not establish |
|---|---|---|
| [Current recognition comparison](recognition-fix.md) | 112 recorded-media evaluations; chosen policy found 42/50 expected phrases versus 39/50 before; 15 final checks | Independent held-out or general accuracy |
| [Structured recognition results](recognition-summary.json) | Counts, profile policy, selected improvements and rejected regressions | Perfect transcripts or exact timing |
| [Browser interaction review](browser-interaction-review.md) | Twelve scenarios using visible controls, file-picker events, keyboard and touch emulation | Screen-reader, physical-phone or all-browser coverage |
| [Console layout review](console-layout-review.md) | Current layout behavior and the earlier 48-test stage | Every later recognition change; use the recognition report for those |
| [Earlier redesign validation](redesign-validation.md) | Prior UI/runtime investigation and real-model smoke checks | A fresh validation of all historical claims on every run |
| [Dependency audit](dependency-audit.md) | Selected dependency scans and the remaining findings | Comprehensive security certification |
| `test_*.py` and optional real-model smoke scripts | Current 84-test suite and repeatable model-execution checks | Broad recognition benchmarking |

Historical local reports, scripts and raw evaluation records remain in the workspace. Old counts and “not implemented yet” statements in those snapshots must be read in their historical context, rather than treated as current status. This consolidated record links the current evidence suitable for the prepared source bundle without copying private chat material.

## Keeping this record useful

For each meaningful change, record the problem or trigger, implementation, relevant modules, validation, measured before/after behavior when available, and unresolved limitations. Keep unsuccessful trials when they explain a decision. Update the README for current behavior; keep older reports as dated or clearly historical snapshots. Do not invent an entry for an unimplemented proposal or claim a transcript is complete without a verified export.

Next priorities: improve temporal recognition against the retained held-out failures, a fresh installation on another computer, a short demonstration using cleared media, independent human usability feedback, and the outstanding dependency work. Public GitHub upload remains subject to the user's instruction to start.

## Additional real-video compatibility work

The [UT-Interaction round](video-expansion.md) added 20 continuous recordings and 120 excerpts from those recordings. Timestamp sampling corrected packed-B-frame AVI preparation failures (1/120 to 120/120); cached browser copies corrected unsupported AVI playback; source-clock-aware exports corrected delayed-frame drift. Eight new automated tests bring the suite to 71. The actual browser upload/prepare/play/seek workflow passed, and all 20 local review recordings played and sought in Edge. Whole-frame action retry was rejected after adding a false match; the model and strict parser remain unchanged. Continuous-source temporal scoring retains missed actions and false matches explicitly. No GitHub upload was performed.

## Recognition repair after continuous-video failures

The [current repair](recognition-repair.md) combines finer samples, general Quality checking, bounded temporal evidence and a validated waving expert. A global background gate and clapping expert were rejected after identifying recall or false-match regressions. A live test caught a brief event hidden by an overly strict isolated-result filter; the retained overlapping-context rule now returns the reported 41–44 second hand-to-face moment under Related. The exact slap label remains unconfirmed. All 84 automated tests pass. Replayed real-model decisions, fresh full-source inference, visible browser controls and paired excerpt regression are identified separately in the report. Models remain pretrained, and GitHub remains untouched.

## Crying miss and inline import

Added inline video import with automatic preparation and scope preservation. Reproduced the ending crying miss, normalized the query and added bounded source-resolution face checking. An initial talking-face false candidate was caught and rejected with a checker preference floor. Final real-browser search found one ending range; 97 tests passed. [Measured evidence and limits](crying-detail-and-inline-import.md).

## Qwen and face appearances

Replaced the X-CLIP retrieval implementation with pinned Qwen3-VL-Embedding-2B, retaining historical evaluation records. Added reusable video embeddings, GPU memory sharing with the action checker, honest export provenance, and face appearance browsing with source-time playback and preview deletion. 104 tests passed. [Migration evidence](qwen-and-face-browser.md).

## Broader recognition and related-project review

Evaluated twelve action excerpts, a full continuous source and cross-video retrieval using fresh model inference. Both successes and failures are retained: phrase-dependent misses, ranker confusions and extra false ranges remain. Inspected five related repositories and checked their model artifacts/configurations. No production thresholds or models were changed. [Recognition evaluation](recognition-and-paraphrase-evaluation.md) · [Repository comparison](related-projects-research.md).

## VideoPrism and candidate preservation

Implemented verified native VideoPrism, full-picture sixteen-frame sampling and sequential shared-frame decoding. Paired retrieval favored VideoPrism (20/24 exact first versus Qwen 16/24), making it the workspace default. A real query regression exposed silent wording replacement; original descriptions are now preserved. Optional checking is off by default and cannot hide the original shortlist. Real-browser model switching, exports and related search passed after a caught hot-update metadata bug was fixed. 111 automated tests pass. Crying wording failures, false suggestions and unconfirmed slap semantics remain documented. Cache deletion was blocked by automatic approval review; no cleanup was falsely claimed. [Complete evidence](videoprism-repair.md).

## Clip download and interface clarity

Separated one-click deferred MP4 download from JSON/SRT, moved the main download action above the player, added explicit minutes:seconds controls and isolated feedback from clip selection. Feedback uses a fragment so saving preserves playback and its confirmation disappears. Speech preparation is visible and available within the first query. Navigation avoids a second render, hidden tabs defer work, and a caught face-play tab-identity regression was fixed. 117 automated tests and real clip/feedback/speech/mobile/face browser checks pass. No model or dependency was added. [Design research and validation](interface-clarity.md).


## Compact search and library expansion

Retired large checkers and duplicate models; added distinct compact meaning/sound/appearance models, persistent folder collections, background preparation, saved searches, bookmarks, scene browsing, local automation and storage guards. Fixed Sound/Combined tab state. See [changes and executed evidence](lean-expansion.md).


## Saved folders and clip bundles

Added manual refresh of saved folders, changed/missing-source invalidation, bookmark notes/removal and source-bound multi-clip ZIP export. Ran a pinned VidXP action-provider comparison with shared weights, preserving mixed results and scope limits. No extra models or interface copying. [Current report](vidxp-comparison-current.md).


## Optional local MCP connection

Added an official-SDK stdio adapter that shares the existing authenticated local service, with token-free configuration export, five default search/read tools and two explicitly enabled preparation/export tools. Input bounds, original-path filtering, structured output, optional dependency isolation and runtime exclusion from the source ZIP are covered by tests. The real client exercised all five search modes, background preparation and a playable source-bound clip. Main checks passed 146 tests, with two protocol cases separately passing in the optional SDK runtime. No additional AI model weights were downloaded. [Setup and evidence](mcp.md) · [Release priorities](release-priorities.md).

## Reliability, longer recordings and Windows installation preview

Implemented 24-window preparation and embedding checkpoints, persistent preparation recovery, byte-range MP4 playback, sixty-minute/2 GiB folder references, speech checkpoints and a digital-silence VAD fix. Added unsigned Windows setup with selected model storage, optional features, isolated runtimes, startup health checks and program-only removal. New frozen six-action ranking checks and a 12-minute engineering workload are documented with failures and scope limits in [the release report](release-three.md). A fresh isolated runtime was installed and exercised on this laptop; this is not a second-machine validation or a claim that all visual misses are fixed. GitHub remains on hold.

## Native Windows setup and bundled runtime

Kept the current icon temporarily at the owner's request, assigned it to launch/setup/browser assets, added a pinned private Python runtime and native Windows setup/launch/removal, avoided default PowerShell script-policy failures, added shorter-path handling, and checked dependency pins locally on resume. The visual processor now uses the shared inference lock. [Latest validation and remaining release gates](desktop-polish.md).

## Review and search workflow additions

Added selected-result preview strips with playback seeking that preserves export times, explicit visual/exact-speech timing conditions, local reversible face-group labels and membership edits, ordered Final Cut Pro 7 XML export and optional OCR in an isolated runtime. Real OCR, independent XML parsing and browser downloads passed. Codec testing exposed an unsupported MP4; playback now normalizes unsupported codecs while keeping compatible H.264 sources direct. Explore executes locally but failed both tested action descriptions; it remains visibly experimental. [Implementation and evidence](workflow-additions.md).

## Grouped face browsing and clearer clip navigation

Changed the default Faces view from separate appearance tracks to editable suggested groups, reused existing SFace vectors with balanced and strict options, retained unencodable appearances and added a grouping-unavailable fallback. Replaced the always-visible five-frame row with a labeled playback slider and optional larger timestamped previews; frame clicks now synchronize the slider. The current 39-track gallery changed from 20 strict groups to 14 suggestions, without establishing identity accuracy. [Checks and limits](face-timeline-polish.md).

A follow-up wording pass replaced Person group with Person and Seen counts, When they appear, and Fix a mistaken match. Existing face interaction checks passed all 20 cases; an additional browser-test-server launch was blocked by automatic approval review. Recognition behavior and stored corrections are unchanged.

## Library navigation and separated visual results

Renamed the Sources navigation/page to Library. Visual results now default to a three-item Best matches shortlist with remaining, broader and resemblance results in separate views. Cards distinguish the search phrase from observed evidence, user-rejected hits leave the shortlist immediately, and only user-confirmed results receive a confirmation badge. Selection, image search, empty views and mode changes are covered by tests. This is a presentation and feedback change, not improved recognition accuracy. [Executed checks and limits](result-clarity.md).

## Preparation tail-rounding repair and home navigation

Fixed a reproducible final-frame rounding failure in the action-test compilation with bounded one-millisecond timestamp tolerance. The same file prepared all 42 sections while preserving its source and first checkpoint. Added focused retry, more accurate readiness progress and a clickable, keyboard-accessible CueRove logo that returns to Library without clearing videos. [Executed checks and remaining limits](preparation-home.md).

## Capitalization-dependent visual ranking repair

Reproduced a user report where HANDSHAKE ranked the handshake fourth while lowercase handshake ranked it first. Visual embedding input now normalizes case and whitespace without changing the displayed original query. Nine case pairs and an actual browser search matched after the repair; the correct 4-6-second window became first. Unrelated and absent-action candidates remain possible. [Evidence and limits](visual-case.md).

## Full-recording playback with highlighted moments

Review now keeps the full source playable while highlighting the selected range on a live seek bar. Added Jump to moment and Watch from start, removed the competing bounded slider, and kept downloads tied to the selected interval. Real browser checks crossed both range boundaries, verified keyboard navigation and downloaded the unchanged two-second selection while viewing elsewhere. [Evidence and limits](recording-highlight.md).

## CueRove naming and private repository preparation

Renamed the interface, Windows application/setup, export names and MCP configuration to CueRove while preserving existing model caches and library data. Reorganized current documentation and prepared issue forms with screenshots deferred. Created a private repository under Mahamoud-tech, preserved its initial README commit and uploaded the verified 246-file source tree. No public release or own-code license was selected. [Validation, compatibility and upload record](cuerove-rename.md).
