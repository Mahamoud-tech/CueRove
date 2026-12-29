# Testing

Run `./scripts/Test.ps1` after setup. Add `-MCP` to use the isolated MCP environment and its protocol checks. Application/UI checks use fixtures and mocked inference; they are not a general recognition-accuracy benchmark.

The first release candidate ran 206 application checks: 203 passed and three skipped (two optional MCP-protocol checks in the main environment and one non-distributed private recording fixture). The separate MCP environment passed all nine checks. Preview 2 adds two reference-format checks: its isolated PyTorch 2.13.0 / torchvision 0.28.0 environment ran **208 checks: 205 passed, three skipped**. Ruff's undefined/unused-name checks passed. These development checks are separate from the fresh Windows first-run validation below.

The current source package was installed into a separate empty application folder with manifest verification. A Windows installer was compiled using the bundled, checksum-verified Python runtime. The fresh hosted Windows first-run validation below now covers dependency/model downloads; additional user hardware remains untested. Hosted results are available in [GitHub Actions](https://github.com/Mahamoud-tech/CueRove/actions).

## Recorded screen-text example

The existing local New York recording returned `SILENT` at **00:43–00:44** for both uppercase and lowercase queries and `WTC/PATH` at **00:19–00:23**. An absent literal query returned no matches. A real-browser check opened the matching result and source player at 43.3 seconds. The README screenshot shows this interaction. This uses an existing prepared OCR index and is a regression example, not a held-out accuracy benchmark; the recording is not included in the source package.

The codec/container checks generate their own fixtures for H.264 MP4/MOV, MPEG-4 AVI, VP9 MKV, HEVC MP4, fractional/variable frame rates and portrait footage. Invalid, truncated and audio-only inputs are checked separately. Tail timestamps within a real final frame are accepted; timestamps beyond the decoded endpoint are rejected apart from submillisecond rounding. Reference-image search has an interface regression check for its result selection.

Real-video evaluations found missed brief actions, unrelated candidates, word/timing errors and face duplicates. Optional Explore action-description checks failed. Broader permissioned, held-out evaluation remains release work.

## Dependency advisories

Known upstream findings remain unresolved; the dependency-audit workflow reports them rather than hiding them. This prototype is intended for localhost and has not received a comprehensive security review. See [SECURITY.md](../SECURITY.md).

The original requirements audit on 28 December 2026 resolved 70 packages and reported three advisories. Preview 2 upgrades PyTorch from 2.10.0 to 2.13.0 and torchvision from 0.25.0 to 0.28.0. The candidate requirements audit reports **one remaining advisory, in Pillow**; neither earlier PyTorch advisory is reported for that pair. No advisory was ignored or suppressed.

| Package | Advisory | Review and action |
|---|---|---|
| Pillow 13.0.0 | CVE-2026-137940 | Remains reported. Publisher lists 13.1.0 as fixed, but its PyPI release endpoint returned 404 when checked. CueRove does not call ImageMath and rejects reference images whose actual format is not PNG/JPEG. This does not patch Pillow or prove every dependency path unreachable. |
| PyTorch 2.10.0 | PYSEC-2026-139 / CVE-2026-4538 | No longer reported for 2.13.0 by the fresh audit. The upstream report concerns `torch.export.load`; CueRove has no direct call to that API and does not provide arbitrary checkpoint loading. |
| PyTorch 2.10.0 | PYSEC-2025-194 | Upgraded to the audit-listed fixed version 2.13.0. The report concerns `torch.jit.script`; CueRove has no direct call to that API. |

Real offline CPU checks with the upgraded pair loaded the existing pinned VideoPrism checkpoint and computed finite video/text embeddings, loaded MiniLM, and loaded CLAP and computed a finite text embedding. These checks used existing local model files and did not download replacements. They test model plumbing, not recognition quality or CUDA performance. CLAP retains its pinned publisher checkpoint and `weights_only=True`; other main retrieval models use safetensors.

Reference-format tests use benign PNG, JPEG and integer TIFF files: PNG/JPEG are accepted and TIFF is rejected. No exploit payload was run. Keep automatic dependency scanning enabled. One unresolved dependency finding and unverified GPU compatibility remain; no comprehensive security guarantee is made.

Sources: [Pillow publisher advisory](https://github.com/python-pillow/Pillow/security/advisories/GHSA-rr9w-vmjp-9cg9), [PyTorch export-loading report](https://github.com/pytorch/pytorch/pull/176791), [PyPA JIT advisory](https://github.com/pypa/advisory-database/blob/main/vulns/torch/PYSEC-2025-194.yaml). The installed development environment contains extra packages; its larger audit result is not substituted for the release requirements audit.

Detailed development reports and raw evaluation logs are retained in the maintainer's local research archive and earlier Git history. They are separate from the current user-facing documentation.

## Build a Windows source package

Run `python scripts/package_source.py` to create `dist/CueRove-Source.zip` with a verified installation manifest. This packages code only; it downloads no models and does not run an installer. The existing Windows builder is in `src/cuerove/Build-Installer.ps1`; it also requires the separately built pinned Python runtime from `build_runtime.py`.

## Preview 3 setup regression

Three additional cases check that setup derives CPU package versions from the application requirements, reuses an already-matching CPU environment without reinstalling, and rejects missing/duplicate pins before downloading. All five targeted setup checks and Ruff checks passed locally. The complete suite now contains 211 cases; hosted results for the release commit are available in Actions. Official Windows Python 3.13 CPU wheels for torch 2.13.0 and torchvision 0.28.0 were confirmed in the PyTorch CPU index.


## Fresh Windows first-run validation

A fresh hosted Windows runner installed the exact Preview 3 installer (verified SHA-256), used its bundled Python with isolated environments and empty model storage, downloaded the visual/speech/meaning/sound/face models plus optional MCP/OCR components, reached ready, loaded the models, computed finite VideoPrism video/text and CLAP text embeddings, and passed the local server health check. [First-run result](https://github.com/Mahamoud-tech/CueRove/actions/runs/52254760431). This was a noninteractive installation through the released payload; it does not validate every installer-window interaction, every user's hardware, CUDA, or recognition accuracy.

Pillow 13.1.0 was rechecked on 28 December 2026: PyPI still returned 404 for that version and listed 13.0.0 as latest. The advisory remains open; no untested replacement version was pinned and no warning was suppressed.


## Reference-image hardening — 29 December 2026

Reference uploads now restrict Pillow's decoder selection to PNG and JPEG before opening the image. Previously the code checked the format only after Pillow had opened it. Regression tests confirm benign integer TIFF files never invoke their decoder and PNG/JPEG remain usable. Five runtime regression cases, six UI-clarity cases and six video-playback cases passed locally.

This is additional application-level protection, not a patch to Pillow's ImageMath implementation or proof of transitive unreachability. Pillow 13.1.0 was rechecked on PyPI and remains unavailable (404); 13.0.0 is still the latest published release. The upstream advisory remains visible and the dependency audit is expected to continue failing until a patched dependency is available and tested. No CVE has been ignored. The source and local working app are updated; the existing downloadable Preview 3 installer has not been rebuilt with this change.
