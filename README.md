<p align="center">
  <img src="src/cuerove/assets/cuerove-wordmark.png" alt="CueRove" width="760">
</p>

<h2 align="center">Your recordings. Every moment within reach.</h2>

<p align="center">
  Search what happened, what was said, or what you remember seeing.<br>
  Find the moment, explore the context and keep the clip.
</p>

<p align="center">
  <strong>Visual search · Speech &amp; sound · Face appearances · Clip export · MCP</strong>
</p>

<p align="center">
  <a href="https://github.com/Mahamoud-tech/CueRove/actions/workflows/windows-preview.yml"><img src="https://img.shields.io/badge/Download-Windows_preview-77ccdf?style=for-the-badge&amp;labelColor=202936" alt="Download Windows preview"></a>
  <a href="docs/usage.md"><img src="https://img.shields.io/badge/Read-the_guide-39485c?style=for-the-badge" alt="Read the guide"></a>
  <a href="docs/mcp.md"><img src="https://img.shields.io/badge/Connect-Codex_%26_Claude-39485c?style=for-the-badge" alt="Connect Codex and Claude through MCP"></a>
</p>

<p align="center">
  Windows x64 preview · Local processing · Private development
</p>

## Watch CueRove in action

[![Download the 88-second CueRove showcase](docs/media/cuerove-showcase.jpg)](https://github.com/Mahamoud-tech/CueRove/blob/main/docs/media/cuerove-showcase.mp4?raw=true)

**[Download the showcase →](https://github.com/Mahamoud-tech/CueRove/blob/main/docs/media/cuerove-showcase.mp4?raw=true)** · 1 min 28 sec · 1080p

Download the MP4 to watch it; GitHub’s file preview cannot play this upload. Repository access is required while development stays private.

Visual search, on-screen text and timestamped review in the real application. Zooms and callouts are editorial annotations.

## Find more than a filename

Describe a scene, enter words you remember or start with a reference image. CueRove searches inside your recordings and brings back timestamped candidates to review beside the full video. Save useful moments, adjust their bounds and export a clip.

## What you can find

| Start with | CueRove returns |
|---|---|
| A scene or action description | Ranked moments with source timestamps |
| Words someone said | Matching transcript passages and playback times |
| An English paraphrase | Moments with similar transcript meaning |
| A sound description | Environmental audio candidates |
| A reference image | Visually similar moments |
| A face appearance | Suggested recurring appearances to browse and correct |
| A moment worth keeping | A bookmark, adjustable clip or editor-sequence export |

Search results are candidates to inspect, not guaranteed detections.

## Choose your starting point

### Windows preview

**[Download the private Windows build →](https://github.com/Mahamoud-tech/CueRove/actions/workflows/windows-preview.yml)**

Open the latest successful **Windows preview** run and download **CueRove-Windows-Preview** from its **Artifacts** section. Extract the ZIP and run `CueRove-Setup-Preview.exe`. GitHub sign-in with access to this private repository is required. Builds expire after 30 days; an owner can generate another using **Run workflow**.

The installer is unsigned. First setup downloads the selected search components; core model weights total approximately **4.83 GB**, with extra space needed for runtimes and recordings. The launcher opens a local browser workspace. **macOS and Linux builds are not available or validated.** [Installation and storage](docs/usage.md).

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

## Review before you export

Matches are suggestions: brief actions can be missed, speech/timing can be wrong and face groups can contain duplicates. Core media processing stays local; agent providers may process returned text. See [usage and privacy](docs/usage.md) and [known limits](docs/testing.md).

## Project links

[Troubleshooting](docs/troubleshooting.md) · [Architecture](docs/architecture.md) · [Testing](docs/testing.md) · [Roadmap](docs/roadmap.md) · [Contributing](CONTRIBUTING.md)

Maintained by **Mahamud Hassan** ([Mahamoud-tech](https://github.com/Mahamoud-tech)). The project's own-code license is undecided. [Third-party notices](NOTICES.md).
