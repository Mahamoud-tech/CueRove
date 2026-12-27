Current implementation update: the current icon is assigned to the launcher/setup and browser, and the installer includes Python. [Changes and validation](desktop-polish.md). The research below records the earlier state and proposed directions.

# CueRove application design and distribution review

Research scope: desktop identity, startup and installation, interface coherence, accessibility, performance and practical usability checks. Official platform/framework guidance supplies the technical recommendations; community discussions supply qualitative observations, not representative statistics. Recommendations below are not claims of implemented features.

## What exists today

CueRove is a local Python application whose Streamlit interface opens in a browser. The desktop shortcut points to `Launch-CueRove.ps1`; the application source is in `outputs/video-search`. The separate `CueRove-Setup-Preview.exe` installs source and starts first-run provisioning. It is an unsigned preview that requires 64-bit Python 3.13. It is not a bundled interpreter or a native desktop-window build.

The header currently uses a small search glyph with the CueRove wordmark. The browser favicon uses that glyph. The existing Windows shortcut has no custom icon assigned, and the setup executable is not compiled with a custom icon. Thus a finished logo/application icon has not been delivered. The working interface and an installer do not by themselves complete desktop branding.

## Recommended desktop direction

Keep the existing search engine and interface initially. Prototype a small Windows window host using Edge WebView2 through pywebview, with the browser launcher retained as fallback. This is a packaging recommendation, not proof that Streamlit downloads, range-based video playback or keyboard interaction will work unchanged in the host. Test those paths before adopting it.

[pywebview's engine guide](https://pywebview.flowrl.com/guide/web_engine.html) documents its Windows Edge renderer and runtime prerequisite. [Its packaging guide](https://pywebview.flowrl.com/guide/freezing.html) warns that packaging can accidentally collect unused GUI dependencies; a deliberately isolated build environment and explicit exclusions matter. Do not add several browser/GUI engines to obtain one window.

[PyInstaller](https://pyinstaller.org/en/stable/operating-mode.html) can include Python so end users do not install it separately. That makes the distributable larger and requires platform-specific builds plus handling dynamically loaded dependencies. For CueRove, prototype a folder-based runtime bundle and keep models outside it, rather than promising that a tiny single executable contains all inference dependencies. A launcher-only bundle would still leave the backend's interpreter dependency unresolved.

Python also offers an [embeddable Windows distribution](https://docs.python.org/3/using/windows.html#the-embeddable-package). It is another integration option, not a drop-in replacement for the currently tested virtual-environment provisioning. Decide using a measured clean-machine prototype, not headline executable size.

Window lifecycle must be explicit: opening the app twice should reuse its own instance; a loading state should explain startup; closing a window must define whether processing stops or continues. Preserve preparation checkpoints either way. Never stop an unrelated installation or remove models while upgrading program files. These are proposed desktop-host acceptance criteria; the current browser build can continue running after its tab closes.

## Branding and visual system

Microsoft recommends a clear, simple metaphor and a silhouette that remains legible at small sizes. Avoid packing film, speech, a face, a magnifying glass and letters into one symbol. A promising direction for CueRove is a search lens combined with a small selected-moment marker; avoid film posters, cinema branding or an overloaded waveform. This direction is a design judgment, not a uniqueness or trademark clearance finding. [Icon principles](https://learn.microsoft.com/en-us/windows/apps/design/iconography/app-icons) · [Design guidance](https://learn.microsoft.com/en-us/windows/apps/design/iconography/app-icon-design).

Deliver a coherent set: master vector, transparent raster, Windows ICO and browser favicon, then assign the assets to the header, desktop/Start shortcuts, setup executable and eventual window. Microsoft identifies 16, 24, 32, 48 and 256 pixels as a minimum Win32 icon-size set. Inspect actual small-size renderings rather than merely shrinking a detailed illustration. [Icon construction](https://learn.microsoft.com/en-us/windows/apps/design/iconography/app-icon-construction).

Keep the user's selected graphite/cyan direction. Consolidate spacing, type sizes, corner radii, divider weights and selected/hover/focus states into documented tokens. Use one ordinary primary action per task area. Preserve the player/results relationship that the user already approved. Design a real workspace, with useful density and clear grouping; decorative marketing sections do not help someone locate a clip. Microsoft's [Windows design overview](https://learn.microsoft.com/en-us/windows/apps/design/) supports coherent navigation, accessible interaction and adaptable layouts, without requiring a complete Fluent UI rewrite.

## Import, search, review and export

Use the real task as the organising structure:

1. **First run:** show what must download, selected features, model destination, expected model size, required disk headroom and an actionable retry state. Distinguish software installation from model preparation.
2. **Import:** make file/folder entry obvious and explain the different upload/folder limits near the control. Keep the original filename visible. Do not call an unprepared video invalid.
3. **Prepare:** state the current recording and phase. Do not imply a known time estimate when only a fraction is measured. Separate frame preparation, first visual encoding and speech preparation so completing one does not imply all are ready.
4. **Search:** preserve the query and scope across navigation. Keep mode choices understandable. Advanced sampling and broadening controls should be available without competing with the search field.
5. **Review:** clicking a result should visibly select it and seek the adjacent player. Show minutes:seconds and an explicit source name. Keep visual candidates distinct from verified human feedback.
6. **Export:** distinguish Download video clip, subtitles, search data and Save feedback. Confirm the result of an action briefly; do not leave persistent success banners covering the workspace.

[NN/g's system-status guidance](https://www.nngroup.com/articles/visibility-system-status/) supports clear, prompt feedback throughout these steps. [Progressive disclosure](https://www.nngroup.com/articles/progressive-disclosure/) supports placing infrequent controls behind secondary views, while leaving the primary task discoverable. Several of these behaviors are already implemented; a consistent cross-screen audit is still needed.

## Accessibility and appearance checks

Follow visible keyboard focus, meaningful control labels and predictable Tab order. Do not communicate readiness or uncertainty through color alone. Recheck text/background contrast against the final tokens rather than inferring accessibility from a dark theme.

[WCAG target-size guidance](https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum.html) describes the 24-by-24 CSS-pixel AA threshold and its exceptions; larger targets remain helpful. CueRove already uses a 44-pixel minimum on coarse pointers. Test dense result controls on an actual scaled display. [Focus Appearance](https://www.w3.org/WAI/WCAG22/Understanding/focus-appearance) is a stronger AAA criterion, not a claim that the current interface meets every WCAG requirement.

Review 100%, 125%, 150% and 200% Windows scaling, small windows, maximised windows, long filenames, empty libraries, many results, missing originals, errors and interrupted work. Check that no important action becomes available only on hover. Keep animation short and functional; honour reduced-motion preferences. A desktop shell is not a substitute for accessible document structure inside the web interface.

## Performance and engineering

The current architecture reruns Streamlit code in response to interactions. [Official caching guidance](https://docs.streamlit.io/develop/concepts/architecture/caching) explains why model resources and expensive data work must be reused. [Fragments](https://docs.streamlit.io/develop/api-reference/execution-flow/st.fragment) can refresh progress independently of the full page. CueRove already uses resource caching and a preparation-status fragment; audit the remaining reruns before introducing a different frontend.

Measure cold launch, warm launch, first and repeated search, memory peak, disk growth and video-start latency separately. Time a real import → search → export task. Reusing an existing embedding does not mean new footage has zero encoding cost. A window wrapper or new logo will not improve the recognition model.

Retain lazy 24-window preparation, checkpoint reuse and byte-range MP4 playback. Add no model solely for visual polish. Keep heavyweight optional features optional. Separate original media, reusable models, derived caches, program files and release-build outputs so updates and cleanup have predictable effects. The existing 4.83 GB is model storage, not the complete installed application.

## Community findings, with limits

Two r/UXDesign discussions describe generic layouts, weak hierarchy and implementations drifting from agreed components. Comments also note that design drift existed before generation tools. The actionable lesson is a stable component system and design review against real tasks; an interface's colors or rounded corners do not establish who wrote its code. [Discussion of generic output](https://www.reddit.com/r/UXDesign/comments/1rqsovy/what_am_i_missing_about_ui_ai/) · [Discussion of component drift](https://www.reddit.com/r/UXDesign/comments/1ycqbf5/devs_are_using_ai_to_build_interfaces_but_the/).

A side-project discussion includes an account of browser-opening friction motivating a desktop shortcut workflow, alongside concerns about trust and distribution. That supports testing CueRove's first-launch experience, not assuming every user demands a native window. [Builder discussion](https://www.reddit.com/r/SideProject/comments/1qhg07u/status_check_what_is_everyone_building_right_now/). Reddit accounts are self-selected, sometimes promotional, and are not controlled usability studies or recruiter evidence.

## Practical order and release gates

| Priority | Deliverable | How to judge it |
|---|---|---|
| 1 | One logo/icon family assigned consistently | Recognisable at actual desktop/favicon sizes; shortcut and setup assets agree |
| 2 | Desktop-window prototype around the current app | Imports, downloads, playback, model startup and close/reopen work; no duplicate backend |
| 3 | Consolidated layout and interaction tokens | All main screens agree; no change to the approved workflow without a reason |
| 4 | Simpler first-run distribution | Non-developer can install and reach a useful search on another clean machine |
| 5 | Measured usability and performance | People can import, find, inspect and export without guidance; errors and waits are recorded |

Before public release, test on a second Windows machine, document exact installed/runtime sizes, validate offline operation after setup, exercise upgrade/removal with preserved user data, and complete publisher signing/distribution decisions. Do not label proposed checks as passed. This research pass adds recommendations and fixes a malformed welcome-screen arrow; it does not install a new window host or deliver a finished logo.
