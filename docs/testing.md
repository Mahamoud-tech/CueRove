# Testing

Run `./scripts/Test.ps1` after setup. Add `-MCP` to use the isolated MCP environment and its protocol checks. Application/UI checks use fixtures and mocked inference; they are not a general recognition-accuracy benchmark.

On 28 December 2026, the release candidate ran **206 application checks: 203 passed and three skipped** (two optional MCP-protocol checks in the main environment and one non-distributed private recording fixture). The separate MCP environment passed all **nine checks**, including the protocol cases. Ruff's undefined/unused-name checks passed. These checks use the existing development dependencies; they do not establish a clean-machine installation.

The current source package was installed into a separate empty application folder with manifest verification. A Windows installer was compiled using the bundled, checksum-verified Python runtime. A second clean Windows machine and a complete first-run dependency/model download remain untested. Hosted results are available in [GitHub Actions](https://github.com/Mahamoud-tech/CueRove/actions).

## Recorded screen-text example

The existing local New York recording returned `SILENT` at **00:43–00:44** for both uppercase and lowercase queries and `WTC/PATH` at **00:19–00:23**. An absent literal query returned no matches. A real-browser check opened the matching result and source player at 43.3 seconds. The README screenshot shows this interaction. This uses an existing prepared OCR index and is a regression example, not a held-out accuracy benchmark; the recording is not included in the source package.

The codec/container checks generate their own fixtures for H.264 MP4/MOV, MPEG-4 AVI, VP9 MKV, HEVC MP4, fractional/variable frame rates and portrait footage. Invalid, truncated and audio-only inputs are checked separately. Tail timestamps within a real final frame are accepted; timestamps beyond the decoded endpoint are rejected apart from submillisecond rounding. Reference-image search has an interface regression check for its result selection.

Real-video evaluations found missed brief actions, unrelated candidates, word/timing errors and face duplicates. Optional Explore action-description checks failed. Broader permissioned, held-out evaluation remains release work.

## Dependency advisories

Known upstream findings remain unresolved; the dependency-audit workflow reports them rather than hiding them. This prototype is intended for localhost and has not received a comprehensive security review. See [SECURITY.md](../SECURITY.md).

The release requirements audit on 28 December 2026 resolved 70 packages and reported three advisories in two packages:

| Package | Advisory | Audit-reported fix |
|---|---|---|
| Pillow 13.0.0 | CVE-2026-137940 | No fixed version listed |
| PyTorch 2.10.0 | PYSEC-2026-139 | No fixed version listed |
| PyTorch 2.10.0 | PYSEC-2025-194 | 2.13.0; compatibility with this application has not been verified |

The findings have not been suppressed. No claim is made that all vulnerable dependency code paths are unreachable. The installed development environment contains extra packages; its larger audit result is not substituted for the release requirements audit. Dependency compatibility and advisory remediation remain release work.

Detailed development reports and raw evaluation logs are retained in the maintainer's local research archive and earlier Git history. They are separate from the current user-facing documentation.

## Build a Windows source package

Run `python scripts/package_source.py` to create `dist/CueRove-Source.zip` with a verified installation manifest. This packages code only; it downloads no models and does not run an installer. The existing Windows builder is in `src/cuerove/Build-Installer.ps1`; it also requires the separately built pinned Python runtime from `build_runtime.py`.
