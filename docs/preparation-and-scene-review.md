# Preparation wording and scene-aware visual checks

## Preparation language

“Index library” is now **Prepare videos**, “Index settings” is **Preparation settings**, and the unprepared card says **Uploaded · Ready to prepare**. A visible message tells the user to click Prepare videos; after preparation, the card says **Ready to search**. The placeholder no longer says “not indexed.” The import guidance uses Prepare rather than Index.

The running browser passed upload, the pending instruction, preparation, the ready state and navigation to search. This wording explains an application step rather than implying that an uploaded file is broken. Speech still has its own Prepare speech step.

## Reported visual miss

The user reported a missed visible crying moment near 2:04 and confirmed the query was **crying**. The most recent prepared cache contains overlapping sections covering that time. Initial checks of the usual three samples rejected “crying”/“a woman crying” while accepting “a woman talking.” Focused views within the later shot accepted crying.

The underlying issue in this example was coverage: the standard triplet mixed different shots. The recognizer and its strict affirmative parser were not changed to treat talking as crying, and no query-specific rule was added.

## Implemented change

The checker still tries its original three ordered frames first. If that check is negative and strong changes in sampled color histograms suggest a shot transition, it can retry triplets contained within the longer detected spans. Spans with fewer than three sampled frames are not retried. Each retry uses the same query and still requires an unqualified affirmative model response. A positive retry records its sampled indices in the exported check explanation.

The cached checker has a strategy revision so the app can load the updated implementation without deliberately restarting the service and losing the user's session uploads. Existing search results do not update themselves; rerun the query. Existing prepared video samples can be reused.

## Verification

- Four scene-view regressions were added; the complete automated suite has **57 passing tests**.
- Seven real-model checks passed on the current upload's cached samples: the late crying interval, the short query “crying,” the preceding mixed-shot interval, an outside-only non-crying control, and three absent actions involving a bottle, plates and a bicycle.
- The earlier 15-case visual development check retained **2 true positives, 12 true negatives, 0 false positives and 1 false negative**. That known missed pose remains unresolved.
- A complete library-search run over all 42 prepared windows with the exact query “crying” returned a direct range covering the reported 124-second moment: **123.00–128.96 seconds**.

The full search used the real X-CLIP retrieval model, the revised visual checker and the application retrieval/grouping code. It ran from existing cached samples, not a new upload or a browser recreation of the user's active session. The coarse grouped range is not an exact onset annotation; source-based Refine timestamps can be requested in the interface while the original upload is available.

## Limits

The color-change rule is a heuristic, not a certified shot detector. Lighting changes, pans and subtle edits need wider evaluation. More views can increase processing time and may introduce errors on unseen material. This small development set is not a held-out accuracy benchmark. Brief events, short shots, sampling and center crops can still hide relevant details, and the model remains fallible.

For visible crying, use **Visual** mode. **Speech** currently matches recognized spoken words; it does not detect crying or other general sounds. Private original media and cached frame sheets are not included in the prepared source bundle. GitHub is untouched.
