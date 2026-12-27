# Reliability, long recordings and Windows setup

This work implements the three approved release priorities without adding an AI model. It is a tested local preview, not a claim of complete recognition reliability or a signed public release. GitHub has not been changed.

## Recognition checks and a real speech fix

Six additional silent videos from person15, scenario d1 of the official [KTH action dataset](https://www.csc.kth.se/cvap/actions/) were selected before inference. This person was not among the six people in the earlier evaluation. Eighteen frozen descriptions cover boxing, clapping, waving, walking, jogging and running. No model was trained or tuned on these results.

| Condition | Correct action ranked first | Correct action within first three |
|---|---:|---:|
| Original | 13/18 | 18/18 |
| Darkened to 25% brightness | 12/18 | 18/18 |
| Gaussian blur | 14/18 | 18/18 |

This small, six-class ranking test does not establish general accuracy, natural scene understanding, crying recognition or slap detection. A separate diagnostic inserted the first 0.4 or 0.8 seconds of these files into a gray recording. Candidate windows overlapped those inserts in 16/18 and 18/18 top-three searches respectively. The inserted fragment may not contain a complete gesture; these are insertion-coverage checks, not measured natural brief-action recall. Blank recordings still return similarity candidates for absent-event descriptions. Absence detection remains unresolved. [Frozen plan](release-recognition-plan.json) · [Results and source checksums](release-recognition-results.json).

Long-recording testing exposed a genuine speech failure: after almost twelve minutes of digital silence, Whisper produced “Bye, I'm asleep” instead of the archival speech fixture. The decoded audio closely matched the original, so the issue was not damaged sound. Voice-activity detection now trims only digital leading/trailing silence before detection, keeps context, and restores source-clock offsets. It preserves interior pauses. Rechecks with speech delayed by 0, 60 and 715 seconds recovered the correct small-step/giant-leap phrases. Transcript cache version 6 prevents reuse of the faulty cached result. This does not guarantee recognition of quiet, noisy or distant speech.

## Longer recordings and recovery

- Browser uploads retain their 200 MB / ten-minute limit, five-file / 500 MB session cap.
- Saved local-folder references accept files up to **2 GiB and sixty minutes**, without copying originals. The interface rounds this to 2 GB.
- Preparation writes 24-window blocks, reports within-file progress, and supports pausing after a block. Restarted jobs retain their source list and can resume unfinished work. Finished, checksum-valid blocks are reused; damaged blocks are repaired.
- Lazy frame access retains one decoded block instead of every sampled frame. Visual embeddings have their own resumable 24-window checkpoints. A cold first search still needs to encode the recording; completed encoding parts survive interruption.
- MP4 playback uses local byte-range requests rather than reading the whole original into the browser server's memory. Tokenized links expire and changed originals are rejected. Speech uses bounded recognition windows with checkpoints; sound analysis reads PCM from a temporary mapped file rather than retaining the entire decoded recording in RAM.
- The default **3 GB prepared-frame quota** is separate from model files, transcripts, embeddings, temporary audio, previews and exports. Available disk space still matters. Duration/file limits do not guarantee that every codec, resolution or one-hour recording will finish quickly. Non-MP4 playback requires conversion and can time out; H.264 MP4 is recommended.

A 12m06s engineering composite placed six seconds of action footage and archival speech near 11m55s, then padded the file to 220 MiB to exercise the larger-file path. It produced 725 overlapping windows. Preparation took 32.44 seconds, reused its deliberately interrupted checkpoint, increased preparation-process memory by about 153 MB, and wrote 8.16 MB of compressed frames. First native visual encoding/search took 272.54 seconds on this machine's GPU; the first candidate was 11:54–11:56 and a four-second MP4 cut was playable. The original was unchanged. Gray video compresses unusually well: these measurements are not typical storage estimates or an hour-long performance guarantee. The initial speech failure is retained in [the original engineering result](release-long-results.json); the later silence fix is described above rather than rewriting that failure as a pass.

## Windows installation preview

`CueRove-Setup-Preview.exe` is an **unsigned** source-built Windows bootstrapper. It offers separate application and model-storage folders. First-run setup offers visual-only or optional speech, meaning, sound, faces and MCP. It installs isolated runtimes, verifies pinned model downloads, avoids duplicate weight formats and retains finished downloads when resumed. Current full model storage is approximately 4.83 GB; Python runtimes and derived data require additional space. No model weights are embedded in the small installer.

**Update: the current installer includes a private 64-bit Python runtime.** Users no longer install Python separately; the source-development route still uses Python 3.13. See [the latest setup changes](desktop-polish.md). First setup needs internet access. The default runtime is CPU; compatible CUDA installation is a separate advanced setup. The native setup window launches the existing local browser workspace. It does not replace Streamlit with a native desktop interface.

The launcher checks its own listening process, chooses a free local port when another installation is running, records startup status and waits for health before opening the browser. It does not deliberately stop another running installation. The uninstaller removes only manifest-owned program files and generated runtime folders; it preserves model storage, original recordings and local data. Application and external model folders must be separate.

An isolated fresh installation on the development laptop completed dependency installation and model verification/reuse, passed dependency checks, and launched on a separate port. This is stronger evidence than reusing the development environment, but it is **not a test on a second clean Windows machine**. Signing, clean-machine installation, codec diversity and broader recognition evaluation remain release gates. Source and build scripts are included for review.

## Validation and evidence

Automated checks cover interrupted block preparation, damaged-block repair, byte-range playback, changed originals, saved-job recovery, embedding checkpoint reuse, digital-silence offsets, installer manifest integrity, upgrades preserving data, unsafe destinations, and selected model storage. Existing search, speech, UI, library, export, API and MCP tests remain part of the suite. Mock tests establish software behavior, not model accuracy. Local execution details and final counts are recorded in [validation results](release-validation.json).

Source media is excluded from the package. KTH permits non-commercial use and requests citation of Schuldt, Laptev and Caputo, ICPR 2004; [its published interval list](https://www.csc.kth.se/cvap/actions/00sequences.txt) accompanies the dataset. The speech fixture is existing archival NASA speech. No music was downloaded or generated for this work.
