> Historical model/evaluation notices below are retained for attribution. Current runtime roles are summarized in [the architecture guide](docs/architecture.md); links to earlier reports point to their preserved Git history.

Current active model roles and compact expansion are documented in [lean-expansion.md](https://github.com/Mahamoud-tech/CueRove/blob/85bbf06fd0360b64ba9a2101a5cdc7feb31a2325/docs/lean-expansion.md). Sections mentioning Qwen and SmolVLM below are historical; those models are retired from the normal application. SFace license: [Apache-2.0](licenses/THIRD_PARTY_SFACE_LICENSE.txt). MiniLM and CLAP also retain Apache-2.0 model licenses.

# Models and evaluation material

CueRove uses pretrained models; the project does not claim to have trained them.

- Google VideoPrism LVT base, `google/videoprism-lvt-base-f16r288`, Apache 2.0, pinned native revision `fb6de9f0eb7bc285be86bdca1cf7daa3e3ef51ff`. [Model card](https://huggingface.co/google/videoprism-lvt-base-f16r288). [Artifact provenance](https://github.com/Mahamoud-tech/CueRove/blob/85bbf06fd0360b64ba9a2101a5cdc7feb31a2325/docs/videoprism-model-provenance.json). Default workspace retrieval; Qwen remains optional.
- Qwen3-VL-Embedding-2B, `Qwen/Qwen3-VL-Embedding-2B`, Apache 2.0. [Model card](https://huggingface.co/Qwen/Qwen3-VL-Embedding-2B). X-CLIP was used in earlier evaluations; it is no longer the active retriever.
- Hugging Face SmolVLM2 general Quality checker, `HuggingFaceTB/SmolVLM2-2.2B-Instruct`. [Model card](https://huggingface.co/HuggingFaceTB/SmolVLM2-2.2B-Instruct).
- Hugging Face SmolVLM2 Fast checker and scoped waving expert, `HuggingFaceTB/SmolVLM2-500M-Video-Instruct`. [Model card](https://huggingface.co/HuggingFaceTB/SmolVLM2-500M-Video-Instruct).
- OpenAI Whisper large-v3 and large-v3-turbo, converted for faster-whisper by SYSTRAN and Dropbox Dash. [Whisper](https://github.com/openai/whisper), [faster-whisper](https://github.com/SYSTRAN/faster-whisper).

Model revisions are pinned in source. Consult each model's own license and intended-use documentation. Model weights are downloaded separately and excluded from the repository.

Evaluation recordings came from LibriSpeech (Vassil Panayotov, Guoguo Chen, Daniel Povey and Sanjeev Khudanpur), the AMI Meeting Corpus (Jean Carletta and AMI project collaborators), and a VOiCES room-response recording (SRI International, Lab41 and In-Q-Tel). Those materials are distributed under CC BY 4.0 through their respective sources. No original test speech was generated.

- [LibriSpeech](https://www.openslr.org/12)
- [AMI official download and licensing](https://groups.inf.ed.ac.uk/ami/download/)
- [VOiCES](https://iqtlabs.github.io/voices/Lab41-SRI-VOiCES_README/)

Screenshots use existing silent visual test fixtures with recorded evaluation speech, not original meeting videos or private user footage. Evaluation audio and personal media are not included in the prepared source repository.

CueRove's original application code is licensed under GNU AGPL version 3 only (`AGPL-3.0-only`); see [LICENSE](LICENSE). Copyright 2026 Mahamud Hassan, to the extent copyright subsists in the original application code. Third-party code, model weights, evaluation material and media retain their respective terms; the application license does not relicense those works or grant rights to demo footage or music.

Additional radio-speech checks used NASA/JPL-Caltech and NASA NSSDCA recordings for factual local evaluation, without implying endorsement. Sources and results are listed in [the recognition review](https://github.com/Mahamoud-tech/CueRove/blob/85bbf06fd0360b64ba9a2101a5cdc7feb31a2325/docs/recognition-fix.md).

## Optional action-evaluation collection

The local visual evaluation uses selected videos from [KTH Recognition of Human Actions](https://www.csc.kth.se/cvap/actions/), made available by its creators for non-commercial use. Cite Christian Schuldt, Ivan Laptev and Barbara Caputo, “Recognizing Human Actions: A Local SVM Approach,” ICPR 2004 for research publications using it. Source media and edited test reels are excluded from this source bundle; source identities, frame intervals and evaluation metadata are provided for reproducibility.

A development-only comparison used [Qwen3-VL-2B-Instruct](https://huggingface.co/Qwen/Qwen3-VL-2B-Instruct), Apache-2.0, at revision `89644892e4d85e24eaac8bacfd4f463576704203`. It was not integrated or included as an application dependency; its experimental weight file was removed after evaluation.

The additional [UT-Interaction evaluation](https://github.com/Mahamoud-tech/CueRove/blob/85bbf06fd0360b64ba9a2101a5cdc7feb31a2325/docs/video-expansion.md) uses the official 20 continuous recordings, 120 excerpts from those same recordings, and published event annotations. Cite M. S. Ryoo and J. K. Aggarwal, “UT-Interaction Dataset,” SDHA/ICPR 2010. [Official source](https://cvrc.ece.utexas.edu/SDHA2010/Human_Interaction.html). Downloaded footage and local review copies are excluded from this source bundle. Availability of research data does not grant a license to redistribute it as part of this application.

The retained Quality checkpoint is a BF16 conversion of the pinned publisher-verified FP32 weights, with no training. [Source and converted checksums](https://github.com/Mahamoud-tech/CueRove/blob/85bbf06fd0360b64ba9a2101a5cdc7feb31a2325/docs/recognition-repair-model-provenance.json). The local model registry, weights, private browser footage and source identities stay outside the source package. [Current recognition evidence and limitations](https://github.com/Mahamoud-tech/CueRove/blob/85bbf06fd0360b64ba9a2101a5cdc7feb31a2325/docs/recognition-repair.md).

## YuNet facial localization

The optional facial-detail pass downloads OpenCV YuNet 2026 under MIT; see [included license](licenses/THIRD_PARTY_YUNET_LICENSE.txt). The exact artifact hash is verified; model weights remain outside the repository. Localization does not identify people. SmolVLM2-500M checks the resulting face views. [Current crying validation and limitations](https://github.com/Mahamoud-tech/CueRove/blob/85bbf06fd0360b64ba9a2101a5cdc7feb31a2325/docs/crying-detail-and-inline-import.md).

The Qwen integration uses native Transformers code, a pinned checkpoint and publisher-style final-token pooling. No Qwen reranker or face-identity model was added. [Migration and face browsing](https://github.com/Mahamoud-tech/CueRove/blob/85bbf06fd0360b64ba9a2101a5cdc7feb31a2325/docs/qwen-and-face-browser.md).

## Optional Explore and screen-text roles

SmolVLM2-500M-Video-Instruct revision `4cde9d208e19519c36917aa170fffc7e381aa0ad` is now available as a separate, experimental Explore interpreter, under its Apache-2.0 model terms. It does not restore the retired yes/no checker in ordinary search; failed action-answer tests remain documented. RapidOCR 3.10.1 code and its PP-OCRv6 small and legacy orientation model artifacts retain Apache-2.0 notices, including separate PaddleOCR/Baidu model attribution in the optional runtime's `licenses/MODEL_LICENSES.md`. [RapidOCR](https://github.com/RapidAI/RapidOCR) · [SmolVLM2 model card](https://huggingface.co/HuggingFaceTB/SmolVLM2-500M-Video-Instruct). Model and runtime files remain outside the source package. [Current functionality and limitations](https://github.com/Mahamoud-tech/CueRove/blob/85bbf06fd0360b64ba9a2101a5cdc7feb31a2325/docs/workflow-additions.md).


## Preserved Pillow security build

The Windows preview uses the unmodified official Pillow 13.1.0.dev0 CPython 3.13 / Windows x64 wheel published through Pillow's Scientific Python nightly pipeline, preserved in [the runtime artifact release](https://github.com/Mahamoud-tech/CueRove/releases/tag/runtime-pillow-20261229). The SHA-256 is `0d3ccfaac92998b55d8dcb1ced5f1a5ebcfcd9c98da68dcb2e09da3ec444535b`. This development build includes the upstream fix for GHSA-rr9w-vmjp-9cg9; it is not represented as a stable PyPI release or an original CueRove library. Pillow's licenses and bundled-component notices are retained inside the wheel. [Pillow source](https://github.com/python-pillow/Pillow) · [upstream wheel pipeline](https://github.com/python-pillow/Pillow/blob/main/.github/workflows/wheels.yml).
