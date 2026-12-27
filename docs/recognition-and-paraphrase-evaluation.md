# Fresh recognition, wording and cross-video evaluation

These are fresh real-model tests of the current Qwen retrieval and production visual-checking pipeline, separate from automated unit/UI tests. No inference outputs were mocked. No thresholds were tuned to make this test set pass, and no competitor application was executed.

## Scope and method

Twelve existing real source recordings supplied twelve short annotated action excerpts: six UT Interaction classes and six KTH action classes, selected from the earlier held-out split. These recordings had been used in previous evaluations; they are not a new untouched test set. Each excerpt was searched with a standard description, an alternative description and an absent-action control. Production sampling used eight frames per overlapping two-second interval with one-second stride; the actual Qwen encoder, SmolVLM2 checker, support gates and interval grouping ran.

One initial gesture description specified side-to-side motion even though source review showed repeated arm waving with a substantial vertical component. That ambiguous diagnostic was excluded from the equivalent-wording totals and retained separately. A faithful replacement description was chosen after visual inspection and before its model answer was known. The replacement succeeded. This is an annotation correction, not a tuned acceptance threshold.

For context and timestamp testing, the full 40.13-second UT source `seq11` was searched for handshake, punching and absent bottle drinking. Published event annotations supplied the target times. Event/range matching used one-to-one temporal intersection-over-union at 0.3 and 0.5; an unmatched extra range counts as false even when a real target was also found.

Separately, 24 positive descriptions were ranked across the twelve-source candidate pool using each source's maximum window cosine score. Exact-source top-one and running/jogging-compatible top-one were recorded separately. This ranking test does not measure abstention or imply that cosine scores are probabilities.

## Short-excerpt results

| Action | Standard description returned a direct range | Alternate description returned a direct range | Absent-action control returned a direct range |
|---|---|---|---|
| Handshake | Yes | Yes | No |
| Hug | Yes | Yes | No |
| Kick | Yes | Yes | No |
| Point | Yes | Yes | No |
| Punch | Yes | Yes | No |
| Push | Yes | Yes | No |
| Boxing | No | No | No |
| Hand clapping | No | Yes | No |
| Hand waving | Yes | Yes | No |
| Walking | Yes | Yes | No |
| Running | Yes | No | No |
| Jogging | No | No | No |

Standard descriptions succeeded on **9/12** clips; alternative descriptions succeeded on **9/12**. All **12** absent-action controls were rejected. That is 18 returned matches across 24 present-event queries, not a general 75% product-accuracy claim. These are short excerpts rather than comprehensive whole-recording event coverage or precise onset annotations.

Wording still matters: “a person clapping their hands” failed while “someone repeatedly bringing their palms together” succeeded. “A person running” succeeded while “someone moving on foot at a running pace” failed. The latter produced a raw affirmative that the production confidence/temporal policy did not retain. Boxing was rejected by the checker for both descriptions. This disproves a claim that the model replacement solved unrestricted recognition or phrase invariance.

## Full-recording results

| Query | Annotated target | Returned ranges | At IoU 0.5 |
|---|---|---|---|
| Handshake | 18.93–22.13s | 18–23s; 28–31s | 1 correct event, 1 false range |
| Punching | 5.27–7.50s | 4–8s; 10–17s | 1 correct event, 1 false range |
| Bottle drinking, absent | None | None | No false ranges |

Both real target events were located, but **two unrelated ranges were also returned**. The same event counts held at IoU 0.3. A clean absent-action query does not erase these contextual false positives. Runtime was about 40, 30 and 30 seconds for the three queries on this machine; the short suite took about 269 seconds, including model preparation. These are local measurements, not competitor speed comparisons.

## Cross-video ranking

Qwen ranked the exact target source first for **16/24** descriptions. Allowing running/jogging as compatible actions raised that separate figure to **18/24**. Punch/push, boxing/punching and the short “waving” query were confused in some rankings. Neither score establishes broad benchmark quality with only twelve sources.

The stage distinction matters. For clapping and jogging, Qwen ranked the intended clip first for standard wording, but the visual checker rejected it. For other queries, the ranker itself confused neighboring actions. There is therefore more than one remaining failure mode.

## Consequences and next work

The previous 104 automated passing tests establish software behaviors, not visual recognition accuracy. This evaluation covers 39 primary production searches across thirteen real sources, 228 window checks and a separate 24-query ranking exercise. The earlier crying regression is additional evidence, not part of these totals. No new production behavior was changed during this evaluation.

Priorities are to improve equivalent-wording consistency, inspect checker false rejections and false acceptances, and validate source timing in longer contexts. `library.py` currently checks every ranked window, so improving the embedding model alone cannot remove checker errors. A measured candidate-selection/reranking strategy could reduce cost and false ranges, but must be checked for missed brief events. VideoPrism is a useful lighter temporal control to evaluate later; no new model was downloaded for this review.

Do not claim CueRove is more accurate than the related repositories or that a larger model download guarantees better results. [Related-project and model comparison](related-projects-research.md).

## Evidence

- [Summary](recognition-comparison-summary.json)
- [Short-excerpt query results](recognition-comparison-short.json)
- [Full-recording results](recognition-comparison-continuous.json)
- [Cross-source ranking results](recognition-comparison-ranking.json)
- [Excluded ambiguous wording diagnostic](recognition-comparison-annotation.json)
- [Model-download size breakdown](related-model-sizes.json)

The source media remain outside the repository. Dataset attribution and prior access/usage notes are in the existing [KTH benchmark report](action-benchmark.md) and [UT source review](video-expansion.md). Local execution scripts and raw research snapshots remain under the research workspace.
