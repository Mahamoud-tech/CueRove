# Compact expansion and validation

CueRove now combines visual retrieval, literal speech, English transcript meaning search, environmental sound search and a Combined ranking. All results remain candidates, not proof an event happened. The active roles are VideoPrism (visual), Whisper large-v3 (speech), MiniLM (English meaning), CLAP (sound), YuNet (face localization), and SFace (conservative appearance grouping). Qwen, X-CLIP, Whisper turbo and both SmolVLM yes/no checkers are retired from the normal application. Historical reports below describe earlier versions.

The large yes/no checker inspected shortlisted frames to judge a description. It was an additional opinion rather than the search engine itself; it could reject real events and was expensive. The lean application preserves ranked candidates without this checker. Legacy checker construction requires an explicit development environment flag; retired retrieval and speech choices cannot silently download again.

Folder imports reference originals without copying them. Collections, saved searches and bookmarks persist in SQLite. Background preparation supports cancellation after the current file. Approximate scene browsing uses existing sampled frames rather than another model. Face groups associate appearances, do not identify people, and may split or merge incorrectly. Grouping scans at most 1,000 available appearances.

The default 3 GB prepared-frame cache limit is adjustable; it excludes model weights, exports and original videos. Low free space stops preparation. Folder imports allow 200 references per import; each recording remains limited to 200 MB and ten minutes. Uploads retain the five-file/500 MB session limit. The optional localhost API limits search scope to 50 sources and uses a bearer token; the CLI shares this service and does not start duplicate models. This is a local automation prototype, not a publicly audited server. The desktop shortcut opens the local application; it is not a native installer.

## Executed checks

- 132 automated tests passed, including retirement guards, cache quotas, source identity, background jobs, meaning windows, ranking fusion, face grouping constraints and API access checks. Mocked model tests do not measure recognition accuracy.
- Real CLAP inference ranked the correct recording first for eight descriptions across four labelled five-second environmental recordings (dog, rain, door knock and engine). This is a small functional check, not a broad accuracy benchmark.
- Real MiniLM inference retrieved a real archival speech transcript from a paraphrase absent from the literal transcript. Three distractors were explicitly synthetic text only. This does not establish broad speech or semantic accuracy.
- Real SFace execution processed 37 usable local face appearances, skipped five, and formed 22 groups. No identity or grouping accuracy was established; private footage is excluded from the source bundle.
- Real browser checks passed folder import without original copies, background preparation, semantic speech search, saved-query restoration, sound search, Combined search, scene browsing, bookmarks, mobile layout and absence of rendering exceptions. The local API searched real prepared data and exported a playable 1.5015-second clip; the CLI used the same service.
- Browser testing exposed a result-group state bug that hid the player on Sound/Combined tab changes. The fix now has an automated regression test. The entry point refreshes an older imported interface module without restarting the running server.

The visual model is unchanged by this expansion. Previously reported wording failures and false suggestions remain: some crying descriptions miss the ending; slap searches can rank unrelated intervals above the reported interval. Additional models here serve different jobs and do not establish improved visual recognition. No head-to-head competitor benchmark was run. Cloud-scale search, hosted accounts, video question-answering and a native installer remain outside this release.

## Sources and storage

[MiniLM model card](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2), [CLAP model card](https://huggingface.co/laion/clap-htsat-unfused), [OpenCV SFace](https://github.com/opencv/opencv_zoo/tree/main/models/face_recognition_sface). These models retain their Apache-2.0 terms. The four nonmusical evaluation recordings came from [ESC-50](https://github.com/karolpiczak/ESC-50), CC BY-NC 4.0, and are not redistributed. No music was downloaded for these tests.

The user manually deleted six retired model/cache folders, about 16.31 GB. The user also removed seven redundant evaluation/cache folders, about 1.55 GB; their absence was verified. A redundant 91 MB MiniLM binary was removed after verifying the retained safetensors file. All 132 tests and Ruff F checks also passed from the refreshed source bundle. Current measured storage is recorded separately in [model-storage.json](model-storage.json); shared system Python is excluded. Models and private files are excluded from the source ZIP. No GitHub push was performed.

## Using the additions

Open **Sources → Folders, collections & bookmarks** to add a folder and prepare recordings in the background. Open selected recordings in the workspace, then choose Visual, Speech, Sound or Combined. Speech offers Exact words or Meaning (English). Save searches above the results; bookmark a moment in Details. Scenes uses prepared frames, and Faces offers conservative grouping of scanned appearances. These views do not assign identities.

For automation, explicitly start the local API from Workspace; the CLI reads its local token without printing it. For example, `python cuerove_cli.py library` lists catalogued sources, and `python cuerove_cli.py search --mode meaning --query "a description"` searches prepared transcripts. Stop the service from the same controls when finished. Keep the token private. The optional service binds to 127.0.0.1:8510.
