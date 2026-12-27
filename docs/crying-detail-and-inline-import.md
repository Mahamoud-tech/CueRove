# Crying detail check and inline video import

The reported end-of-recording crying miss now returns one possible-match range: 123.833–128.958 seconds (about 2:03.8–2:09.0). This is a development regression on the user-provided recording, not a general crying accuracy benchmark.

## Changes

“Search in” is now **Videos to search**, with help explaining that it selects the search scope. A nearby **+ Add video** popover imports, prepares and selects new videos without leaving Find moments. Existing selections are preserved, including previously excluded sources. Existing upload and library limits remain enforced. Redundant empty-result notices are suppressed.

Bare crying and sobbing queries are normalized grammatically, including uppercase CRYING → a person crying. These queries receive a source-resolution face-detail pass: YuNet locates faces, consecutive detections form short tracks, and the pinned SmolVLM2-500M checker evaluates ordered face views with surrounding context. This retains detail lost in small whole-frame samples. Qualified or negated descriptions keep the general checker; there is no forced acceptance based on a keyword or timestamp.

Face checks require a strict affirmative and an internal Yes/No preference of at least 0.6. This preference is not a calibrated probability of correctness. An initial full search exposed a talking-face false candidate around 39–41 seconds; the preference gate rejected it while retaining the ending. Inspected rejected faces do not fall back to a contradictory whole-frame acceptance. Exports record the view type, source time bounds and checker evidence.

Source identities are verified before detail sampling. Temporary source files are removed when the search context closes; face crops are not persisted. A model-resource generation reset releases obsolete cached model objects while preserving session uploads. It does not restart the server.

## Executed validation

- 97 automated tests passed; Ruff undefined-name/import checks passed.
- A real-browser, real-model search used the reported recording plus an added non-crying control video. It returned only 123.833–128.958 seconds for CRYING and zero crying matches on the control. There were 134 interval checks, including 131 face-detail checks.
- The browser exercised inline upload, automatic preparation and selection, preservation of the original selection, and details export. No rendering exceptions occurred; the original source was unchanged.
- Tablet 768px and phone 390px layouts had no horizontal overflow and retained a usable Add video control.
- A separate UI-only replay of that completed real result verified an actually decoded video frame and seeking to 126.4 seconds. This playback check performed no new inference.
- Eight paired CPU FP32 / GPU BF16 face-view decisions agreed (two positive, six negative). These reuse faces from the development recording and are not eight independent video cases.
- The earlier body-action recorded-response replay was unchanged: at IoU 0.3, 19 true events and 23 false ranges across development and held-out splits. This was a replay, not fresh inference or evidence of improved general action accuracy.

[Sanitized browser evidence](crying-inline-browser.json) · [Playback evidence](crying-inline-playback.json)

## Models and limits

Face localization uses the OpenCV YuNet 2026 dynamic ONNX artifact, 229,738 bytes, SHA-256 `ebafce4e3c118d6554634be5c27ab333b4c047a9a8c3faf1d7cf93101c22f0f0`. The download is size-bounded, hash-verified and atomically installed. The artifact is excluded from source distribution. Its MIT license is included in [THIRD_PARTY_YUNET_LICENSE.txt](../THIRD_PARTY_YUNET_LICENSE.txt). See the [publisher documentation](https://github.com/opencv/opencv_zoo/blob/main/models/face_detection_yunet/README.md) and [license](https://github.com/opencv/opencv_zoo/blob/main/models/face_detection_yunet/LICENSE).

The face checker is HuggingFaceTB/SmolVLM2-500M-Video-Instruct, revision `4cde9d208e19519c36917aa170fffc7e381aa0ad`. These are pretrained models, not newly trained project models. The face branch applies to supported unqualified crying/sobbing descriptions. Brief, hidden or very small faces can still be missed. Other action-recognition limitations, including unconfirmed slap classification, remain. Private recordings, source hashes, filenames and screenshots are excluded from this report and the source bundle.
