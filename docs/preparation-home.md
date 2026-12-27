# Preparation tail-rounding repair and clickable home logo

## Reproduced failure

The downloaded action-test compilation reported 1,015 frames at approximately 24.0237 frames/second, implying 42.25 seconds. Actual timestamp decoding returned 1,014 frames, ending at 42.208333 seconds. The final scheduled sample was approximately 42.208374 seconds: about 41 microseconds later. The existing one-microsecond tolerance selected no frame at that point. Preparation retained its first 24 sections but failed on the final block.

The original compilation was left unchanged. This is a metadata-rounding edge case exposed by that file, not evidence that the footage is unplayable.

## Repair

Timestamp matching now tolerates at most one millisecond of rounding. It still uses decoded source pixels, rejects missing/empty decoder output and rejects materially unsupported requested times. A new real-container test accepts a 40-microsecond tail discrepancy and rejects a 20-millisecond unsupported gap. This tolerance does not invent a frame, replace missing footage or prove that every malformed container will prepare correctly.

The same 42.25-second compilation then prepared all 42 sections in approximately 3.7 seconds, reusing the first block with an identical checksum and decoding the real tail frame. The source checksum remained unchanged. Browser upload/preparation reused the repaired cache, enabled search and opened the full recording with a 42.25-second player duration.

Preparation progress now receives per-video updates from sampling/checkpoints and reports the number actually ready, rather than counting failures as prepared. An unsuccessful card has Retry preparation and collapsible Preparation details. Retrying prepares only that recording and preserves other videos and the search selection.

## Home navigation

The magnifier logo and CueRove name form a native button that returns to Library without clearing imported videos. The existing image is preserved, the button has a Back to Library tooltip, and a visible keyboard focus outline is provided. No page reload or new browser window is required.

## Executed checks

- The full application suite ran 188 tests: 186 passed and two optional protocol tests were skipped. The unchanged isolated protocol suite previously passed those cases.
- New tests cover bounded tail-rounding recovery, retry of only a failed asset and home navigation preserving imported content. Existing decoding, checkpoint recovery, scope-preservation and workflow checks passed.
- Ruff correctness checks passed.
- A headless browser used the existing local server, uploaded the actual compilation and prepared it successfully. Clicking the icon portion of the logo and pressing Enter on the focused brand button both returned from Find to Library. The imported video remained available, opened for playback and retained its checksum.
- At 390 pixels, the tested layout had no horizontal page overflow or rendering exceptions. This is limited interface testing, not a complete accessibility audit.

No additional models or dependencies were introduced. Broader recognition evaluation, signed installation and validation on another clean Windows computer remain separate release work. GitHub publication remains on hold.

[Structured validation](preparation-home-results.json).
