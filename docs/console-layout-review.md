# CueRove graphite console

The selected direction is B: graphite surfaces, cyan accents, sans-serif typography, a horizontal navigation header, a full-width search area, the player on the left and a compact result list on the right. Clicking a result updates the adjacent player rather than opening a separate screen. Source management and a separate Review page remain accessible from the header. No GitHub changes were made.

The implementation retains real model inference, reference-image search, separate result categories, speech setup, transcript seeking, editable feedback, refinement and source clip/JSON/SRT exports. The prototype's decorative example waveform was not added as a fake live audio display. Screenshots use existing test media; the white square is the fixture, not a missing thumbnail.

## Validation

- All 48 automated tests passed after the layout change, including source identity, feedback, speech and navigation behaviors.
- The UI regression now checks that More like this can change result groups after inline review without a Streamlit widget-state error. A pending selection is applied before the results widget is constructed on the next run.
- Speech UI tests isolate their feedback database and explicitly check for rendering exceptions after search.
- The real-model browser visual workflow passed indexing, search, inline selection, refinement, moment similarity, reference image, JSON download and related search.
- The browser speech workflow passed playback, MP4 download, feedback saving, transcript seeking and navigation persistence. Tablet and phone checks found no horizontal page overflow.
- A three-source session confirmed near/distant microphone results and preservation of language and source selections. This small fixture does not establish broad recognition accuracy.

No new model-accuracy or security claims are made. Previously documented upstream dependency advisories remain. Backend model revisions and inference algorithms were not changed for this redesign. The application is still a local prototype, and GitHub remains untouched until upload is requested again.
