# VidXP comparison and CueRove pipeline diagnosis

## Scope

VidXP was inspected at commit `3acd301a75dd5e17da4c8b1fd83a945a6f78f649`. All 176 Python production files (43,700 lines) were retrieved and indexed locally. Detailed review followed the model specifications/loading, shared visual stream, action and scene indexing/search, speech retrieval, actor models, query-provider configuration and evaluation records. This does not claim a line-by-line review of every frontend, test or deployment file, or an executed full VidXP installation. Third-party source snapshots remain outside CueRove's distributable package.

CueRove's corresponding sampler, Qwen backend, checker, library grouping, language rules, runtime and stored evaluations were inspected. Fresh checker probes reproduced specific failures without changing models or production acceptance rules. No additional model weights were downloaded and no production behavior changed in this audit.

## Why the storage comparison looks bad

The previously reported 6.38GB is VidXP's collection of configured search-model downloads, not a single model and not a measured accuracy advantage. [Its pinned capability catalog](https://github.com/grayhatdevelopers/vidxp/blob/3acd301a75dd5e17da4c8b1fd83a945a6f78f649/desktop/capability-catalog.json).

| Role | VidXP | CueRove current configured files |
|---|---|---|
| Visual search | SigLIP2 scenes, about 1.54GB; VideoPrism actions, about 0.99GB | Qwen video/text retrieval, about 4.27GB |
| Additional visual yes/no checkers | No SmolVLM-style mandatory gate in the ordinary action-search path inspected | SmolVLM2 2.2B, about 4.50GB; 500M, about 2.03GB |
| Speech | Whisper turbo plus Qwen3 text embeddings, about 2.83GB combined | Both Whisper large-v3 and turbo alternatives, about 4.71GB combined |
| Sound events | FineLAP and tokenizer, about 0.98GB | No corresponding provider |
| Faces | YuNet plus SFace recognition, about 0.039GB | YuNet location detector, about 0.00023GB |
| Configured model total | About 6.38GB | About 15.52GB |

CueRove also has about 3.09GB of duplicate Whisper cache and 0.79GB of inactive X-CLIP cache, bringing these listed copies to about 19.40GB. The files are alternatives/caches, not all simultaneous inference. The two SmolVLM checker downloads alone account for about 6.53GB. Model count and byte size do not measure accuracy.

VidXP's model-only figure also excludes its desktop runtime and an optional external Ollama language model used for structured question planning/answer synthesis. The [settings](https://github.com/grayhatdevelopers/vidxp/blob/3acd301a75dd5e17da4c8b1fd83a945a6f78f649/src/vidxp/settings.py) leave that provider unconfigured by default; when configured, its default model name is `qwen3.5:4b-q4_K_M`. Its additional model storage is not in the capability catalog. This qualification does not erase CueRove's excess model footprint.

## Concrete CueRove failures

### 1. The retriever upgrade inherited a lossy old sampler

[search_engine.py](../search_engine.py) still creates eight 224×224 center crops per interval. Qwen therefore receives frames whose side content has already been discarded, rather than the original frame geometry. Higher downstream resolution cannot reconstruct those missing pixels. The reported wide source is 1504×832: the center-square policy retains roughly 55% of its area and discards roughly 45%. KTH 160×120 clips retain 75% of their area. This can remove edge objects, body parts and context; it is not established as the cause of every miss.

VidXP's [shared visual stream](https://github.com/grayhatdevelopers/vidxp/blob/3acd301a75dd5e17da4c8b1fd83a945a6f78f649/src/vidxp/capabilities/visual.py) converts source BGR to RGB and passes source frames to each model's native processor. Its checked VideoPrism processor configuration resizes to 288×288. Preprocessing should be evaluated per model rather than assuming that changing weights fixes the existing representation.

### 2. Retrieval and acceptance are different stages

[library.py](../library.py) obtains Qwen rankings, then sorts every candidate back into source-time order and asks SmolVLM about every window. There is no Qwen candidate cutoff that determines acceptance. Qwen scores order results but do not rescue a valid interval rejected by the checker. This both costs repeated inference and allows wrong checker answers from poorly relevant windows to become direct results.

VidXP's [action operations](https://github.com/grayhatdevelopers/vidxp/blob/3acd301a75dd5e17da4c8b1fd83a945a6f78f649/src/vidxp/capabilities/action/operations.py) encode a query and call shared embedding search. That [search path](https://github.com/grayhatdevelopers/vidxp/blob/3acd301a75dd5e17da4c8b1fd83a945a6f78f649/src/vidxp/capabilities/search.py) returns top-ranked stored intervals and treats scores as ordering values. It does not apply CueRove's per-window yes/no rejection. More returned candidates must not be confused with fewer false matches or proven event detection.

### 3. Our internal answer preference is not calibrated correctness

Fresh probes with the same pinned Quality checker reproduced:

| Source and request | Raw checker behavior | Production consequence |
|---|---|---|
| Running: “a person running” | Yes, internal support about 0.881 | Retained |
| Same frames: “someone moving on foot at a running pace” | Yes, about 0.651 | Removed below the 0.7 seed requirement |
| Jogging: “a person jogging” | One Yes about 0.798; neighbour about 0.531 | Removed as an insufficiently supported isolated seed |
| Hugging region queried as handshake | Wrong Yes about 0.881 and neighbour about 0.679 | Neighbouring responses support a false returned range |

These values are preferences between answer tokens, not 88%, 65% or 80% correctness probabilities. Overlapping-window agreement is correlated evidence: the same misunderstanding can repeat. The 0.6/0.7/0.9 rules were useful conservative engineering controls, but are not a generally validated action detector. Increasing a threshold alone can worsen real misses; decreasing it can add false results.

### 4. Some misses originate in the model answer itself

The clapping example received No for all four windows under “a person clapping their hands” (support about 0.18–0.32). The same frames received Yes under “someone repeatedly bringing their palms together” (about 0.68–0.78). This failure precedes the final grouping gate. Better semantics, temporal evidence and repeatable evaluation are needed; a string rewrite or slider is not a demonstrated universal repair.

[query_language.py](../query_language.py) still contains a small rule set rather than a general meaning-preserving planner. Cropping, query interpretation, ranking, checking and temporal grouping are separate failure sources. The earlier test showed both ranker confusions and checker rejections, so it would also be wrong to blame only SmolVLM.

### 5. Passing software tests did not validate broad recognition

The prior 104 unit/UI tests verify implementation behaviors. The broader actual-video tests found 9/12 standard and 9/12 alternate queries, and two extra false ranges in a continuous source. The model switch was an incomplete recognition upgrade because it did not resolve the sampler and checker assumptions. [Full evaluation](recognition-and-paraphrase-evaluation.md).

## What VideoPrism actually does

VideoPrism is Google's video encoder family. The LvT variant includes text and video encoders whose embeddings can be compared. It is designed to represent visual content and motion; it does not itself provide the library, exact action boundaries, a truth guarantee, face identities or speech recognition. [Author model documentation](https://huggingface.co/google/videoprism-lvt-base-f16r288).

The exact native-Transformers revision used by VidXP is `fb6de9f0eb7bc285be86bdca1cf7daa3e3ef51ff`. Metadata confirms a 990,753,256-byte weight file with SHA-256 `7d64ac2364d3473c0dd9fde35fb09e3cfb3b43153c3e9af79d7e49f1c8387cf5`; the selected snapshot files total 993,993,146 bytes. Its configuration uses 16 frames, 288×288 inputs and temporal-attention layers. The ordinary default repository branch currently contains the original JAX NPZ format, so a future native integration must pin the intended conversion rather than assume `main` has the same files.

VidXP's [action indexer](https://github.com/grayhatdevelopers/vidxp/blob/3acd301a75dd5e17da4c8b1fd83a945a6f78f649/src/vidxp/capabilities/action/indexing.py) groups 16 samples at the [default 2fps](https://github.com/grayhatdevelopers/vidxp/blob/3acd301a75dd5e17da4c8b1fd83a945a6f78f649/src/vidxp/capabilities/action/config.py) into nominal eight-second, non-overlapping cells. Partial final groups are padded for inference while records retain observed bounds. This has a different timestamp/short-action tradeoff from CueRove's overlapping two-second windows. Copying it would not automatically produce precise slap or crying boundaries.

VidXP's own [model research](https://github.com/grayhatdevelopers/vidxp/blob/3acd301a75dd5e17da4c8b1fd83a945a6f78f649/docs/benchmarking/model_selection.md) also proposes evaluating Qwen3-VL-Embedding-2B against its VideoPrism incumbent. It does not establish that VideoPrism beats Qwen on CueRove's footage.

## Recommendation

VideoPrism is worth implementing as an isolated comparison provider. Do not stack it unconditionally on top of the current models or replace the default based on storage alone. First test source-preserving sampling and native preprocessing; compare Qwen and VideoPrism on identical annotated recordings and query variations; measure missed events, extra false ranges, boundary overlap, latency and memory. Include absent events and held-out clips beyond the already inspected regression examples.

Then redesign candidate verification: retrieve a bounded high-recall set, inspect original-detail evidence, keep uncertainty visible, and validate any acceptance policy across event types. Raising/lowering a raw yes/no preference or treating top-ranked neighbours as confirmed would be inadequate. Simplify to a default model per role and make additional profiles lazy/optional after measuring their value. Cleaning inactive/duplicate files reduces storage but does not repair recognition.

No production rewrite, model deletion or VideoPrism weight download was performed in this audit. The deliverables are the pinned source review, confirmed failure diagnostics and a concrete comparison plan.

## Evidence

[Checker probes](pipeline-audit-checker.json) · [Crop geometry](pipeline-audit-crops.json) · [Audit provenance and VideoPrism metadata](pipeline-audit-summary.json).
