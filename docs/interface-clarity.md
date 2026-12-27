# Clear clip downloads, feedback and speech preparation

## Resulting workflow

The primary **Download video clip** button sits above the player with the actual selected range and duration. It creates and downloads an MP4 directly when clicked. It does not eagerly encode a file while the page is rendering, and downloading does not rerun the player. The original source remains unchanged. The secondary **Search data & subtitles** menu explicitly describes JSON as information rather than video and keeps SRT available for speech.

**Adjust clip times** is a separate, collapsed editor. The fields say Clip starts at / Clip ends at, explain minutes:seconds and accept fractional seconds. For example, `00:09.5` means 9.5 seconds into the recording. Apply updates both the preview and the downloadable range; Reset restores the suggested range. Bad or out-of-source times show an inline error without changing the current clip. Apply and Reset run as callbacks before one page render, avoiding an intermediate render of the old download range. Formatted source endings are truncated to milliseconds so a rounded-up value cannot extend beyond the real video.

**Save feedback** saves a rating and optional note, with a clear explanation that it does not download a video. Clip selection is controlled separately. Feedback updates run in a Streamlit fragment, preserving the existing player and its playback position. The five-second toast confirms storage on this computer and disappears; the saved rating stays available as an ordinary status caption. Removing feedback retains the current clip selection.

Speech mode shows a visible preparation panel and button when a transcript is missing. Users can also enter a phrase and click **Prepare & find speech** to complete the first search in one action. Empty requests do not start transcription. The selected language/profile remains visible in setup, cached transcripts are reused, failed videos can be retried, and silent/no-audio inputs get an explanatory empty state. Long CPU preparation is described as potentially taking time; progress reports actual source preparation, not fabricated completion estimates.

## Layout and responsiveness

The existing graphite/cyan direction is retained. The selected range and download action form a compact toolbar above the player, with secondary file formats and detailed feedback below. Times are no longer mixed into the rating form. Navigation callbacks choose the destination before a single render instead of rendering the old page and then rerunning. Hidden face galleries and transcripts are not drawn until their tab is opened.

Larger touch controls, visible keyboard focus and reduced-motion styling use the existing framework and a few CSS rules. The primary download target measured 44 CSS pixels high in the touch-enabled phone test. Button labels remain text, not unexplained icons. No fonts, UI framework, model checkpoint or other package was downloaded for this change.

Streamlit still rerenders a page when navigating; video media may load again on a different page. This change does not claim SPA-style instant transitions or a universal speed improvement. Saving feedback and downloading do not require those page reloads. Lazy tabs initially exposed a face-play regression: changing the tab's default on a later run reset its identity and dropped the click. A stable default with explicit tab selection fixed it; the complete face-play path was retested.

## Research used

Research focused on the actual tasks and the installed framework rather than copying a visual theme. These are primary design-system, standards and framework sources:

| Source | Application decision |
|---|---|
| [GOV.UK button guidance](https://design-system.service.gov.uk/components/button/) | Use specific action labels, sentence case and a clear primary action: Download video clip and Save feedback have different outcomes. |
| [GOV.UK notification banners](https://design-system.service.gov.uk/components/notification-banner/) | Reserve prominent page-wide notices for information that warrants them; routine feedback confirmation is brief and contextual. |
| [WCAG 2.2 target size](https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum) | Keep touch targets sufficiently large or spaced; the phone download control is 44px high, above the 24px minimum target-size criterion. |
| [WCAG status messages](https://www.w3.org/WAI/WCAG21/Understanding/status-messages) | Provide understandable completion and empty-state messages without moving the user's focus; keep the saved rating available after the toast. |
| [Nielsen Norman Group response-time guidance](https://www.nngroup.com/articles/response-times-3-important-limits/) | Remove redundant page work and retain progress feedback for genuine long preparation. The original response-time reference is foundational research, not a new study. |
| [Streamlit deferred downloads](https://docs.streamlit.io/develop/api-reference/widgets/st.download_button) | Generate clip bytes only when requested and use a download that does not rerun the app. |
| [Streamlit fragments](https://docs.streamlit.io/develop/api-reference/execution-flow/st.fragment) | Isolate feedback interactions so the surrounding video remains mounted. |
| [Streamlit lazy tabs](https://docs.streamlit.io/develop/api-reference/layout/st.tabs) | Track the selected tab and skip expensive hidden contents, while preserving stable widget identity. |

These choices are not a complete WCAG conformance certification or a full screen-reader audit.

## Executed checks

All **117 automated tests** pass, including source bounds, tail formatting, invalid requests, deferred clip generation, original-query preservation, candidate retention, feedback storage/removal, single-render navigation, silent/partial speech preparation and face-tab playback state. Ruff's F checks pass.

A real Edge session used VideoPrism search, edited a selected range to 1.2–2.7 seconds and downloaded the MP4 in one click. The file decoded successfully and measured 1.5 seconds. Saving feedback retained the identical DOM video element at the same playback position; its toast disappeared after five seconds. JSON remained separately downloadable. Navigation, source selection and silent-video preparation were exercised.

On a touch-enabled 390px viewport, a fresh real Whisper preparation found the requested archival speech phrase in the same first-search action. That local preparation/search/export interaction took about 48 seconds; a later cached search and export took under a second in this fixture. These are not general performance guarantees. The phone layout had no horizontal overflow, and the download control measured 44px high. A final browser pass repeated the current layout using the cached transcript. Real face browsing and timestamp playback also passed at desktop, tablet and phone widths. [Recorded validation](interface-clarity-validation.json).

No recognition model, ranking threshold or model accuracy claim changed in this UI work. Existing missed-action and false-suggestion limitations remain in the [VideoPrism report](videoprism-repair.md). Source videos, transcripts, feedback databases, private screenshots, downloaded clips and model files are excluded from the source package. No GitHub push was performed.
