# Application engineering around pretrained models

CueRove combines pretrained recognition models with a local video-search, review and export system. Its contribution is the application pipeline and its tested behavior. It does not claim to have invented or trained VideoPrism, Qwen3-VL-Embedding, SmolVLM2 or Whisper.

## Responsibility boundary

| Component | What it provides | What the application adds |
|---|---|---|
| VideoPrism / Qwen3-VL-Embedding | Relationships between text, sampled video and images | Window sampling, cross-source retrieval, equivalent-query fusion, vector caching and result organization |
| SmolVLM2 | An approximate visual response to an action question | Candidate checks, strict answer parsing, refinement of source intervals and explicit separation of unconfirmed results |
| Whisper via faster-whisper | Recognized words and estimated timings | Video audio extraction, model/profile selection, recognition context policy, original-time mapping, transcript caching and phrase search |
| FFmpeg and media libraries | Decoding and encoding primitives | Source identity checks, requested interval validation, clip preparation and downloadable source-derived MP4 files |
| Streamlit | Browser widgets and rendering | CueRove's navigation, layout, state persistence, error/recovery paths and integrated review workflow |

The models do not implement CueRove's library, interface, persistent feedback, query matching, cache policies or source export workflow.

## Implemented application work

| Area | Implemented behavior | Code |
|---|---|---|
| Source management | Up to five uploads, byte/duration limits, duplicate-content detection and distinct identities for same-named recordings | [studio.py](../studio.py), [search_engine.py](../search_engine.py) |
| Visual indexing | Overlapping windows, sampled frames, source-relative intervals, cached samples and thumbnails | [search_engine.py](../search_engine.py), [presentation.py](../presentation.py) |
| Video compatibility | Consistent decoded source timestamps for unreliable AVI indexes, bounded recovery, cached browser playback and source-clock-aware cuts | [video_decode.py](../video_decode.py), [media_tools.py](../media_tools.py) |
| Library-wide retrieval | Rank across selected sources, fuse equivalent descriptions globally and keep source-specific intervals separate | [library.py](../library.py), [search_engine.py](../search_engine.py) |
| Query interpretation | Conservative equivalent descriptions that preserve side, object, negation and singular/plural constraints; separate related searches | [query_language.py](../query_language.py) |
| Visual inspection | Optional checks with conservative parsing; distinguish direct, related, similar and unconfirmed candidates | [verification.py](../verification.py), [library.py](../library.py) |
| Visual reference search | Normalize and cache projected vectors, search from an image or selected moment, exclude overlapping self-matches | [similarity.py](../similarity.py) |
| Time refinement | Recheck original source footage in finer overlapping sections; retain coarse results if refinement fails | [library.py](../library.py) |
| Speech preparation | Separate runtime, no-audio/silence states, recognition-only quiet-input gain and original-time decoding windows | [speech_worker.py](../speech_worker.py), [speech_audio.py](../speech_audio.py) |
| Profile-specific recognition | Quality groups nearby fragments with context; Fast preserves its earlier segmentation after comparative testing found regressions | [speech.py](../speech.py), [speech_worker.py](../speech_worker.py) |
| Phrase retrieval | Case/punctuation normalization, consecutive-token matching, repeated occurrences, multiple sources and rejection of long-pause joins | [speech.py](../speech.py) |
| Cache correctness | Source/model/revision/language/version identity; reject stale or malformed entries rather than reuse incorrect results | [speech.py](../speech.py), [search_engine.py](../search_engine.py) |
| Human review | Correct/Wrong/Unsure, editable notes, validated bounds, persistent SQLite records and separate human/model timings | [feedback.py](../feedback.py), [studio.py](../studio.py) |
| Exports | Browser-downloadable clips, visual/speech JSON and SRT; original media remains unchanged | [media_tools.py](../media_tools.py), [speech.py](../speech.py) |
| Interface | Graphite/cyan console, inline player and results, transcript seeking, source selection, retained query state and a fully clickable import area | [studio.py](../studio.py), [style.css](../style.css) |
| Verification | Automated application tests, real-model smoke tests, browser click/keyboard/touch scenarios and before/after recorded-speech evaluation | [test modules](../test_speech_audio.py), [visual smoke](../smoke_library.py), [speech smoke](../smoke_speech.py), [evidence index](development-history.md#verification-record) |

## Concrete example: recognition failure and measured improvement

The original NASA recording contained an expected later phrase, but the recognizer received short isolated fragments and produced unrelated words. Literal search then correctly found no occurrence of the requested phrase in that incorrect transcript. The failure was upstream recognition preparation, not evidence that adding a search box alone solved the task.

The application change retained nearby speech context while keeping source-time pauses. Tests also exposed a first-word alignment issue in the added context, which received a timing guard. The same context approach caused regressions in Fast, so it was not enabled there. Quality subsequently found the original phrase at approximately 5.68–7.64 seconds through the running browser workflow, and source clip export passed.

Across the selected development policy, expected phrase checks improved from 39/50 to 42/50. That result comes from a small development set and does not establish general accuracy. See [the full comparison and rejected alternatives](recognition-fix.md).

## Accurate project description

CueRove is a local multimodal video-search application that integrates pretrained visual and speech models with custom indexing, retrieval, cache management, human review and clip exports. The implementation includes profile-specific speech preparation and regression testing against recorded media. Its current scope is a small local video library.

This description concerns what exists in the project. It does not claim invention of the underlying models, large-scale deployment or training a new recognition model. The user-facing interface imports video files; WAV/FLAC speech fixtures used by worker tests do not imply that standalone audio import is implemented in the interface.

## Claims to avoid

- Training or inventing the pretrained models.
- Universal action understanding, exact word boundaries or guaranteed recovery of absent/misrecognized words.
- Feedback automatically teaching the recognizer or personalizing rankings.
- General accuracy from a small held-out visual comparison, broad multilingual validation or production security certification.
- Public hosting or GitHub CI success before those have actually been performed.

Further reading: [build history](development-history.md), [architecture](architecture.md), [limitations and usage](usage.md), [third-party notices](../NOTICES.md).

## Broader visual evaluation

The [72-video evaluation](action-benchmark.md) adds source checksums, independent published-frame labels, sampled inspection, explicit query splits, constructed multi-action timelines, absent-action controls and whole-search temporal scoring. The retained implementation fixes device routing and bounds successful shot retries to the sampled evidence. Rejected prompt, full-frame, native-video, larger-model and dense-source experiments remain documented; the app does not claim a newly trained model or a resolved slap detector.

The [additional continuous-video evaluation](video-expansion.md) isolates real AVI decoding and browser playback failures, corrects source-clock drift, and compares crop/whole-frame views with a fixed held-out set. A whole-frame fallback remains disabled because it added a false match. This work improves video handling; it does not establish reliable action recognition.

## Current recognition engineering

The [recognition repair](recognition-repair.md) adds action-aware model routing, answer-preference gating, one-hop temporal context, automatic fine-sample preparation and traceable filtered decisions. A real browser failure drove a brief-action regression test instead of a timestamp-specific exception. Rejected clapping and background-gate policies remain documented. These are measured pipeline changes around pretrained models; no new model training is claimed.

## Source-resolution facial detail

Implemented temporary source-aware face tracks, query-safe routing, temporal source bounds, rejection handling, answer-preference filtering and export evidence around pretrained models. Added inline preparation without resetting existing source selections, model-resource lifecycle cleanup, and automated/browser regressions. [Evidence](crying-detail-and-inline-import.md).

## Full-picture retrieval and optional review

The current workspace uses verified native VideoPrism by default, preserves the original search wording, retains full-picture sixteen-frame samples and shares overlapping decoded frames. A bounded global shortlist avoids spending the optional checker on every window. No responses cannot erase suggestions, and exports retain engine-specific provenance. Paired retrieval, exact reported queries and browser controls were evaluated separately; wording failures and false suggestions remain explicit. [Current evidence](videoprism-repair.md).


## Saved folders and clip bundles

Added manual refresh of saved folders, changed/missing-source invalidation, bookmark notes/removal and source-bound multi-clip ZIP export. Ran a pinned VidXP action-provider comparison with shared weights, preserving mixed results and scope limits. No extra models or interface copying. [Current report](vidxp-comparison-current.md).


## Optional local MCP connection

Added an official-SDK stdio adapter that shares the existing authenticated local service, with token-free configuration export, five default search/read tools and two explicitly enabled preparation/export tools. Input bounds, original-path filtering, structured output, optional dependency isolation and runtime exclusion from the source ZIP are covered by tests. The real client exercised all five search modes, background preparation and a playable source-bound clip. Main checks passed 146 tests, with two protocol cases separately passing in the optional SDK runtime. No additional AI model weights were downloaded. [Setup and evidence](mcp.md) · [Release priorities](release-priorities.md).
