# Windows installation and final workflow checks

This update retains the current cyan search icon at the owner's request. The same mark is used for the header, favicon, desktop launcher and setup executable. It is a working preview identity, not a final logo decision.

## Installation changes

The Windows setup download now includes a private 64-bit Python 3.13.17 runtime. End users do not need to install Python separately. Models and application dependencies are still downloaded during first-run setup, and internet access is required. The source repository remains small and excludes runtime binaries, model weights, environments and private recordings. Repository users can build the installer using `build_runtime.py` and `Build-Installer.ps1`.

The runtime comes from the Python Software Foundation's pinned NuGet package. The build verifies the package against its published SHA-512, preserves Python and bundled dependency licenses, and records its origin. The installer verifies the derived runtime archive's SHA-256 before extraction. [Python's NuGet distribution documentation](https://docs.python.org/3.13/using/windows.html#the-nuget-org-packages).

Windows' default script policy blocked the earlier PowerShell setup entry point. Normal installation, first-run setup, launch and removal now use compiled Windows forms and a native launcher instead; no script-policy change is required for these paths. Legacy developer PowerShell scripts remain available. The launcher shows startup status, reuses its own healthy server and serializes simultaneous launch attempts. Backend and setup logs go to files so closing a progress window does not depend on a live terminal pipe. The main workspace still opens in the browser; a separate embedded workspace window has not been added.

Testing exposed long Windows paths during runtime extraction. Temporary runtime extraction uses a short, owned directory, and installation asks for a shorter application path when it exceeds the supported preview bound of 110 characters. The default application location is appropriate. The private runtime is removed with program files; models, recordings and local data are preserved. No global Python install, PATH edit or administrator registration is required.

Resumed setup checks local dependency versions and skips package resolution when the pinned versions are already installed. It still checks model files and dependencies before marking setup ready. Offline use after complete setup is distinct from rerunning setup, whose model metadata verification currently needs internet.

## Responsiveness and GPU review

Models remain cached across ordinary interface interactions. Downloads are generated on demand and do not rerun the player. Folder MP4 playback uses byte-range requests; prepared frames and embeddings retain block checkpoints. A logo/window change does not make inference faster or improve model accuracy.

The visual processor now shares the same lock as visual inference, avoiding concurrent use of a shared processor by different sessions. Existing inference-only execution and GPU ownership controls remain. Shared cached resources must be thread-safe, as explained in [Streamlit's resource-cache documentation](https://docs.streamlit.io/develop/api-reference/caching-and-state/st.cache_resource). [PyTorch's CUDA documentation](https://docs.pytorch.org/docs/stable/notes/cuda.html) distinguishes allocated tensors from cached memory; clearing a cache does not free live models or guarantee that a large workload will fit. No arbitrary memory-clearing loop or unsupported speed claim was added.

The fresh distributed runtime defaults to CPU. GPU acceleration requires compatible CUDA PyTorch and drivers and is not silently substituted by setup. Recognition can be slow on CPU, and long recordings require first-time encoding even when preparation has completed. The app remains a local, single-owner prototype rather than a public multi-user GPU hosting service.

## Executed website checks

- The application suite ran 161 tests: 159 passed and two optional protocol cases were skipped there. The isolated MCP suite passed nine cases, including those two protocol cases; seven overlap the main suite. Ruff's correctness checks passed.
- A real browser session clicked folder import, background preparation, open in workspace, speech preparation/search, MP4 download and Sources/Review/Find navigation. Speech results and playable video were present; the source checksum stayed unchanged.
- Viewports of 390Ã—844, 768Ã—1024, 1280Ã—720 and 1920Ã—1080 had no horizontal page overflow or rendering exceptions. A keyboard check reached a visible focused element. This is a limited accessibility check, not a full WCAG conformance audit or screen-reader study.
- Four navigation clicks in the small fixture took approximately 0.05â€“0.35 seconds each. This does not measure cold model loading, long-video inference or another computer's performance.

The checks follow [WCAG's focus visibility guidance](https://www.w3.org/TR/WCAG22/#focus-not-obscured-minimum) and existing project design research. [Caching guidance](https://docs.streamlit.io/develop/concepts/architecture/caching) and [download behavior](https://docs.streamlit.io/develop/api-reference/widgets/st.download_button) support reusing expensive work and avoiding unnecessary full-page reruns. Research is a basis for implementation review, not proof that every glitch is gone.

## Remaining release limits

The installer is unsigned and has not been validated on a second clean Windows computer. Windows can display an unknown-publisher warning. Visual action misses, false suggestions and difficult speech remain possible. A small test suite cannot establish universal accessibility, zero latency or general recognition accuracy. GitHub upload remains on hold. Detailed measurements from this pass are retained in the local validation records.

## Installed-build measurements and final status

The bundled-Python installation completed on this laptop, both isolated main/speech environments passed `pip check`, and the installed browser workflow passed speech search, playback and MP4 download. A real CPU visual inference check also passed. The RTX 4060 development build passed a one-window GPU check with about 1.004 GB peak allocated CUDA memory. These checks establish execution, not general accuracy. The measured installed program/private runtimes were about 1.79 GB; adding the external 4.83 GB model set gives approximately **6.62 GB**, excluding users' recordings and future cache growth. The installer download is about **16.4 MB**.

The browser disconnect test exposed a Windows ConnectionAbortedError during video navigation. Expected connection closures are now handled, and all five playback/recovery tests passed afterward. Two simultaneous native launches reused the same healthy server.

The final native removal invocation was **not executed**: automatic approval review rejected it with “blocked by policy.” Its removal behavior remains unverified in this build; the older PowerShell preview's passed removal test does not establish the new native implementation. The isolated QA application folder was retained and selected for manual cleanup; external models and the main application are separate. [Structured validation](desktop-polish-results.json).
