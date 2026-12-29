<p align="center">
  <img src="src/cuerove/assets/cuerove-wordmark.png" alt="CueRove" width="760">
</p>

<h2 align="center">Search inside your recordings.</h2>

<p align="center">
  Local video search for scenes, speech and on-screen text.<br>
  Find a moment, review it in context and export the clip.
</p>

<p align="center">
  <strong>Scene search · Speech &amp; sound · On-screen text · Clip export · MCP</strong>
</p>

<p align="center">
  <a href="https://github.com/Mahamoud-tech/CueRove/releases/tag/v0.2.0-preview.4"><img src="https://img.shields.io/badge/Download-Windows_preview-77ccdf?style=for-the-badge&amp;labelColor=202936" alt="Download Windows preview"></a>
  <a href="docs/usage.md"><img src="https://img.shields.io/badge/Read-the_guide-39485c?style=for-the-badge" alt="Read the guide"></a>
  <a href="docs/mcp.md"><img src="https://img.shields.io/badge/Connect-Codex_%26_Claude-39485c?style=for-the-badge" alt="Connect Codex and Claude through MCP"></a>
</p>

<p align="center">
  Windows x64 preview · Local processing · Optional agent connection
</p>

## Watch CueRove in action

https://github.com/user-attachments/assets/7c72f6d3-0d3b-43cc-9abd-b2c2a68bc880

**1 min 28 sec · 1080p** — visual search, on-screen text and timestamped review in the real application. Zooms and callouts are editorial annotations.

![CueRove finding on-screen text, with the matching video moment and selected source range](docs/media/cuerove-search-review.jpg)

*Actual application screenshot. The selected range stays highlighted while the full recording remains available.*

## Find more than a filename

Describe a scene, enter words you remember or start with a reference image. CueRove searches inside your recordings and brings back timestamped candidates to review beside the full video. Save useful moments, adjust their bounds and export a clip.

## What you can find

| Start with | CueRove returns |
|---|---|
| A scene or action description | Ranked moments with source timestamps |
| Text on a sign, slide or subtitle | Timestamped OCR matches; optional screen-text setup required |
| Words someone said | Matching transcript passages and playback times |
| An English paraphrase | Moments with similar transcript meaning |
| A sound description | Environmental audio candidates |
| A reference image | Visually similar moments |
| A face appearance | Suggested recurring appearances to browse and correct |
| A moment worth keeping | A bookmark, adjustable clip or editor-sequence export |

Search results are candidates to inspect, not guaranteed detections.

## Choose your starting point

### Windows preview

**[Download a Windows release →](https://github.com/Mahamoud-tech/CueRove/releases/tag/v0.2.0-preview.4)**

Open the latest preview release, download **CueRove-Setup-Preview.exe**, then run it. Each release includes **SHA256SUMS.txt**, its version and setup notes. Download access follows repository visibility. Preview 4 includes the tested Pillow security fix. Publication is gated on [fresh hosted Windows setup checks](https://github.com/Mahamoud-tech/CueRove/actions/workflows/windows-preview.yml); see the testing guide for scope and remaining limits.

Choose separate application and model-storage folders. First-run setup downloads the selected search components and shows progress. The launcher opens a local browser workspace. The installer is unsigned. **Windows x64 is the preview platform; macOS and Linux are not validated.**

Core model weights were measured at approximately **4.83 GB**; this is **not** the full installed size. Dependencies, optional features, recordings and prepared data need additional space. [Installation, storage and optional OCR](docs/usage.md).

### From source

With Windows x64 and Python 3.13, run from the repository root:

```powershell
./Setup.ps1
./Setup-Speech.ps1
./Start.ps1
```

Open **http://127.0.0.1:8501**. Import a video in **Library**, choose **Prepare videos**, then **Find moments**. Speech has its own preparation step. [Full guide](docs/usage.md).

## 🤖 Let an AI agent use CueRove: MCP

Connect **Codex, Claude Code, Claude Desktop** or another client that supports **local stdio MCP**. Your agent can use CueRove's existing backend to find moments in prepared recordings, return timestamps and read bookmarks—without clicking through the interface or downloading another model.

**Example request:** “Search my saved videos for someone shaking hands and show me the matching timestamps.”

Run `./Setup-MCP.ps1`, start **Workspace → Local automation API → Start local API**, then download the configuration under **Connect through MCP**. Keep CueRove running.

| Agent tool | What it does |
|---|---|
| `cuerove_status` | Check the connection |
| `cuerove_list_videos` | List saved recordings and preparation status |
| `cuerove_search` | Search visual, speech, meaning, sound or combined mode |
| `cuerove_list_bookmarks` | Read saved moments and notes |
| `cuerove_preparation_jobs` | Follow preparation progress |
| `cuerove_prepare_videos`* | Prepare saved videos for visual search |
| `cuerove_export_clip`* | Export a source-bound MP4 of up to thirty seconds |

*Preparation/export tools require explicit enablement; the default connection is read-only. This preview uses local processes, not a hosted `/mcp` URL. Browser-only uploads are not listed in the agent catalog. [Copyable Codex/Claude setup and data boundaries →](docs/mcp.md)

## What CueRove adds

- **A searchable library:** prepare recordings once, reuse cached work and retry interrupted preparation.
- **Results you can inspect:** ranked candidates, source timestamps and a highlighted range beside the full recording.
- **A usable clip:** review surrounding context, adjust the bounds, bookmark a moment and export an MP4 or editor sequence.
- **The same backend for agents:** local MCP tools can search prepared recordings and read bookmarks; preparation/export are opt-in.

Pretrained models provide representations and transcripts. CueRove supplies the application workflow around retrieval, source handling, ranking, recovery, review and exports. [Architecture](docs/architecture.md).

## Review before you export

Matches are suggestions: brief actions can be missed, speech/timing can be wrong and face groups can contain duplicates. Core media processing stays local; agent providers may process returned text. See [usage and privacy](docs/usage.md) and [known limits](docs/testing.md).

## Project links

[Troubleshooting](docs/troubleshooting.md) · [Architecture](docs/architecture.md) · [Testing](docs/testing.md) · [Roadmap](docs/roadmap.md) · [Contributing](CONTRIBUTING.md)

Maintained by **Mahamud Hassan** ([Mahamoud-tech](https://github.com/Mahamoud-tech)).

## License

CueRove's original application code is licensed under **[GNU AGPL version 3 only](LICENSE)** (`AGPL-3.0-only`). Copyright 2026 Mahamud Hassan, to the extent copyright subsists. You may use, modify and redistribute it, including commercially, under that license's conditions. Covered redistribution and modified network services carry source-sharing obligations; notices must be preserved. Read the license for the complete terms.

Third-party software and models keep their own licenses. The code license does not grant rights to demo footage or music. [Third-party notices](NOTICES.md).

The CueRove name and logo identify the official project. The code license grants no trademark rights. You may accurately refer to the project, but do not imply that an independent fork is an official CueRove release or is endorsed by its maintainer. These branding statements do not restrict rights granted by the code license or applicable law.
