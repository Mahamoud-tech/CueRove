# Understanding different descriptions of the same event

Research review for CueRove. This document proposes changes; it does not report them as implemented or measured improvements.

## Current implementation

Inspection of `query_language.py`, `search_engine.py` and `library.py` confirms that CueRove already uses video/text embeddings, bounded equivalent descriptions, and a second visual checker. However, its automatic language normalization and expansion are handwritten rules. They cover selected phrases rather than unrestricted user language. The recent crying detail path is deliberately narrow. These limitations explain why adding synonyms alone would not provide a general solution.

## Findings from primary sources

1. **Video query paraphrasing with validation.** Wu et al., *Multimodal LLM-based Query Paraphrasing for Video Search*, revised August 2025, explicitly examine sensitivity to wording, unfamiliar expressions, and complex constraints. Their method creates alternative queries, checks consistency with the original, and combines retrieval results. Their TRECVid experiments support this approach in their setting; they do not establish gains for CueRove. The paper also explores generated images, which are not necessary for the first CueRove experiment. [Paper and full text](https://arxiv.org/html/2407.12341v2).

2. **Search by meaning is an existing product pattern.** TwelveLabs documents natural-language search over visual events, audio and speech, and separate lexical/semantic spoken-word modes. This provides a useful product comparison, not an independent accuracy assessment or a recommendation to replace CueRove with a hosted service. [Search guide](https://docs.twelvelabs.io/docs/guides/search), [query types](https://docs.twelvelabs.io/docs/guides/search/search-with-text-and-image-queries).

3. **Retrieve broadly, rerank carefully.** Sentence Transformers documents fast candidate retrieval followed by a slower joint relevance assessment. Its text-search examples are architectural guidance; their text cross-encoders should not be assumed to understand raw video. CueRove's second stage needs a video-capable checker. [Retrieve and rerank](https://www.sbert.net/examples/sentence_transformer/applications/retrieve_rerank/README.html).

4. **Combine ranked lists without adding incompatible scores.** Elastic recommends reciprocal rank fusion for combining lexical and vector result lists. Applying rank fusion to several paraphrase or caption retrieval lists is a proposed CueRove experiment, not a guaranteed improvement. Multiple near-duplicate paraphrases should not receive unlimited voting power. [Hybrid search documentation](https://www.elastic.co/docs/solutions/search/hybrid-search).

5. **Language and visual evidence are separate limitations.** The published X-CLIP checkpoint description specifies eight frames and 224-pixel inputs, with center cropping in validation. Richer wording cannot restore a detail absent from those samples. This supports evaluating native-resolution detail crops and temporal sampling alongside query interpretation. [Checkpoint documentation](https://huggingface.co/microsoft/xclip-base-patch32).

6. **Test temporal contrasts, not only related nouns.** TemporalBench evaluates fine temporal distinctions including order, frequency and motion magnitude. Its findings motivate tests for picking up versus putting down, entering versus leaving, and attempted versus completed actions. It does not measure CueRove's accuracy. [Paper](https://arxiv.org/abs/2410.10818), [evaluation code](https://github.com/mu-cai/TemporalBench).

## Recommended CueRove design

Preserve the original request. Extract actor, action, object, recipient, direction, negation and event order into a validated plan. A compact instruction model could propose a few faithful paraphrases; deterministic checks and, where necessary, an entailment check should reject rewrites that change constraints. Cache valid plans. If interpretation fails, retain the original rather than silently weakening it.

Keep equivalent wording separate from related evidence. “Puts the bottle on the table” and “sets the bottle down on the table” can describe the same event. “Holds a bottle” is related but does not establish putting it down. “Wipes eyes” can nominate a crying candidate but is not sufficient evidence that crying happened. This separation must apply across all actions.

Retrieve candidates using the original and validated alternatives, deduplicate overlapping intervals, and compare bounded rank fusion with the current combination method. Optionally add timestamped factual captions as a second retrieval path. Caption search can expose useful language but must not become the only path: captions can omit or invent events.

Check shortlisted candidates against the original constraints using ordered frames and sufficient local detail. Choose face, hand/object or wider-scene views according to the evidence needed. Caption claims and audio cues can guide inspection; they should not automatically establish a visible action. Avoid whole-library expensive verification unless measurements justify the cost.

Display the interpretation unobtrusively and let users edit it. Separate matches supported by the original request, uncertain candidates and genuinely related events. A similarity score or internal Yes/No preference must not be presented as a calibrated probability.

## Implementation order and acceptance experiment

First create a fixed evaluation set, then add the general query planner and candidate fusion, then improve detail routing and temporal checking where misses remain. Compare: original-only baseline; current rules; validated model paraphrases; paraphrases plus reranking; optional caption retrieval. Keep model and sampling settings fixed when isolating language changes.

Use a proposed starting set of 30–50 event types with several natural descriptions each. Annotate actual time ranges and hard negative clips. Hold out both recordings and paraphrase wording from development. Include object swaps, negation, reversed directions and event order. Measure correct-event retrieval, false matches, timestamp overlap, agreement across equivalent queries, latency and memory. Separately record whether failure came from interpretation, candidate retrieval, missing visual samples or final verification. These are planned tests, not completed results.

A better retrieval or checker model remains an option if these controlled tests expose an underlying capability ceiling. Benchmark a replacement on local hardware before accepting its resource cost. Training a new foundation model is not required to test this architecture; no approach guarantees understanding of every description or invisible detail.

## Additional model and implementation review

The follow-up reviewed official repositories, model cards, sampling examples, video-specific benchmark tables and author model releases. The local GPU was checked directly: RTX 4060 Laptop, 8,188 MiB VRAM. No new models were downloaded or benchmarked during this research.

**First replacement candidate to evaluate: Qwen3-VL-Embedding-2B.** Its official implementation accepts video files or ordered frame sequences, task instructions and bounded frame/pixel budgets. It directly targets multimodal retrieval rather than merely producing conversational answers. This makes it a practical candidate for a controlled comparison with X-CLIP, not a proven local winner. Use short overlapping intervals, conservative pixel budgets and batch size one initially. Sequential loading may be necessary; local memory fit and latency are unverified. [Official implementation](https://github.com/QwenLM/Qwen3-VL-Embedding), [model card](https://huggingface.co/Qwen/Qwen3-VL-Embedding-2B).

**Do not assume adding its reranker improves video search.** The official repository's reranking comparison lists video retrieval averages of 53.6 for the 2B embedding baseline and 53.2 for the 2B reranker. These are benchmark scores, not correctness probabilities or CueRove results. The overall multimodal average increases while the video subset does not. Test the reranker separately before adopting it. The documentation's default video sampling is 1 fps, so copying defaults could still miss brief events. [Implementation and comparison tables](https://github.com/QwenLM/Qwen3-VL-Embedding/blob/main/README.md).

**Alternative baseline: InternVideo2-1B-s2.** Its official documentation supports both similarity retrieval and video-text matching, with English-language text support. It is worth comparing if Qwen is too slow or fails local temporal tests; parameter count alone does not establish memory use or quality. [Author implementation](https://github.com/OpenGVLab/InternVideo/blob/main/InternVideo2/multi_modality/README.md).

**Most directly relevant nuanced-retrieval research: TARA.** The latest paper, *Adapting MLLMs for Nuanced Video Retrieval*, explicitly targets temporal opposites, negation and multimodal edits with carefully selected hard negatives. The released model uses Tarsier2-7B. It is therefore a valuable evaluation/training reference, but not my first unquantized deployment choice on this 8GB GPU. Its reported benchmark gains cannot be transferred to CueRove without measurement. [Latest paper](https://arxiv.org/html/2512.13511v4), [released model](https://huggingface.co/bpiyush/TARA).

**Decision:** retain the general validated-paraphrase and source-verification architecture. Evaluate Qwen3-VL-Embedding-2B first against the existing retriever on held-out recordings and wording, using TARA-style opposite-action and negation controls. Keep the current path until improved recall, false-match rate, latency and memory are demonstrated. No universal best model or hardware-fit guarantee is claimed.

## Implementation follow-up

Qwen retrieval integration and face appearance browsing have since been implemented. The general model-driven paraphrase planner remains a proposal. See [migration validation](qwen-and-face-browser.md) for executed checks and limitations.
