> Historical baseline: see [current expansion and limitations](lean-expansion.md) for the active model stack and added features.

# Architecture

CueRove separates the interactive workspace, retrieval logic and speech worker. Uploaded originals remain in session memory or temporary processing files; derived indexes and transcripts persist locally.

```mermaid
flowchart TD
    A[Imported source videos] --> B[Library and content identity]
    B --> C[Overlapping sampled windows]
    C --> D[VideoPrism or Qwen retrieval]
    Q[Description or reference image] --> D
    D --> E[Optional SmolVLM2 action check]
    B --> F[Separate speech worker]
    F --> G[Audio decoding and speech detection]
    G --> H[Whisper transcription with word times]
    P[Remembered phrase] --> I[Consecutive word matching]
    H --> I
    D --> J[Timestamped candidates]
    E --> J
    I --> J
    J --> K[Review player and human corrections]
    K --> L[FFmpeg clip export / JSON / SRT]
```

| Module | Responsibility |
|---|---|
| `app.py`, `studio.py`, `style.css` | Streamlit entry, Library/Find/Review navigation, state and presentation |
| `search_engine.py` | Full-picture sixteen-frame sampling, source cache, engine selection and ranking |
| `video_decode.py` | Bounded timestamp reads for AVI and frame-seek recovery, using decoded source PTS |
| `verification.py` | Pinned SmolVLM2 action checks with conservative answer parsing |
| `library.py`, `query_language.py` | Source-aware retrieval, equivalent/related descriptions and refinement |
| `similarity.py` | Projected visual-vector cache and reference retrieval |
| `speech.py` | Versioned transcript cache, worker coordination and literal phrase matching |
| `speech_worker.py`, `speech_audio.py` | Separate speech environment, audio levels, VAD and transcription |
| `presentation.py` | Escaped excerpts, thumbnails, bounded image decoding and timeline markup |
| `feedback.py`, `media_tools.py` | SQLite feedback and source-matched clip exports |

## Tradeoffs

Sampled windows keep indexing practical on a laptop but cannot prove that every brief event was observed. The optional verifier checks sparse frames, so it is not exhaustive temporal reasoning. Related and visually similar results remain visibly distinct from verified candidates.

Literal speech retrieval is easy to inspect against the transcript, but it depends on recognition quality and does not support paraphrases. Isolated VAD islands avoid combining distant speech regions into misleading source timestamps. Manual reviews retain model timings separately instead of rewriting the transcript as ground truth.

The app is deliberately scoped to a small local library. Authentication, tenant isolation, scalable processing queues and public hosting are future deployment work, not existing features.

## Visual evidence and evaluation

`VisualVerifier(device)` places both weights and input batches on the selected processor. `check_with_evidence` preserves the span of a successful shot-specific retry; `library.check_interval` brackets that span in source time before occurrence grouping, retaining one neighboring sample at each edge. Full-window checks and legacy checker adapters retain their original intervals. Exported checks include acceptance and evidence bounds. `benchmark_visual.py` runs checksum-verified labeled intervals independently of the UI. See the [action evaluation](action-benchmark.md) for real-model outcomes and unresolved failures.

Sampler version 3 reads AVI on one decoded timestamp clock. Other containers retain the existing frame-number fast path; a failed read reruns the complete sample set with timestamp decoding. It never pads a missing tail with an invented frame. The bounded FFmpeg filter selects genuine decoded frames and maps requested times using integer PTS and the stream time base. Browser playback normalizes non-MP4 sources to a cached H.264 copy; AVI exports use output seeking and constant frame rate to preserve delayed source timestamps. Originals stay unchanged. See [real-video compatibility and recognition checks](video-expansion.md).

## Historical Quality gating pipeline

This gate describes earlier experiments. The current workspace uses a bounded advisory shortlist, preserving all suggestions after review; see [VideoPrism repair](videoprism-repair.md). Legacy benchmark callers retain this gate. The selected source cache was upgraded to two-second sections for Quality. `choose_checker_profile` routes narrowly recognized unqualified waving descriptions to the validated 500M expert; other descriptions use the general 2.2B checker. Negation and complex qualifiers preserve the general route. The general checker reads eight ordered frames, keeps strict affirmative parsing and returns a structured Yes/No preference. `supported_intervals` retains strong seeds with one hop of weaker overlapping context; weak chains cannot propagate acceptance. Fast retains its original scene retry. `Match.support` carries per-window evidence without replacing the retrieval score.

Result exports record raw frame-check acceptance, retained temporal decisions, rejection reasons and model identity. Grouping preserves the highest-scoring section as the representative. Related hand-to-face contact remains distinct from confirmed slapping. [Current experiments and limits](recognition-repair.md).

## Face-detail verification and inline import

`face_detail.py` provides hash-verified YuNet localization and source-time-bounded face tracks to `library.py` through a temporary source-aware detail provider. `query_language.py` restricts this path to unqualified crying/sobbing descriptions; `verification.py` applies the pinned face checker and answer-preference floor. `studio.py` prepares newly imported sources before constructing the scope widget and clears obsolete model resources without clearing session uploads. [Validation and limitations](crying-detail-and-inline-import.md).

## Retrieval migration and face browsing

`qwen_backend.py` handles pinned native Qwen embeddings. `model_runtime.py` serializes GPU residency and parks other visual models on CPU. `face_browser.py` scans, tracks and caches source-bound face appearances without identity recognition. The Faces review tab provides timestamp playback and local preview removal. [Details and limitations](qwen-and-face-browser.md).

## Current VideoPrism path

`videoprism_backend.py` uses native pinned video/text features. Sampler v4 fits the whole frame to 288 square and supplies sixteen source samples; legacy cache upgrades occur before workspace search. Engine revisions and frame geometry separate embeddings. `library.search_library(candidate_limit=12, advisory=True)` retains retrieval suggestions independently of optional review. `studio.search_descriptions` preserves the original words and accepts only explicitly entered extras. [Evidence and limits](videoprism-repair.md).

## Interaction execution

Navigation and clip-time forms apply callbacks before rendering. Deferred MP4 generation runs only when Download video clip is clicked; downloads do not rerun the player. A Streamlit fragment isolates feedback saves. Stable tracked tabs skip hidden galleries/transcripts. Speech can prepare transcripts during the first nonempty search. [UI evidence](interface-clarity.md).
