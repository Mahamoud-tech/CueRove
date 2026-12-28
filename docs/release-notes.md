# CueRove 0.2.0 Preview 1

Local video search for scenes, speech and on-screen text, with timestamped review and clip export. This Windows preview opens a workspace in your browser; it is not a hosted service.

## Install

1. Download `CueRove-Setup-Preview.exe` from this release's assets. The source-code ZIP is for developers.
2. Run setup and choose separate application and model-storage folders.
3. Let first-run setup prepare the components you selected. Initial setup requires internet. Screen text, MCP and other optional features can be selected separately.
4. Open CueRove, import footage in Library, choose Prepare videos, then Find moments. Speech has its own preparation step.

The installer is unsigned. `SHA256SUMS.txt` records the installer's checksum. Windows x64 is the preview platform; macOS and Linux have not been validated. Python 3.13 is included in the installer.

## Included

- Scene/action descriptions and image-based retrieval.
- Speech, English transcript-meaning and environmental-sound search.
- Optional on-screen text search, with case-insensitive literal matching.
- Source-timestamped review with a highlighted range, surrounding context and adjustable MP4 clip export.
- Bookmarks, feedback, face-appearance browsing and editor-sequence export.
- Local stdio MCP for agents, with read-only defaults and opt-in preparation/export tools.
- Preparation recovery, safer decoding around video endpoints and per-video error handling.

## Storage and limits

Core model weights were measured at approximately 4.83 GB. That excludes runtime dependencies, optional components, recordings and prepared data. See the installation guide for measured package sizes and additional space requirements. CPU preparation/search may take minutes.

Recognition is not guaranteed: brief actions can be missed, OCR and speech can be wrong, and face groups can contain duplicates. Scores rank candidates; they are not calibrated confidence percentages. Explore remains experimental. See `docs/testing.md` for the actual checks and outstanding release work.

The dependency audit reports upstream findings rather than hiding them. Keep the service on localhost. A second clean Windows machine and a broad held-out recognition benchmark remain unverified.

## Attribution and release status

The application integrates pretrained models, downloaded separately. Component licenses and attribution remain in `NOTICES.md` and `licenses/`. The project's own-code license remains undecided; this draft does not grant a new open-source license.

This release must remain a draft until licensing, public-demo permissions and the final publication decision have been reviewed.
