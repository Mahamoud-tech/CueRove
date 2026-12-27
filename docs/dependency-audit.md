# Dependency audit and remaining findings

The initial selected-runtime scan reported advisories in seven packages: certifi, filelock, fsspec, Pillow, setuptools, Starlette and Transformers. They were upgraded in a project-specific environment rather than changing the user's global environment. Transformers was moved from 4.54.0 to 5.27.1; the application was adapted to its structured video-feature API and tested with both real visual models.

The patched runtime snapshot covers 72 Python packages, including torchvision. CUDA local version suffixes were normalized to their upstream version for the advisory query. The scan still reports three findings; it is not a clean security scan:

| Package | Finding | Project assessment and remaining work |
|---|---|---|
| Pillow 13.0.0 | CVE-2026-137940 | The advisory concerns ImageMath integer arithmetic. The app does not call ImageMath and reference uploads are restricted to actual PNG/JPEG files. The scanner lists no fixed release. Track the upstream fix. |
| PyTorch 2.10.0 | PYSEC-2026-139 | The advisory concerns PT2 loading. The app accepts video/image uploads, uses pinned model revisions and safetensors, and does not accept PT2 packages. The scanner lists no fixed release. |
| PyTorch 2.10.0 | PYSEC-2025-194 | The advisory concerns `torch.jit.script`; this application does not call it. The scanner suggests 2.13.0. A PyTorch/torchvision/CUDA migration still needs a separate compatibility check rather than a blind upgrade. |

Those code-path observations do not remove the library advisories or prove safety. Keep this a localhost application with trusted users and no arbitrary model/checkpoint loading. A public service needs a separate deployment review. The scheduled/manual dependency workflow reports findings and does not silently suppress them.

Sources: [Pillow upstream advisory](https://github.com/python-pillow/Pillow/security/advisories/GHSA-rr9w-vmjp-9cg9), [PyPA PYSEC-2026-139](https://github.com/pypa/advisory-database/blob/main/vulns/torch/PYSEC-2026-139.yaml), [PyPA PYSEC-2025-194](https://github.com/pypa/advisory-database/blob/main/vulns/torch/PYSEC-2025-194.yaml).

The fresh speech environment is separate. Its decoder is pinned to PyAV 18.0.0 because the newer decoder selected during the first clean install rejected an argument used by faster-whisper. A real recorded-speech request passed after pinning. A full fresh main-runtime installation was not completed; clean dependency resolution and inference in the patched project environment were checked. The development main environment reuses the machine's existing PyTorch build.

Run the audit again after any dependency change. This review covers selected Python dependencies and application code paths, not the entire operating system, GPU driver or all native libraries bundled in wheels.

The separate fresh speech environment's 26-package snapshot reported no known advisories at scan time. It is not a guarantee that those dependencies are free of vulnerabilities.
