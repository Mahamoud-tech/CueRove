# Release checklist

CueRove is public and has a published Windows preview installer. The approved social preview, repository description and discovery topics are applied.

## Completed

- [x] Upload and verify the source package and installer checksums.
- [x] Apply AGPL-3.0-only to original application code and include component notices.
- [x] Publish Preview 3 with the first-run CPU dependency correction.
- [x] Pass 211 application checks (208 passed, three expected skips), separate MCP checks and the Windows build.
- [x] Prepare the approved logo, sharing banner, real search screenshot and demonstration.
- [x] Review the original three dependency advisories; two PyTorch findings are no longer reported after upgrading.

## Still open

- [x] Complete and record the fresh hosted Windows first-run workflow, including new model downloads, isolated runtimes, model loading and local server health. [Result](https://github.com/Mahamoud-tech/CueRove/actions/runs/52254760431).
- [ ] Validate installation and use on more users' Windows hardware; CUDA remains unverified.
- [ ] Upgrade Pillow when the publisher's fixed 13.1.0 release becomes installable. The advisory is still reported.
- [ ] Establish permission for demo footage and verify the background music license. The existing demo is retained at the owner's request; this is not rights clearance.
- [x] Apply the repository About text, topics and sharing image in GitHub settings. Public access and the actual sharing image were verified.
- [ ] Evaluate more permissioned footage, absent events, brief actions, alternative wording and face duplicates.
- [ ] Observe independent testers completing import, preparation, search and export.
- [ ] Consider installer signing; the current preview is unsigned.

The ready GitHub settings and sharing image are in the maintainer's Downloads review folder. Recognition scores rank candidates; they are not calibrated confidence percentages. See [testing](testing.md) for evidence and [release notes](release-notes.md) for current limits.
