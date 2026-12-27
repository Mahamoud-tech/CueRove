# Release priorities and interface reference

CueRove should keep its own interaction design. Its main job is finding a candidate, checking the source, correcting the range and exporting the useful clip. More features or larger models do not establish that it is better than another product.

## Implementation update

The first three priorities now have implementations and executed checks: additional recognition tests and a speech fix; bounded, resumable folder preparation up to 2 GiB/sixty minutes; and an unsigned Windows installer preview. [Evidence, measurements and remaining release gates](release-three.md). The list below records the original priorities, rather than claiming all recognition and distribution work is finished.

## Original recommended order

1. **Recognition and reliability:** expand independently labelled tests across brief actions, paraphrases, absent events, difficult lighting, quiet/distorted speech and longer recordings. Track false matches and timestamp overlap as well as first-result ranking. The previous 24-query VidXP comparison reused development examples and cannot establish market-leading accuracy.
2. **Release-sized files and honest progress:** the current 200 MB/ten-minute limits and session upload bounds need deliberate performance work before advertising long recordings. Add streaming/bounded memory work, resumable preparation and estimates based on measured workloads. Do not simply lift limits and hope memory remains safe.
3. **Windows installation:** package the existing backend and interface with a first-run setup, clear model storage choices, startup status and an uninstaller that distinguishes application files from user videos. A browser launch is the least complex first release. An optional dedicated window can follow without rewriting the search engine. Neither an installer nor a window wrapper is implemented by the MCP work.
4. **MCP:** implemented as an optional lightweight adapter to the existing service. The setup and tested capabilities are in [mcp.md](mcp.md).
5. **Later, after quality evidence:** tracked face-highlight exports and video questions with inspectable evidence. Validate grouping and answer grounding before releasing them. These are not current CueRove capabilities.

## Interface comparison

The [VidXP README screenshot](https://github.com/grayhatdevelopers/vidxp/blob/3acd301a75dd5e17da4c8b1fd83a945a6f78f649/docs/images/video-screenshot.jpeg) shows a dark, centered page with an indexing button, modality selector, query field and player underneath. It is a published screenshot, not a verified current screenshot of every native-desktop screen. Its age and partial coverage limit comparisons.

CueRove's current workspace places the player alongside results, with navigation for sources and review. My design preference is this arrangement for checking several candidates and exporting clips, since the user can keep results visible beside the player. This is a design judgment, not a measured usability advantage. A small usability study—time to import, search, inspect and export, plus errors—is the appropriate next comparison.

The third-party screenshot remains outside the redistributable source package. CueRove's own preview uses already-available public test fixtures rather than private user footage. No third-party interface code or visual assets were copied into CueRove's application.
