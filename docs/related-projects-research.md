> For the active comparison and new direct provider test, see [CueRove versus VidXP](vidxp-comparison-current.md). Model counts and recommendations below describe earlier versions.

> Historical baseline: see [current expansion and limitations](lean-expansion.md) for the active model stack and added features.

# Related video-search projects and model choices

This review inspected public GitHub READMEs, implementation/configuration files, model artifact metadata, and evaluation reports. The other applications were not installed or benchmarked against CueRove. Feature comparisons describe inspected implementations or project documentation; they do not establish a recognition-accuracy ranking. Original third-party source snapshots remain in the local research workspace rather than the distributable source bundle.

## Similar projects do exist

The category is semantic video search / video moment retrieval. Combining video search, speech search and faces is not unique to CueRove. There is room for a focused product and a well-executed internship project, but it should not be promoted as the first implementation of the idea.

| Project | Inspected design and differences | Approximate model artifacts |
|---|---|---:|
| [VidXP](https://github.com/grayhatdevelopers/vidxp) | Desktop/browser/CLI/API interfaces, scene and action search, semantic speech search, sound-event search and recurring-face groups. Broader documented capabilities than CueRove. | **6.38 GB** across the published capability catalog; runtime extra |
| [Fennec Search](https://github.com/JasonMakes801/fennec-search) | CLIP visual embeddings, Whisper, transcript embeddings and face recognition, with a Vue interface and Postgres/pgvector services. Person matching and semantic transcript search differ from CueRove's appearance-only gallery and exact recognized-word speech search. | **About 1.13 GB downloaded model artifacts**, including a compressed face archive; installed size is larger |
| [SIFT-Video](https://github.com/sourav4243/sift-video) | MobileCLIP2 ONNX image/text encoders, Whisper small.en, C++ ingestion, Rust queries and Qdrant. Combines visual and speech-derived retrieval. Its documented upload limit is 1GB, compared with CueRove's 200MB. | **About 1.49 GB** model artifacts; containers and runtime extra |
| [semantic-video-search](https://github.com/David-Ykz/semantic-video-search) | A smaller local CLIP-based command-line tool with adaptive thresholds and scene ranges. Narrower functionality than CueRove's speech, appearance browsing, action verification and feedback workflow. | **About 0.61 GB** for one OpenCLIP checkpoint, plus tokenizer/runtime |

CueRove currently has approximately **15.52 GB** of configured model copies, including both speech alternatives and both checker sizes. Inactive and duplicate caches are additional. Comparisons use decimal GB and exclude video files and indexes. Different model formats, optional capabilities and compressed downloads prevent treating these figures as exact installed-application comparisons or RAM/VRAM requirements.

## How the sizes were established

VidXP publishes byte counts in its [capability catalog](https://github.com/grayhatdevelopers/vidxp/blob/main/desktop/capability-catalog.json). The listed artifacts sum to 6,383,295,926 bytes: speech components about 2.83GB, sound about 0.98GB, scene about 1.54GB, action about 0.99GB and face detection/recognition about 0.039GB. Its README separately estimates a complete desktop setup including the runtime at roughly 9GiB, which is not the same unit or scope as model-only decimal GB.

Fennec's [CLIP loader](https://github.com/JasonMakes801/fennec-search/blob/main/ingest/clip_embed.py), [Whisper loader](https://github.com/JasonMakes801/fennec-search/blob/main/ingest/whisper_transcribe.py) and [face loader](https://github.com/JasonMakes801/fennec-search/blob/main/ingest/face_detect.py) identify the model variants. The estimate combines one 605,143,316-byte OpenCLIP checkpoint, a roughly 148MB Whisper base equivalent, a 90,868,376-byte MiniLM checkpoint and the official 288,621,354-byte buffalo_l archive. The repository's README gives inconsistent broad disk estimates, so these component counts are more useful than its overall setup number. [CLIP files](https://huggingface.co/laion/CLIP-ViT-B-32-laion2B-s34B-b79K/tree/main), [MiniLM files](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/tree/main), [official face-package release](https://github.com/deepinsight/insightface/releases/tag/v0.7). This is an approximate download estimate, not a measured installation.

SIFT's [embedding Dockerfile](https://github.com/sourav4243/sift-video/blob/main/services/embedding/Dockerfile) selects the ONNX visual encoder; its [query code](https://github.com/sourav4243/sift-video/blob/main/services/query_engine/src/db.rs) selects the corresponding text encoder. Those four ONNX/data files total 998,941,490 bytes. The [ingestion Dockerfile](https://github.com/sourav4243/sift-video/blob/main/services/ingestion/Dockerfile) selects the 487,614,201-byte Whisper small.en GGML file. Combined: 1,486,555,691 bytes, excluding tokenizers. [ONNX artifacts](https://huggingface.co/RuteNL/MobileCLIP2-S3-OpenCLIP-ONNX/tree/main), [Whisper artifacts](https://huggingface.co/ggerganov/whisper.cpp/tree/main).

For the simple CLI, its README specifies ViT-B-32 LAION2B weights. The 0.61GB number counts one compatible checkpoint, not every alternative serialization stored in the publisher's repository.

## Other model options worth understanding

| Model | Approximate artifact size | Appropriate comparison |
|---|---:|---|
| Qwen3-VL-Embedding-2B | 4.27GB current local files | Existing CueRove video/text retriever; broad multimodal matching |
| VideoPrism LvT base | 0.994GB selected snapshot | Video/text temporal retrieval control; used by VidXP's action capability |
| SigLIP2 base 224 | 1.539GB checkpoint | Image/text scene retrieval; used by VidXP's scene capability |
| MobileCLIP2-S3 ONNX | 0.999GB visual + text graphs/data | Lighter image/text candidate path; used by SIFT |
| OpenCLIP ViT-B/32 | 0.605GB checkpoint | Small image/text retrieval baseline |

VideoPrism's author documentation describes video embeddings and a video/text encoder variant; SigLIP2 and MobileCLIP are image/text models rather than proof of action completion. These distinctions matter more than file size alone. [VideoPrism model card](https://huggingface.co/google/videoprism-lvt-base-f16r288), [SigLIP2 model card](https://huggingface.co/google/siglip2-base-patch16-224), [MobileCLIP2 author model card](https://huggingface.co/apple/MobileCLIP2-S3).

## Is CueRove better?

Its documented strengths include local source-bound checking, explicit uncertain/related results, editable timestamps, feedback and clip export. It is functionally broader than a small visual-only CLI. VidXP has a broader published product surface, while the lighter systems have a smaller model footprint. None of that proves comparative accuracy, speed or reliability: a shared corpus, query set, settings and evaluator would be required. No competitor inference was run in this review.

VidXP's [evaluation report](https://github.com/grayhatdevelopers/vidxp/blob/main/docs/benchmarking/results.md) separates large legacy benchmarks from tiny current-provider smoke runs. Its legacy DiDeMo score must not be compared directly with CueRove's short action tests, and the current-provider smoke results are not a full accuracy estimate. [PastVideo](https://github.com/pastvideo/PastVideo) is another related native-desktop project; its [historical evaluation report](https://github.com/pastvideo/PastVideo/blob/main/REPORT.md) evaluates synthetic color/motion fixtures with a histogram baseline, which does not establish natural-language action accuracy for its current product.

The practical recommendation is to keep the current Qwen baseline while separating retrieval failures from checker rejection and timestamp failures. VideoPrism is a sensible lighter temporal comparison to evaluate later; it has not been downloaded or tested here. A narrower beta positioned around finding, reviewing and exporting editing moments is defensible. A claim of unique invention or superiority is not supported.

Fresh CueRove recognition findings are recorded separately in [the evaluation report](recognition-and-paraphrase-evaluation.md).

A subsequent [backend pipeline audit](vidxp-pipeline-audit.md) traced the pinned VidXP implementation and reproduced specific CueRove checker failures. It also clarifies the optional query-model/runtime exclusions from the model-only storage figure.
