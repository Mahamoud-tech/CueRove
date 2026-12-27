# Qwen retrieval and face appearance browsing

The visual retrieval model is now Qwen3-VL-Embedding-2B instead of X-CLIP. SmolVLM2 still checks actions and Whisper still transcribes speech. This is an integration of pretrained models, not a newly trained model or a claim that every action is now recognized.

## Retrieval implementation

`qwen_backend.py` uses the native Transformers Qwen3VLModel and processor, a publisher-style instruction and final non-padding-token pooling with normalized 2,048-dimensional embeddings. No remote model Python is executed. The checkpoint is pinned to `9f2f7e710d6d81056aa5c0a4f04764fec6bb7bda`. The downloaded weight file is 4,255,140,312 bytes and its SHA-256 matches the publisher: `c73fa9caeddeb3ff831d46c085a7a5708343248ca777e90f2d486964464509c1`.

Ordered sampled frames are passed with video metadata and automatic frame sampling disabled. The processor has bounded pixel and sequence budgets and uses SDPA. Relative frame clocks are approximated from the sampled window duration; original source ranges remain the authoritative result timestamps. This change retains the existing eight-frame 224px samples and the source-resolution crying-detail checks. It does not make invisible details recoverable or guarantee that opposing motions are distinguished.

`search_engine.py` caches video embeddings by frame content, window timing, checkpoint revision and embedding policy. Repeated text searches reuse these vectors. Equivalent-query rank fusion, cross-source ranking, reference similarity and source bounds remain supported. Old X-CLIP embeddings cannot be loaded as Qwen vectors. New result exports retain retrieval provenance; older results without recorded provenance are marked unspecified rather than mislabeled as Qwen.

`model_runtime.py` serializes visual inference. It moves other registered visual models to CPU before placing the requested model on CUDA, so Qwen and the larger checker do not require simultaneous GPU residency on the 8GB laptop. This trades transfer time and system RAM for lower graphics-memory demand. New instances load on CPU first. It does not change speech processing.

## Faces interface

Choose **Sources → Browse faces**, or open a recording under **Review → Faces**. **Find faces in this video** scans twice per second plus the ending, caches face thumbnails locally, and groups adjacent overlapping detections into appearances. Large scene changes break tracks. **Play** opens the associated time range. The gallery is paginated and **Remove face previews** deletes its derived images without modifying the recording.

Appearances are not identities: one person may have several entries and no names or face-recognition embeddings are inferred. Small, obscured, profile or sub-half-second appearances can be missed. A 2,000-appearance bound is explicit. The gallery uses the same hash-verified YuNet detector already used for detailed checking. There is no new face-identification model.

Local gallery files live under `data/face-previews/`. Video embeddings live under `data/retrieval-vectors/`. Both are excluded from the source package along with originals, transcripts and model weights. Private screenshots and private source identities used for development are also excluded.

## Validation and storage

104 automated tests passed, including new pooling, score validation, cache recovery, GPU residency, source binding, appearance tracking and timestamp UI tests. The live browser exercised real YuNet scanning, gallery pagination, nonzero playback seeking and tablet/phone layouts without rendering exceptions. These tests validate the workflow, not complete face coverage or person identity.

The separate real Qwen smoke run produced finite 2,048-dimensional vectors and ranked a handshake description above crying on two sampled handshake windows. This tiny test is not a replacement-model accuracy benchmark. Real-browser search evidence is recorded alongside this report after completion.

Measured local model files (decimal GB): Qwen search 4.271; Quality SmolVLM2 4.499; Fast/face/waving SmolVLM2 2.035; YuNet 0.000230; Whisper large-v3 3.091; Whisper turbo 1.622. Total distinct configured model copies: 15.517 GB. An additional 3.091 GB Whisper download-cache copy is present separately. These disk sizes are not GPU-memory requirements, and the models do not all run together. No Qwen reranker or separate language-rewriting model was added.

The earlier benchmark documents describe their historical X-CLIP-based runs and should not be read as Qwen accuracy results. Existing slap and other fine-action limitations remain unless independently re-evaluated.

The live Quality browser search used Qwen retrieval with SmolVLM2-2.2B and returned a handshake interval at 0–6 seconds on the existing handshake fixture, without rendering exceptions. It completed in about 55 seconds. This verifies real model handoff on the laptop; it is not broad comparative accuracy evidence.

The longer real-browser search across the reported crying recording and a non-crying control completed inference and JSON download. It retained only 123.833–128.958 seconds, with zero direct matches on the control: 134 interval checks, 131 face-detail views. This run took several minutes, including a concurrent Quality check. Its final automated popover-close step encountered duplicate transient elements during the download rerun; playback and responsive layout were verified separately by the face-browser test. The downloaded result, rather than a fabricated replay, supplies the inference evidence. [Sanitized crying regression](qwen-crying-search.json).

X-CLIP is no longer referenced by the active retriever. Removal of its approximately 0.790 GB cached download was requested, but automatic approval review blocked both folder deletion and a narrower attempt to delete only its weight file. The cache remains. No alternative deletion mechanism was used. That inactive cache and the duplicate Whisper cache are additional to the configured-model total above.

## Primary references

- [Qwen official implementation](https://github.com/QwenLM/Qwen3-VL-Embedding).
- [Qwen checkpoint and Apache 2.0 model license declaration](https://huggingface.co/Qwen/Qwen3-VL-Embedding-2B).
- [OpenCV YuNet documentation](https://github.com/opencv/opencv_zoo/blob/main/models/face_detection_yunet/README.md).
- [YuNet MIT license included in source](../THIRD_PARTY_YUNET_LICENSE.txt).

[Quality browser evidence](qwen-browser-quality.json) · [Face-browser evidence](face-browser-validation.json) · [Model checksums](qwen-model-provenance.json) · [Measured storage](model-storage.json)
