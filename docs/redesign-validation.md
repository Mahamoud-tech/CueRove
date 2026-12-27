# Redesign validation

The combined upload/search/player page was replaced with three distinct screens: a gallery-based Library, a full-width Find results view and a dedicated Review player with a right-hand inspector. Charcoal and amber remain, with Georgia display typography and restrained controls. Source import is available globally. On narrow screens the navigation collapses and content stacks.

## Executed checks

- 48 automated tests passed in the patched project runtime. These cover cache corruption, source identity, query wording, boundaries, feedback, speech matching, volume preparation, escaping and navigation. UI tests use mocked inference; they are not model accuracy tests.
- Ruff's undefined/unused-name checks passed.
- Real X-CLIP and SmolVLM2 smoke execution passed after adapting projected clip features for Transformers 5's structured output.
- A newly created isolated speech environment passed dependency consistency checks and real recorded-speech inference. PyAV 18 was pinned after a fresh install exposed an incompatible decoder argument in a newer release.
- Browser visual workflow passed upload, indexing, model search, Review, refinement, moment similarity, PNG reference search, JSON download and related search.
- Browser speech workflow passed upload, preparation, phrase retrieval, actual video playback, actual MP4 download, review saving, transcript seeking and returning to the same results.
- A three-source browser session passed paired near/distant microphone phrase results, Review navigation, retained English/scope selections and a 390-pixel results layout without horizontal page overflow. Review was also checked at tablet and phone widths.

The screenshots use simple existing visual fixtures and licensed recorded speech, not private footage. They demonstrate the interface rather than the breadth of visual understanding.

## Findings addressed

Navigation originally lost widget selections when a screen stopped rendering; persistent state now preserves the search scope, mode, language, model and indexing choices. Duplicate filenames now receive source labels. Removed files are not silently re-added by a still-mounted uploader. Related descriptions submit through a form. Reference images are checked by decoded format as well as size. Structured model output is checked for projected-vector shape instead of accepting patch tokens.

## Remaining limits

There is no claim of zero bugs or comprehensive action/speech accuracy. Public multi-user deployment, an end-to-end fresh main installation, non-English recognition benchmarks and GitHub-hosted CI remain unvalidated. The dependency review still reports three main-runtime advisories. The separate speech scan covered 26 dependencies and reported no known advisories at scan time; that is not proof that the environment is vulnerability-free. See [dependency review](dependency-audit.md).
