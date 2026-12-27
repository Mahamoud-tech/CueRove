# Browser interaction review

These checks used a running local application in headless Microsoft Edge, including a touch-enabled phone-sized browser context. They exercised visible controls and native file-picker events rather than calling application functions directly. This is automated browser coverage, not a study with human participants or physical phones.

![Clickable import screen](cueseek-import.png)

[Silent browser walkthrough](cueseek-click-test.webm) shows actual menu opening/dismissal, upload, indexing and navigation. The native operating-system file chooser itself is not captured in the recording; its opening was asserted and its file selection supplied through browser automation. The source is existing silent test footage, not private video.

## Passed interaction scenarios

1. Empty-library navigation provides a recovery path; indexing stays disabled until a source exists.
2. Import, Workspace and Index settings close on an outside click and on Escape, after their opening transition completes.
3. Clicking three separate parts of the import area opens the picker. Cancelling does not create a source. The former heading link is absent.
4. Keyboard Enter on the upload control adds two sources; the visible indexing workflow reaches search.
5. Enter submits an empty visual query and shows an explanatory validation message.
6. Reference-image search cannot submit without an image selected.
7. Clearing all source selections removes search controls; selecting a source restores them.
8. Keyboard speech search produces a selectable result with an inline player.
9. Searching an absent phrase removes stale result and review actions.
10. Changing the recognition profile clears results belonging to the previous profile.
11. Removing a source persists after navigating away and returning.
12. A 390-pixel touch context opens the upload picker and dismisses the import menu by tapping an unobscured area outside it, without horizontal page overflow.

## Fixes made during this review

The query inputs previously derived their default value from the latest result. A subsequent render could replace a freshly typed second query with the earlier one. Explicit input keys now keep the query stable, and separate saved values restore it after navigation. The browser suite now passes repeated search and no-match transitions. The automated regression also checks a second visual query and its retention after navigation.

Instructions referred to Library while the navigation said Sources. Empty-state recovery, import confirmation and review guidance now use Sources consistently.

All 48 automated tests and the selected Ruff checks passed after these changes. Existing dependency findings and model accuracy limitations remain unchanged. File-picker checks do not establish compatibility with every operating system; touch emulation does not replace physical-device testing. Drag-and-drop, screen-reader announcements, high-contrast modes and broader browser coverage were not independently verified in this round. No GitHub changes were made.
