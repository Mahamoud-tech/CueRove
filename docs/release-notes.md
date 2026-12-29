# CueRove 0.2.0 Preview 4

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

This preview replaces Pillow 13.0.0 with the official patched Pillow 13.1.0.dev0 Windows build. It is a development build, not the stable Pillow 13.1.0 release. The exact upstream wheel is preserved as a repository runtime artifact and pinned by SHA-256, so an upstream nightly replacement cannot change an installation. Native ImageMath division/modulo regression tests cover GHSA-rr9w-vmjp-9cg9, and setup checks the installed wheel's version, origin and hash.

Reference-image decoder selection is restricted to real PNG/JPEG before opening an upload. The dependency audit uses pip-audit's supported OSV service with strict collection and no advisory ignores; this audits the actual development version without requiring nonexistent stable PyPI metadata. The OSV check was verified to flag the old 13.0.0 package for the same advisory.

Publication is gated on application tests, lint, a strict dependency audit, a rebuilt installer, and fresh hosted Windows installation using that exact installer with isolated environments and empty model storage. Selected models are loaded, native Pillow regressions and provenance are checked, and the local server health check runs. Additional hardware, interactive wizard behavior, CUDA and a broad held-out recognition benchmark remain unverified.

## Attribution and release status

The application integrates pretrained models, downloaded separately. Original application code is licensed under GNU AGPL version 3 only (`AGPL-3.0-only`); `LICENSE` is included in the source and installer payload. Component licenses and attribution remain in `NOTICES.md` and `licenses/`. The code license does not grant rights to demo footage or music.

Preview release. Known limitations and the development-build dependency are documented above. Demo footage and music are separate from the code license.
