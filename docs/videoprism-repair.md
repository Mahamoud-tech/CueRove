# VideoPrism retrieval repair

## Current behavior

The workspace defaults to pinned native **VideoPrism LVT base**. Qwen remains selectable under Search settings. VideoPrism's downloaded safetensors file matched its publisher SHA-256; the selected snapshot occupies about 0.994 decimal GB. The native Transformers processor and normalized text/video features are used; inference is float32, not an untested quantization. [Pinned model](https://huggingface.co/google/videoprism-lvt-base-f16r288/tree/fb6de9f0eb7bc285be86bdca1cf7daa3e3ef51ff) · [Artifact verification](videoprism-model-provenance.json).

Sampler v4 preserves the **whole picture**, fitted within a 288-square canvas, with sixteen observed frames per overlapping two-second window. The old 224-square center crop discarded about 45% of the reported wide source's picture. Imported legacy samples are upgraded when searched. Overlapping windows share decoded frames in temporal order instead of repeatedly seeking backwards through the same H.264 keyframes. Failed reads still retry on decoded source timestamps; missing frames are never invented.

The text actually entered is the primary search. A real regression showed that silently expanding `crying` to `a person crying` changed the result and lost the ending. Equivalent wording is now a suggestion, with explicitly entered extra descriptions or a separate Broaden search. This is a preservation fix, not a claim that embeddings understand every synonym, qualifier or negation.

Search ranks a bounded, library-wide shortlist of at most twelve suggestions. The SmolVLM yes/no checker is **optional and off by default**. Checking is applied only to shortlisted windows. Its responses are advisory: a No cannot erase the original suggestions, and the older isolated-window/overlap gate does not filter this workspace path. A reviewed result remains machine-reviewed, never human-confirmed. The legacy gate remains available to historical benchmark code; those old results are not rewritten.

Related descriptions, appearance matches and original suggestions remain separate. Exports identify the retriever revision, actual search descriptions, candidate list and any optional checker. Switching models clears obsolete results while retaining imports and the search text. Embeddings are separated by engine revision, sampling geometry, source frames and timing. GPU residency is shared between registered visual models rather than loading all of them on the GPU together.

## Real inference, including failures

The paired comparison used the same twelve labelled UT/KTH excerpts and the same sixteen-frame samples for both engines. Twenty-four searches include one standard and one alternative description per action. This is a small selected test, not a general accuracy estimate or independent test of absence detection.

| Retriever | Exact action first | Correct action in first three |
|---|---:|---:|
| VideoPrism | 20/24 | 24/24 |
| Qwen | 16/24 | 22/24 |

[VideoPrism rankings](videoprism-ranking.json) · [Paired Qwen rankings](videoprism-qwen-ranking.json).

On a complete 40.13-second annotated recording, both engines ranked the handshake interval first and the punch interval second. Their first punch suggestion was incorrect. The absent bottle-drinking query still returned similarity suggestions; these are explicitly not detections. No universal cosine threshold was invented from this small collection. [Full-source results](videoprism-continuous.json).

With the actual workspace phrase preparation, `crying` retrieves the reported ending first at **127.0–128.958 seconds**, with another ending section at 124–126 seconds. The first score is almost tied with an unrelated earlier suggestion, so this is fragile ranking rather than confident recognition. `a person crying` and the longer tears description still miss the ending in the displayed shortlist. Qwen also missed it in the paired retrieval check. These failures are retained.

On the other reported source, the 42–44 second interval appears third for `slaps`, second for `slaps someone`, and second for the longer face-slap wording. Other suggestions precede it. Overlap with the user's reported interval is not independent proof that a slap happened. The exact action remains unconfirmed. [Reported-query results](videoprism-reported-queries.json).

## Application checks

All **111 automated tests** pass, including full-picture edge evidence, genuine tail frames, recovery of corrupted indexes, legacy sample upgrades, bounded checking, overlap suppression that preserves the candidate budget, No-response candidate retention, cross-engine cache isolation, source identity, feedback and text-token limits. Ruff's undefined/unused-name checks pass. These tests do not substitute for recognition evaluation.

A real Edge browser session exercised upload, preparation, VideoPrism search with checking off, playback, JSON download, related search without a checker, Qwen switching, retained source/query state and phone-width layout. The downloaded JSON identifies the actual selected engine; no rendering exception or horizontal overflow was observed. A hot-update compatibility failure in Qwen metadata was caught and corrected before the successful rerun. [Browser results](videoprism-browser.json). These are local checks; a completely fresh main dependency installation remains unvalidated.

A separate real-browser search on the reported crying source confirmed the original query was retained and the ending was first, with no checker loaded. Another browser session explicitly enabled Quality review and retained all three source candidates while checking just those three windows. [Crying browser result](videoprism-crying-browser.json) · [Optional review browser result](videoprism-optional-browser.json). The browser automation was adjusted to click the visible checkbox label rather than its covered native input; the successful rerun did not force a hidden control.

## Storage and cleanup

Seven unique installed model artifacts now total about **16.51 GB**: VideoPrism, optional Qwen, two optional SmolVLM sizes, YuNet, and two Whisper profiles. They are not all loaded together, and basic visual search does not require SmolVLM. The optional Quality checker uses the existing local BF16 conversion (~4.50 GB); its upstream original would download about 9 GB on a fresh installation. The smaller shared checker checkpoint occupies ~2.03 GB here.

The duplicate large-v3 speech weight was hash-verified against the active project copy. Automatic approval review rejected deletion of that cache and inactive X-CLIP with **blocked by policy**. No deletion was performed. Those retained caches total about **3.88 GB**, so all listed models plus these caches occupy about **20.39 GB**. Successful removal would leave about **16.51 GB**, including the new VideoPrism download. This excludes Python environments, sampled frames, test media and unrelated files. [Exact byte accounting](model-storage.json).

Private footage, frames, filenames and source hashes are excluded from this report and the source bundle. The original files and the running app were retained. No GitHub push was performed.
