# Brief-action miss and result display correction

## Report and inspected evidence

The user uploaded another recording and reported a face slap at approximately 42–43 seconds. Queries `slaps` and `slaps someone` did not find it; unrelated footage appeared among candidates. The new prepared cache contains 38 overlapping windows. Inspection of cached frames around the reported time shows a hand moving toward/across the other person's face. These sparse samples do not establish the precise contact frame or exact event onset.

## Real-model investigation

Sixteen checks used the existing pinned SmolVLM2 checker: four descriptions across the 39–45 and 42–48 second windows and two unrelated control windows. The descriptions were the user's two phrases, `a person slapping another person in the face`, and `a person hitting another person in the face with an open hand`. All were rejected, including the reported action windows.

Six additional probes tested a focused three-frame view or all eight saved frames in the 39–45 second window and an unrelated control. They were also rejected. Thus more complete wording and these alternate cached-frame views did not resolve this example. The tests do not isolate sampling, spatial crops and model capability as independent causes. A fresh dense scan of the original upload was not performed; the diagnostic used existing prepared samples.

**The slap recognition miss remains unresolved.** No keyword exception, forced acceptance, threshold bypass or alternate checker strategy was shipped. The previous scene-cut retry is retained and is not claimed to solve fast hand-to-face actions.

## Implemented result-display correction

- A visual description search now stays on its main result view when there are no accepted actions; it no longer automatically opens the top similarity candidates.
- The main tab is `Possible matches`, with a visible explanation that the automatic frame check still needs human review.
- `Other candidates` remains an explicitly selected similarity view. Checked searches explain that these clips did not pass the action check; unchecked searches say action checking was not performed.
- An empty checked action result warns that a brief action may have been missed. It does not claim the event is absent from the source.

## Validation and next work

All **57 automated tests passed**. The existing UI workflow test now also exercises an absent query, verifies the empty main view, ensures no candidate review button is automatically shown, and explicitly opens the separate candidate view to verify its explanation. Inference is mocked in this UI test; the 22 real-model probes above are separate evidence.

A useful next recognition experiment is a dense, full-frame short-action evaluation on original source clips and a comparison against a stronger temporal checker. That work must measure both missed actions and false positives, with controls beyond this development clip; neither experiment nor any new model download is claimed here. Private frames, media hashes and source filenames are excluded from the shareable record. GitHub remains untouched.
