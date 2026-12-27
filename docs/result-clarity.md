# Library navigation and separated visual results

## What changed

The navigation tab and page heading now say Library. Import, preparation and empty-state instructions use that name consistently. Backend source identifiers and stored recordings are unchanged.

Visual search previously displayed up to twelve ranked candidates together. Its direct and nearest buckets could contain the same unverified clips. Cards also repeated the requested phrase without distinguishing it from an observation, making a query such as soda look like an object found in every clip.

The default Best matches view now shows up to three original-query candidates, ordered by retrieval rank with locally user-confirmed results first. More possibilities holds the remaining candidates. Broader descriptions and Looks similar remain separate views. Empty optional views are hidden unless explicitly requested. Starting a new original search resets to Best matches; selecting a result preserves the current view. The preview timeline uses only the current visual view's clips.

The three-item limit is a display shortlist, not a calibrated confidence threshold. No score-to-probability conversion or new accuracy claim is made. Unreviewed cards say Needs review and explicitly label Search: followed by the query description. The review panel likewise labels the search description. Broader and similar views explain that they may contain a different item or action.

A result marked Wrong is removed from Best matches and retained in Marked wrong. A result marked Correct by the user can display Confirmed by you. Neither automatic ranking nor an older model check produces that badge. Saving or removing visual feedback refreshes the list immediately. This uses the existing local feedback store and does not retrain models. Wrong feedback for a particular query does not blacklist the entire clip from all future queries.

Reference-image searches have a three-item resemblance shortlist and a separate remaining-candidate view. Legacy checked results retain failed candidates outside Best matches. Speech, sound, combined and OCR matching behavior is unchanged, with result-view state normalized safely when changing modes.

## Executed checks

- The full application suite ran 185 tests: 183 passed and two optional protocol cases were skipped. The unchanged isolated protocol suite had passed those cases previously.
- Eight new tests cover disjoint shortlists, complete candidate preservation, feedback separation, broader/related isolation, old rejected checks, image-only results, invalid scores, selection/reset behavior and mode changes. Existing workflow and related-result tests were updated for the new controls.
- Ruff correctness checks passed.
- A headless browser used the already-running local application, imported and prepared a generated twenty-second shapes video, and ran real visual search. Ten candidates appeared as three Best matches plus seven More possibilities. Cards showed Needs review and explicitly labeled the search phrase.
- Browser clicks verified switching views, immediate wrong-result separation and feedback removal. A 390-pixel viewport had no horizontal page overflow or rendering exception. The generated source checksum was unchanged.

The generated shapes video verifies execution and interface behavior, not broad recognition accuracy or the user's specific soda example. The model can still rank irrelevant footage highly, miss an object or action, and offer misleading suggestions. This pass improves presentation and feedback handling without adding a model, a dependency or new video-analysis inference. Broader labeled recognition evaluation and second-machine installation testing remain release work. Source bundles exclude recordings, cached indexes, transcripts, reviews and model weights. GitHub upload remains on hold.

[Structured validation](result-clarity-results.json).
