# CueRove

**Find a scene or spoken phrase in your recordings, then export the moment.**

Search a local video library using descriptions, reference images and spoken words. Inspect timestamped candidates beside the recording, keep the full timeline available and save the clip you need.

**Private preview · Windows · Local browser workspace**

## What you can do

| Start with | Find or do |
|---|---|
| A scene description | Ranked video moments to inspect |
| Words you remember | Timestamped transcript matches, or English meaning search |
| A reference image | Visually similar moments |
| A sound description | Environmental audio candidates |
| A selected result | Review its highlighted interval, watch surrounding context and export an MP4 |
| A growing library | Use collections, bookmarks, scene browsing and recurring face appearances |

Optional tools include screen-text search, editor-sequence exports and a local MCP connection. [Feature guide](docs/usage.md) · [Architecture](docs/architecture.md).

## Use CueRove from an AI agent (MCP)

CueRove includes a **Model Context Protocol (MCP) server** for compatible local clients such as **Codex, Claude Code and Claude Desktop**. An agent can use CueRove's tools to search your prepared recordings, return source timestamps, read bookmarks and check preparation progress.

For example, ask your connected agent: **“Search my prepared videos for someone shaking hands and show me the matching timestamps.”** With the optional preparation/export tools enabled, it can also prepare saved videos for visual search and export selected clips of up to thirty seconds.

After installing CueRove:

1. Run `./Setup-MCP.ps1` to install the optional adapter.
2. Start CueRove, add saved folder recordings in **Library**, and prepare the search modes you need.
3. Open **Workspace → Local automation API → Start local API**.
4. Under **Connect through MCP**, download the configuration and register it in your client. Keep CueRove running while the agent uses it.

The adapter uses the existing search backend and adds no model weights. It is read-only by default; preparation/export must be enabled explicitly. Clients need **local stdio MCP** support; this preview does not provide a remote MCP URL. Browser-only uploads are not exposed in the MCP catalog.

**[Codex and Claude connection instructions, configuration examples and available tools →](docs/mcp.md)**

## Try the private preview

There is no public download or hosted demo yet. The Windows installer preview is being checked privately; its first run downloads the selected search components. Screenshots and a real demonstration will be added before public release.

For a source checkout, use **64-bit Windows and Python 3.13**. Open PowerShell in this folder:

```powershell
./Setup.ps1
./Setup-Speech.ps1
./Start.ps1
```

Open **http://127.0.0.1:8501** if needed. Setup installs dependencies; model weights download separately when required.

1. **Import** a recording into **Library**.
2. **Prepare videos**, then open **Find moments**. Speech has a separate preparation step offered at first use.
3. **Search**, inspect a result and choose **Download video clip**. The highlight identifies the selected range; the full recording remains playable.

[Installation, imports and storage](docs/usage.md) · [Troubleshooting](docs/troubleshooting.md).

## Before installing

- Initial setup requires internet access for dependencies and pinned pretrained models. Core model weights total approximately **4.83 GB**; runtimes, indexes and recordings need additional space. The small installer is not the full download size. Optional features add storage.
- CPU inference is supported and can be slow. Visual GPU acceleration needs compatible PyTorch/drivers; the speech worker uses CPU int8.
- The Windows launcher opens a local browser workspace. The installer is unsigned; a second clean Windows computer installation remains a release check.
- Browser uploads support five videos, 200 MB each and 500 MB total, with a ten-minute limit per video. Referenced folder imports support larger recordings. [Details](docs/usage.md).

## Accuracy and privacy

Results are ranked candidates, not proof an event happened. Brief actions can be missed, unrelated moments can rank highly, speech/timestamps can be wrong and face grouping can produce duplicates. Feedback does not automatically train the models. Optional Explore interpretation remains experimental after failed action-description tests.

The app binds to localhost. Core media processing is local; dependencies and models download during setup. Prepared frames, transcripts, exports and feedback can remain on disk. Optional MCP clients may send returned text to their chosen provider. Do not expose this preview as a public multi-user service. [Storage and privacy](docs/usage.md#privacy-and-storage) · [Security](SECURITY.md).

## Documentation

- [Documentation index](docs/README.md)
- [Evaluation and limitations](docs/evaluation.md)
- [Engineering contribution map](docs/engineering-contributions.md)
- [Build history and issue ledger](docs/development-history.md)
- [MCP connection](docs/mcp.md)
- [Roadmap and release checklist](docs/roadmap.md)

### Where to look in the repository

| Files or folder | What they are for |
|---|---|
| `README.md` | Start here for the product and setup |
| `app.py`, `studio.py`, `style.css` | Application entry point, workspace interface and styling |
| Other Python modules | Search, speech, library storage, media processing and exports |
| `mcp_server.py`, `mcp_bridge.py` | Tools that connect compatible AI agents to CueRove |
| `test_*.py` | Automated checks; these are not extra applications |
| `docs/` | User guides, architecture, evaluations and the development history |
| `Setup*.ps1`, Windows launcher/setup files | Installation and launching |
| `.github/`, configuration files, `assets/` | Automated GitHub checks, issue forms, settings and icons |

The repository preserves development evidence as well as runtime code. Users can start with the setup instructions above; they do not need to understand every file. Model weights and personal recordings are excluded.

CueRove integrates pretrained models including VideoPrism, Whisper, MiniLM, CLAP, YuNet and SFace. It does not claim to have trained those models. [Model and third-party notices](NOTICES.md).

## Development

```powershell
./.venv/Scripts/python.exe -m pip install -r requirements-dev.txt
./.venv/Scripts/python.exe -m ruff check --select F .
./.venv/Scripts/python.exe -m unittest discover -s . -p "test_*.py" -v
```

UI tests generally mock inference; real-model evaluations are separate evidence. A passing test suite is not an accuracy benchmark. [Hosted check results](https://github.com/Mahamoud-tech/CueRove/actions) are separate from the [local validation record](docs/cuerove-rename.md).

Maintained by **Mahamud Hassan** ([Mahamoud-tech](https://github.com/Mahamoud-tech)). See [contributing](CONTRIBUTING.md) for focused reports and changes. Keep private recordings, transcripts and credentials out of issues.

## License status

The project's own-code license has not been selected. This private preview does not grant public reuse or redistribution permissions. Third-party components retain their respective licenses. Public release and licensing require a separate decision.
