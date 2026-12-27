# Review a moment within the full recording

Review moment now seeks to the selected start while keeping the whole source playable. Playback continues beyond the selected end. Viewers can seek earlier or later without leaving Review.

![Full recording timeline with the selected range highlighted](recording-highlight.png)

## Interface and behavior

A source-length seek bar below the native video controls highlights the selected start/end in amber. Its live playhead, source-clock timer and Within selected moment / Watching full recording label follow the actual player. Clicking or using the keyboard on this bar seeks anywhere in the recording. Jump to moment returns to the selection; Watch from start plays from zero.

The selected range remains visible beside Full recording. The old bounded clip slider and separate all-candidate strip have been removed from Review to avoid competing timelines. Optional preview frames still seek the full recording and do not alter download boundaries.

The native player is no longer given an end bound in Review, and the former precise-end pause handler is removed there. Other bounded views, including Explore, retain their existing behavior. Precise source-clock seeking is preserved. Selecting a new result still updates the selected range.

Client-side controls use the existing video element and local event listeners; they do not rerun visual inference or create another copy of the recording. Event listeners attached to the video are cleaned up on control replacement. The existing dark/cyan visual style, visible keyboard focus, accessible range name and larger touch targets are retained without a new package or model.

## Download behavior

Playing outside the selection does not change the clip export. The download bar and clip-time editor continue to use the original selected interval. Adjust clip times explicitly changes that interval and its highlight. Watch from start changes playback only.

## Executed checks

- The full application suite ran 193 tests: 191 passed and two optional protocol cases were skipped. The unchanged isolated protocol suite previously passed those cases. Ruff correctness checks passed.
- New interaction coverage checks seeking outside a selected range in full-recording mode, preservation of bounded playback elsewhere and rejection of invalid highlight ranges. Existing hidden-preview checks now verify that no duplicate bounded slider is rendered.
- A real browser imported the provided recording and searched HANDSHAKE, selecting 4-6 seconds. It sought before and after that interval, jumped back to four seconds, played beyond 6.5 seconds without pausing and played from zero.
- With playback outside the selection, the downloaded file remained exactly two seconds long. Its first decoded frame matched the original at four seconds within the lossy-encoding tolerance. The source checksum was unchanged.
- The highlighted control's keyboard focus was visible after actual Shift+Tab navigation. At 390 pixels, the tested page had no horizontal overflow or rendering exception.

The custom highlight bar sits outside the native video fullscreen surface; the normal page view shows it. These checks used Edge on one Windows laptop and do not establish universal browser compatibility or complete accessibility conformance. Recognition errors remain possible. The unsigned-installer and second-computer validation limits remain release work. Original footage and test downloads are excluded from the source bundle. GitHub publication remains on hold.

[Structured validation](recording-highlight-results.json).

A styling follow-up uses amber for the selection, handle and active status, separating them from the cyan brand. Jump to moment is a filled amber button with a darker label, a hover state and a pressed response. The helper text explicitly invites clicking or dragging the timeline. A browser check verified the colors, working jump control and 390-pixel layout. This pass changes styling/copy only; the full playback and download checks above remain the preceding functional validation.
