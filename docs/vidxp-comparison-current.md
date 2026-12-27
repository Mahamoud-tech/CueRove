# CueRove and VidXP: current comparison

This comparison distinguishes documented features, local measurements and untested claims. VidXP is a close reference, not an established best-in-market product. Its public repository showed 81 stars and 21 forks when inspected; stars are not user reviews, installations or accuracy results. The code inspected is pinned at `3acd301a75dd5e17da4c8b1fd83a945a6f78f649`. Nothing from its interface was copied into CueRove.

| Area | CueRove | VidXP documented design | Assessment |
|---|---|---|---|
| Actions | VideoPrism; dense overlapping short windows | Same VideoPrism checkpoint; default two sampled frames per second, grouped into sixteen-frame clips | Shared base model; sampling and result workflow differ. Local results below are mixed. |
| Scene/appearance descriptions | Existing VideoPrism text/image pathway | Additional SigLIP2 scene encoder alongside VideoPrism actions | VidXP has a dedicated scene model. No scene-accuracy comparison was run. |
| Spoken words | Whisper large-v3, literal phrases and English MiniLM meaning search | Whisper large-v3-turbo and Qwen3-Embedding-0.6B | Different speed/storage/meaning tradeoffs. Neither speech engine was benchmarked against the other here. |
| Environmental sounds | CLAP, approximately 0.62 GB | FineLAP and tokenizer, approximately 0.98 GB | Both cover sound descriptions; relative quality is untested. |
| Faces | YuNet plus SFace appearance groups and clickable timestamps | YuNet plus SFace grouping and highlighted actor-video rendering | Similar building blocks; CueRove does not currently render tracked face overlays. |
| Library workflow | Folder references, collections, background preparation, saved searches, bookmarks, manual saved-folder refresh | Individual/collection import, separate project libraries and indexing workflows | Broadly overlapping categories; implementation and operational limits differ. |
| Review/export | Editable clip boundaries, source-bound MP4, subtitles, feedback, notes and bounded multi-clip ZIP | Source evidence, frame/clip artifacts and actor overlays | CueRove focuses on finding, reviewing and taking away selected clips. This is a product focus, not proven superiority or exclusive functionality. |
| Desktop/automation | Windows launcher shortcut, browser, local API/CLI and optional local stdio MCP | Native installers for Windows/macOS/Linux, browser, CLI, HTTP API and MCP | VidXP has broader packaging and agent integration. A shortcut is not a native installer. |
| Video questions | Search results and transcript evidence; no generated answers | Grounded questions and evidence through configured query providers | VidXP has the broader documented feature. Additional provider/runtime requirements may apply. |
| Search-model storage | Approximately 4.83 decimal GB measured locally | Approximately 6.38 decimal GB listed in its capability catalog | CueRove is about 1.55 GB, or 24%, smaller on this restricted model-artifact comparison. This excludes runtimes, videos, indexes and optional answer/planner providers. |

## Direct action-provider test

The VidXP core package 0.4.0 was installed in an isolated overlay environment. Its CLI help/version ran. The current pinned main-branch source uses newer capability naming than the published wheel, so the action comparison explicitly imports that pinned source rather than silently mixing the two. Existing CueRove ML libraries and the already-downloaded VideoPrism checkpoint were shared read-only; **zero new model weights were downloaded**. The local test environment and source checkout are outside the distributable application.

This is not a complete supported VidXP desktop installation: its full optional dependency set, other search modalities, native installer, database, UI and agent workflow were not installed or evaluated. An in-memory record collector substituted for the database in the action-provider test. Native sampling, indexing, padding and text-embedding functions executed unmodified. Both implementations received the same twelve published action excerpts, transformed identically into temporary AVI inputs. Temporary inputs were removed automatically after the test.

| Exact labelled source ranking | CueRove | VidXP action provider |
|---|---:|---:|
| Correct source first | 19/24 | 17/24 |
| Correct source within first three | 23/24 | 24/24 |
| Video windows encoded | 36 | 12 |
| Observed sampling/indexing time | 14.56 seconds | 4.58 seconds |

These excerpts and their query descriptions were used in previous development tests. They are a regression set, **not independent held-out evidence**. Walking, running and jogging labels also have semantic ambiguity. The result does not prove CueRove is more accurate overall. VidXP had better top-three coverage here and encoded fewer windows. Timing used one shared GPU/runtime, fixed execution order and different window strategies; it is not a general application speed comparison. No absent-action, crying/slap, sound, speech or face comparison was run. [Complete action-provider results](vidxp-action-provider-results.json).

## Improvements implemented without another model

- Remembered local folders with one-click refresh; unchanged references retain prepared caches. New content gets a fresh identity. Changed or missing originals invalidate old searchable references rather than silently reusing old results. Refresh is manual, not a continuously running folder watcher.
- Bookmark notes and removal. Removing a bookmark removes the reference, not the original video.
- A multi-clip download flow: select bookmarks, prepare once, then download a ZIP containing separate source-bound MP4s and a timing/note manifest. It is not a concatenated movie or face-tracking overlay. Limits: ten clips, two minutes total and 100 MB of clip content. No additional models or dependencies are required. Prepared download bytes remain in the browser session's server-side state; ordinary clip caches remain in the existing exports folder.
- Removed a stale error message that recommended the retired Qwen model. Added invalidation of old workspace results after a saved original becomes unavailable.

CueRove retains its own layout and design. The practical differentiation is a compact local review/export workflow. More model downloads or copied visual styling would not by themselves establish quality. Current recognition wording failures and false suggestions still require broader evaluation.

## Validation and sources

139 automated tests cover the application plus new folder integrity and clip-export regressions. The expanded browser suite rechecked meaning, sound, Combined search, scenes, bookmarks, the API/CLI and mobile width. Separate workflow browser evidence is recorded in [workflow-browser-results.json](workflow-browser-results.json): folder refresh, note editing, a ZIP with two playable MP4s, bookmark removal without removing the source, mobile width and absence of rendering exceptions. The final clip picker uses checkboxes in a bounded-height form and explicit preparation, avoiding the unstable dropdown interaction found during browser testing. Source model provenance and licenses remain unchanged; competitor source stays outside the project source ZIP. Nothing was pushed to GitHub.

Primary sources: [VidXP README](https://github.com/grayhatdevelopers/vidxp/blob/3acd301a75dd5e17da4c8b1fd83a945a6f78f649/README.md), [capability catalog](https://github.com/grayhatdevelopers/vidxp/blob/3acd301a75dd5e17da4c8b1fd83a945a6f78f649/desktop/capability-catalog.json), [action indexing code](https://github.com/grayhatdevelopers/vidxp/blob/3acd301a75dd5e17da4c8b1fd83a945a6f78f649/src/vidxp/capabilities/action/indexing.py), [published evaluation and its limitations](https://github.com/grayhatdevelopers/vidxp/blob/3acd301a75dd5e17da4c8b1fd83a945a6f78f649/docs/benchmarking/results.md). This comparison is based on these sources and local execution, not third-party endorsements.


The subsequent optional [MCP adapter](mcp.md) adds local stdio tools without additional AI model weights. The current release recommendations and interface-reference limits are in [release-priorities.md](release-priorities.md).
