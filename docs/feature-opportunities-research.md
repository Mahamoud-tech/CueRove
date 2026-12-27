# CueRove feature opportunities: VidXP and adjacent tools

Research only. No capability installation, model download, feature implementation or new head-to-head benchmark was performed in this pass. Current upstream documentation can describe a newer state than the pinned VidXP source used for the earlier action-provider experiment. Our partial VidXP browser installation does not establish full-product accuracy. CueRove's unfinished Explore work remains awaiting real-video validation and packaging.

## What VidXP documents today

The [project overview](https://github.com/grayhatdevelopers/vidxp) lists five search families, evidence-backed queries, actor-group overlays and separate repositories. CueRove already has visual, speech, meaning and environmental-sound search, face appearances, collections, clips, feedback and local automation. These shared categories are not all missing CueRove features. Neither a feature list nor a common model establishes better recognition.

| Documented VidXP feature | Meaning for CueRove |
|---|---|
| Face groups with highlighted-video export | CueRove can browse/group appearances; tracked overlay export is a distinct addition. |
| Evidence boards, keyframes and clips | Add a compact sequence preview around each result, building on current thumbnails and playback. |
| Named repositories | More isolated than collections: separate client/project indexes and settings. |
| Optional grounded answers | Related to Explore, but its current answer adapter has a different evidence boundary. |
| Editor connection | A Premiere panel searches existing project media through its service. |
| Expanded automation | Import/upload workflows, progress and richer evidence returned through API/MCP. |

The [local API guide](https://github.com/grayhatdevelopers/vidxp/blob/main/docs/local-api.md) makes an important distinction: its optional Ollama answer adapter currently receives structured search evidence, not raw video/audio. Transcript text can support generated claims; visual/action/sound results remain retrieval evidence until an enrichment layer provides citable descriptions. It falls back to deterministic evidence when the answering service is unavailable. Thus a field labelled Question does not imply unrestricted understanding of every event. The documented optional answer-model download is about 3.4 GB, plus a separately managed runtime when required; it is not included in every base search-storage figure.

The [Premiere integration guide](https://github.com/grayhatdevelopers/vidxp/blob/main/docs/integrations/premiere-pro.md) describes searching selected project clips/bins without leaving the editor. It explicitly leaves timeline navigation, marker creation and snippet insertion as future host-adapter operations. It also lists host-validation gates and macOS UXP transport limits. Do not promise that it already inserts every search result into an edit.

The [installation guide](https://github.com/grayhatdevelopers/vidxp/blob/main/INSTALLATION_GUIDE.md) documents a desktop setup/service manager, a browser workspace, optional features and selected model downloads. Its supported setup currently describes CPU processing; supported GPU setup is unfinished. It estimates roughly 8.95 GiB for its managed runtime and five search-model sets, before media/indexes and the optional answering setup. These are upstream estimates, not a local complete-install measurement or directly comparable to CueRove's model-only figure.

## Roadmap is not a shipped feature list

VidXP's README lists cross-video person matching/actor labels, stronger face tracking, connecting visible people to dialogue, broader library question-answering and supported GPU acceleration as future improvement areas. Do not count these as fully delivered advantages. The [changelog](https://github.com/grayhatdevelopers/vidxp/blob/main/CHANGELOG.md) separately records implemented action search, ingestion states and durable workflow/evidence improvements. Website visibility depends on installed capabilities and the selected interface.

## Other tools: useful design patterns

[TwelveLabs search documentation](https://docs.twelvelabs.io/api-reference/any-to-video-search/make-search-request) separates visual, non-speech audio and transcription searches and provides modality operators plus lexical/semantic speech choices. This suggests explicit conditions in CueRove: find a visible car AND a spoken phrase in an overlapping time interval. Ranking fusion alone does not enforce that both happened together. Its [results UI](https://docs.twelvelabs.io/docs/resources/playground/search) also describes scrubbable thumbnail strips. These are reference patterns, not a proposal to switch CueRove to a cloud service or a claim of equivalent accuracy.

[Immich's search guide](https://docs.immich.app/features/searching/) illustrates useful metadata filters and OCR search. Its [face-group workflow](https://docs.immich.app/features/facial-recognition/) includes user-assigned names, hiding and merging groups. CueRove could similarly add editable local group labels and corrections using current face embeddings; labels would be user assertions, not automatic identification. Cross-video linking would need separate error testing.

[PySceneDetect's detector documentation](https://github.com/Breakthrough/PySceneDetect/blob/main/website/pages/api.md) describes adjacent-frame content comparisons and an adaptive detector that reduces false cuts from camera motion. That is a possible upgrade to CueRove's coarse sampled scene browsing, without another neural model. It still needs video decoding, processing time and evaluation on fades, flashes and fast movement. A scene cut is not automatically the exact beginning/end of an action.

[OpenTimelineIO](https://github.com/AcademySoftwareFoundation/OpenTimelineIO) represents edit order, durations and external media references rather than embedding media itself. This supports a future editable selects timeline from bookmarks. Current non-native adapters are separate plugins; older documentation that implied every adapter ships in the core package is insufficient. Validate the target editor, frame rate, source in/out points, audio and variable-rate footage before advertising compatibility.

[PaddleOCR's recognition module](https://www.paddleocr.ai/main/en/version3.x/module_usage/text_recognition.html) provides a basis for optional screen-text search. A full implementation also needs detection, timestamps, deduplication and suitable language models. This could find slides, signs or subtitles that nobody says aloud. Runtime and model storage need measurement; OCR is not reliably provided by ordinary visual embeddings.

## Prioritized additions for CueRove

The storage/complexity estimates below are engineering judgments, not measured implementations.

| Priority | Proposed feature | New recognition weights? | Acceptance check |
|---|---|---|---|
| 1 | Finish and evaluate Explore | Optional model already downloaded in preceding work | Correct/unsupported answers, wrong anchors, evidence scope and editable ranges; release remains unfinished. |
| 2 | Evidence strip: several frames around a result | No | Frames and clicks map to the original source clock; no repeated decoding on ordinary reruns. |
| 3 | Require visual + spoken conditions | No | Both conditions overlap within a declared tolerance; separate negative examples do not count as joint matches. |
| 4 | Face-group labels, merge/split corrections | Reuse existing models initially | User edits persist; no identity claim; wrong merges are reversible. |
| 5 | Export a bookmark sequence for an editor | No recognition model | Source references, order and in/out points round-trip correctly in the chosen editor. |
| 6 | Search text visible on screen | Yes, optional OCR | Legibility/language tests, deduplication and honest timestamp granularity. |
| 7 | More precise scene boundaries | No neural model required | Cuts/fades/movement checks improve real examples without increasing false boundaries. |

Evidence strips, required-condition search and editorial exports are the strongest low-model-storage candidates. Preview frames, caches and exported video still consume disk space. Premiere plugins, remote hosting and automatic speaker-to-face association have larger maintenance/evaluation costs and should wait until the local workflow is dependable.

## Community observations and limits

A [personal B-roll discussion](https://www.reddit.com/r/VideoEditors/comments/1feoku9/) describes demand for retrieving one's own footage; replies challenge claims that automation replaces editorial selection. A [Premiere transcript-search complaint](https://www.reddit.com/r/premiere/comments/1lgcy8v/) describes unwanted playhead movement disrupting edits. The practical takeaways are reusable selects and explicit click-to-seek behavior while preserving a user's place. These are individual, self-selected accounts, not representative research or proof of hiring value.

The recommended direction is to make found moments inspectable and reusable while retaining CueRove's own player/results layout. This research does not establish a superior product, and no new VidXP components were installed.
