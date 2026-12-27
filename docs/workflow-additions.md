# Preview, conditions, face corrections, editor export and screen text

These additions preserve CueRove's existing search/player layout. They do not establish general recognition accuracy. Explore remains experimental after two action-description failures described below. GitHub upload remains on hold.

## Clickable preview strips

Reviewing a selected result now shows five source-frame previews with time buttons beneath the player. Clicking a time seeks playback without changing selected clip-export boundaries. Frames are decoded from the source clock, cached under source identity and interval, and regenerated when a cached image is missing. They do not require another recognition model. Cached JPEGs use additional disk space; the strip is prepared for the selected result, rather than eagerly decoding strips for every result in the library.

Playback checks exposed an MP4 container using MPEG-4 Part 2, which the browser did not play. MP4 no longer automatically implies browser compatibility: the app checks codecs, keeps compatible H.264/AAC/MP3 playback direct, and converts other accepted recordings to cached H.264/AAC. Conversion preserves the original file, can take time and retains the existing encoding timeout. This does not guarantee support for every codec or damaged recording.

## Required visual and spoken conditions

Open **Combined**, enable **Require visual and spoken conditions**, enter a visual description and the recognized words that must occur. A zero-second gap requires overlapping intervals; up to ten seconds permits nearby evidence. Results must come from the same recording. Clips matching only one condition are excluded in this mode.

This enforces evidence coincidence, not truth of the visual model's interpretation. Exact recognized speech can be wrong or absent from the transcript. The ordinary Combined ranking remains available. Saving a two-condition query is currently disabled because the saved-search schema does not preserve both fields and the tolerance; the interface does not pretend to restore a complete condition search from a single string.

## Editable recurring face groups

Open **Review → Faces → Recurring face groups**, then group scanned appearances. A group can receive a user label. Select appearances and move them to an existing group to merge, or to a new group to split. Restore selected suggestions removes their membership overrides. Labels and corrections persist in a separate local SQLite file; embeddings, face models and original videos are unchanged. Regrouping retains overrides for appearances with the same source, appearance number and source timestamp. A new scan that changes those identifiers may need new corrections.

These are user annotations and possible repeat appearances, not identified people. Undoing a membership edit does not automatically erase a group's label. The grouping comparison can still split a person or merge similar-looking people incorrectly. No new face model was added.

## Editor-ready selections

Bookmark desired moments, then open **Sources → Folders, collections & bookmarks → Download several clips → Open selections in an editor**. Choose moments with checkboxes and assign unique order numbers. Choose the sequence frame rate, prepare and download Final Cut Pro 7 XML.

The sequence references verified original local files, contains source in/out points, and preserves selection order. Saved-folder sources are supported; browser-only uploads lack a stable original path and must first be supplied as folder references. The XML contains local paths, so review it before sharing. Supported sequence rates are 24, 25, 30, 50 and 60 fps; source rates are represented separately. Limits remain ten moments and two minutes total. Compatible source audio is referenced when detected; media is not copied into the XML.

The actual browser-downloaded XML loaded through OpenTimelineIO 0.18.1 and its independent `otio-fcp-adapter` 1.0.0 reader. That validates a real interchange parser, not Premiere itself. Mixed/variable-rate footage, audio layouts, relinking and target-editor import remain manual compatibility checks. The QA reader is outside the application and is not an installed runtime dependency. [OpenTimelineIO](https://github.com/AcademySoftwareFoundation/OpenTimelineIO).

## Optional screen-text search

Select **Screen text** in Find moments, enter visible words, and choose **Prepare & find screen text**. The optional isolated `.ocr-venv` uses RapidOCR 3.10.1 with ONNX Runtime 1.32.0 and PP-OCRv6 small detection/recognition plus text-orientation weights. The tested runtime occupies approximately **0.407 GB**, including roughly 31.7 MB of OCR weights. Its size depends on dependency versions and platform; no multi-gigabyte language model is needed for OCR. First-run setup offers Screen text as an optional feature.

This initial OCR mode samples every two seconds at up to 1024 pixels, processes eight frames per decode block, and supports recordings up to ten minutes. Preparation checkpoints retain completed rows. Results show browsing windows around sampled frames, not exact text appearance/disappearance times. Small, blurred, stylized or very brief text can be missed. English text was tested; broad multilingual accuracy has not been measured. It currently searches every supplied word as a case-insensitive substring in a recognized line, rather than semantic paraphrases or a phrase spanning multiple lines.

Models are bundled with the optional RapidOCR runtime. Their separate attribution and Apache-2.0 terms are retained by the dependency package. [RapidOCR](https://github.com/RapidAI/RapidOCR). The runtime uses CPU with bounded ONNX thread counts, independently of the visual GPU model.

## Explore status and honest failures

Explore has a local eight-frame answering path, editable source range, player, clip export and downloadable explanation/timestamps. Its optional SmolVLM2-500M checkpoint occupies approximately **2.035 GB** on disk. This is a new answering role, not a re-enabled yes/no checker in ordinary search. Core search-model storage remains approximately 4.83 GB; selecting Explore increases model storage. Blank frames abstain without generation.

Actual inference read “WELCOME HOME” from a synthetic text video. The browser workflow also read both displayed headings from a larger excerpt. However, on two held-out-person KTH action excerpts, it described waving as a person holding a camera and boxing as walking. Both action checks failed. The interface therefore has a visible experimental warning. Timestamp ranges identify sampled source context; they do not verify the generated statements. No reliable temporal question-answering claim is made, and an answer does not prove that its retrieved anchor happened.

The KTH clips remain research media outside the source package, with [dataset attribution](https://www.csc.kth.se/cvap/actions/). Source-bound evidence and an uncertainty label reduce confusion but do not fix these model failures. A stronger or differently evaluated answering approach is future work; the model remains optional.

## Executed checks

- Unit checks exercise condition overlap/gaps and source separation, face split/merge/reset persistence, source-frame caching, XML order/source offsets, and screen-text matching/coalescing.
- A Streamlit interaction test saved a face-group label and split selected appearances without widget errors. The face examples in that test were mocked and do not measure face recognition.
- A real OCR worker found expected headings in a generated video, returned a matching range and preserved the source checksum. The optional environment passed `pip check`.
- A real browser session exercised OCR, preview seeking, loaded playback metadata, editor XML download, required-condition visual/speech search, and Explore. Layouts at 390, 768 and 1920 pixels had no horizontal overflow or rendering exceptions.
- Browser testing exposed an unstable nested selection interaction. The editor control now uses explicit checkboxes/order numbers, and the browser test clicks the visible label as a person would.

Final suite counts and structured results are in [workflow-additions-results.json](workflow-additions-results.json). Source-only packages exclude optional runtimes, weights, OCR transcripts, face edits and original media. The unsigned-installer and second-machine validation limits documented in [desktop-polish.md](desktop-polish.md) still apply.
