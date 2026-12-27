# Face grouping and clip navigation

The former default gallery listed separate appearance tracks. A cut, occlusion or loss of tracking can create another entry for the same person. The previous complete-link cosine threshold also separated views that differed in pose and lighting.

## Faces

The default People view now automatically groups the current recording, shows one preview per group and lets the viewer open every appearance for playback. Every appearance remains available as a separate detailed view. Group labels, membership moves and restoration use the existing local reversible edits database.

The default Group more angles option uses the existing SFace embeddings with a 0.42 entry threshold. For groups with multiple members, centroid support can admit a weak view only when the weakest pair is at least 0.20, the strongest is at least 0.55, the centroid meets the entry threshold and the best two pairs agree on average. Simultaneous overlapping appearances from the same recording remain excluded. Keep uncertain matches separate retains the stricter 0.50 complete-link rule. These values are local calibration choices, not established recognition accuracy.

On the current cached recording, 39 appearance tracks previously produced 20 strict groups. The default revised rule produced 14 suggested groups, with 15 appearances in the largest group. This is not evidence of 14 different people or a labeled accuracy improvement. Remaining duplicates can be combined under Fix a mistaken match; a mistaken group can be split. Unencodable appearances remain visible. If grouping cannot load, the interface preserves playable appearances and manual corrections with an explanatory message.

No face names or real identities are inferred. Private frames, paths and group edits are excluded from the source package. The existing models are reused; this change adds no model weights or runtime dependencies. Existing thumbnail and embedding caches can still grow with imported recordings.

The [official OpenCV SFace tutorial](https://docs.opencv.org/4.13.0/d0/dd4/tutorial_dnn_face.html) reports different evaluation thresholds across datasets. It does not validate this application's thresholds or current recording.

## Clip navigation

Browse this clip now provides a labeled playback-position slider, seconds on its scale and a source-clock position caption. Moving it seeks the player without changing download boundaries. Clicking a preview frame updates both the player and slider. Editing the selected range resets the slider to its new start.

The installed native video widget truncates its start/end fields to whole seconds. A small local browser control now applies the precise source-clock seek and pauses at the fractional clip end; the native widget uses a rounded-up end as a backup. The browser check verified a 1.3-second start and 2.7-second end, as well as a sub-second slider seek. This adds no dependency or model.

The five source-frame samples are collapsed under Preview frames by default, arranged in three larger columns when opened, and labeled with Go to timestamps rather than sequence numbers. They are a visual guide to the selected clip, not five independent search results. Closed previews do not decode additional frames.

## Executed checks and limits

- The application suite ran 177 tests: 175 passed and two optional protocol cases were skipped. New checks cover balanced grouping, simultaneous-face and transitive-chain safeguards, unencodable appearances, unavailable grouping, and source-relative slider seeking. Existing merge/split/reset and playback-bounds checks passed.
- Ruff correctness checks passed.
- A headless browser checked the actual local gallery's default grouping, appearance selection and detailed view. A 390-pixel layout had no horizontal page overflow. These checks are local interface validation, not a full accessibility audit.
- A synthetic video in the main app verified actual player seeking through the slider and frame buttons, synchronized slider position, collapsed previews and expanded frame controls without rendering exceptions. The face harness checked selection against the actual gallery; it did not decode that private recording again.

Lighting, profile views, similar-looking people, missed detections and cuts remain difficult. The result is an editable suggestion, not verified identity recognition. The installer is still unsigned and has not been validated on a second clean Windows computer. GitHub publication remains on hold.

[Structured results](face-timeline-polish-results.json).

## Plain-language person labels

The People view now uses Person 4 - Seen 4 times (with a middle-dot separator in the interface) and Seen once for a single appearance. Playback entries are under When they appear. Manual matching is under Fix a mistaken match, with an optional name/nickname, a destination person and Update person. The display no longer describes people as numbered groups. The header avoids presenting the number of suggested cards as a verified person count.

The existing 20 face-related tests passed after updating control labels, including name saving, membership correction and playback selection. Ruff correctness checks passed. This wording pass does not alter recognition thresholds, stored corrections, model weights or playback logic. An additional browser check was not executed: automatic approval review blocked starting its extra local test server with the reason "blocked by policy". Earlier browser results above apply to the preceding layout; this pass relies on automated face interaction checks.
