# Testing

Run `./scripts/Test.ps1` after setup. Add `-MCP` to use the isolated MCP environment and its protocol checks. Application/UI checks use fixtures and mocked inference; they are not a general recognition-accuracy benchmark.

The reorganized layout passed all 193 local application checks, with two optional protocol checks skipped in that environment. The separate MCP environment passed nine checks, including those protocol cases. Source-package installation and updates were checked without changing recordings or model files. Hosted results are available in [GitHub Actions](https://github.com/Mahamoud-tech/CueRove/actions).

Real-video evaluations found missed brief actions, unrelated candidates, word/timing errors and face duplicates. Optional Explore action-description checks failed. Broader permissioned, held-out evaluation remains release work.

## Dependency advisories

Known upstream findings remain unresolved; the dependency-audit workflow reports them rather than hiding them. This prototype is intended for localhost and has not received a comprehensive security review. See [SECURITY.md](../SECURITY.md).

Detailed development reports and raw evaluation logs are retained in the maintainer's local research archive and earlier Git history. They are separate from the current user-facing documentation.

## Build a Windows source package

Run `python scripts/package_source.py` to create `dist/CueRove-Source.zip` with a verified installation manifest. This packages code only; it downloads no models and does not run an installer. The existing Windows builder is in `src/cuerove/Build-Installer.ps1`; it also requires the separately built pinned Python runtime from `build_runtime.py`.
