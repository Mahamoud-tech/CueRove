# Evaluation and limitations

Application checks cover identities, caches, navigation, queries, API boundaries and export. UI tests generally mock inference. Real-model smoke runs and labeled retrieval evaluations are separate evidence. Passing application checks is not an accuracy benchmark.

## Evidence

- [Rename validation](cuerove-rename.md)
- [VideoPrism retrieval repair](videoprism-repair.md)
- [Labeled action benchmark](action-benchmark.md)
- [Continuous-video compatibility and recognition](video-expansion.md)
- [Speech review](recognition-fix.md)
- [Optional Explore/OCR checks](workflow-additions.md)

Reports describe specific checkpoints and datasets. Do not count overlapping samples as independent evidence or call a tuned development set an unseen benchmark.

## Known limits

- Brief actions can fall between samples; opposite/similar motions can be confused.
- Plausible suggestions can be unrelated. Ranking scores are not proof or probabilities.
- Speech and timing errors occur with noise, distance, clipping and language variation.
- Meaning search targets English transcript paraphrases. Non-English accuracy lacks broad evaluation.
- Face grouping can split a person into duplicates or group appearances incorrectly.
- OCR can misread text. Optional Explore action-description tests failed.
- Feedback records review rather than automatically retraining a model.

Before public launch, expand permissioned held-out footage, absent-event queries and measured retrieval/interval quality on documented hardware. [Release checklist](roadmap.md).
