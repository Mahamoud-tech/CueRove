# CueRove 0.2.0 Preview 3

Local video search for scenes, speech and on-screen text, with timestamped review and clip export. This Windows preview opens a workspace in your browser; it is not a hosted service.

## Install

1. Download `CueRove-Setup-Preview.exe` from this release's assets. The source-code ZIP is for developers.
2. Run setup and choose separate application and model-storage folders.
3. Let first-run setup prepare the components you selected. Initial setup requires internet. Screen text, MCP and other optional features can be selected separately.
4. Open CueRove, import footage in Library, choose Prepare videos, then Find moments. Speech has its own preparation step.

The installer is unsigned. `SHA256SUMS.txt` records the installer's checksum. Windows x64 is the preview platform; macOS and Linux have not been validated. Python 3.13 is included in the installer.

## Setup correction

CPU runtime installation now reads the torch and torchvision versions directly from the application requirements. Resuming setup reuses a matching CPU environment instead of first reinstalling obsolete runtime versions. Missing or duplicate CPU runtime pins fail before a download starts.

Progress labels and installer text retain their intended UTF-8 punctuation. Superseded Windows builds are cancelled rather than racing to replace the same preview assets.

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

This preview upgrades PyTorch to 2.13.0 and torchvision to 0.28.0 after isolated regression and real-model plumbing checks. The fresh requirements audit no longer reports the two earlier PyTorch advisories. One Pillow 13.0.0 advisory remains reported; its announced fixed version 13.1.0 was not available from PyPI when checked. CueRove does not call the affected ImageMath division/modulo APIs, and reference uploads accept real PNG/JPEG only, but this is not a claim that the dependency is patched or that every transitive path is proven unreachable. Keep the service on localhost. The exact released Preview 3 installer passed noninteractive installation on a fresh hosted Windows runner with empty model storage, new dependency/model downloads, model loading and local server health checks. Additional user hardware, interactive wizard behavior, CUDA and a broad held-out recognition benchmark remain unverified. [First-run validation](https://github.com/Mahamoud-tech/CueRove/actions/runs/52254760431).

## Attribution and release status

The application integrates pretrained models, downloaded separately. Original application code is licensed under GNU AGPL version 3 only (`AGPL-3.0-only`); `LICENSE` is included in the source and installer payload. Component licenses and attribution remain in `NOTICES.md` and `licenses/`. The code license does not grant rights to demo footage or music.

Preview release. Known limitations and the remaining dependency advisory are documented above. Demo footage and music are separate from the code license.
