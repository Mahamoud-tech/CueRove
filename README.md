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

## Find more than a filename

Describe a scene, enter words you remember or start with a reference image. CueRove searches inside your recordings and brings back timestamped candidates to review beside the full video. Save useful moments, adjust their bounds and export a clip.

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

### Through an AI agent

Use CueRove from compatible local MCP clients such as **Codex, Claude Code or Claude Desktop**. Agents can search prepared recordings, retrieve timestamps and read bookmarks. Enable optional tools to prepare saved videos for visual search and export clips up to thirty seconds.

Run `./Setup-MCP.ps1`, start **Workspace → Local automation API**, then download the configuration under **Connect through MCP**. It shares the existing backend and is read-only by default. **[Connect your client →](docs/mcp.md)**

## Review before you export

Matches are suggestions: brief actions can be missed, speech/timing can be wrong and face groups can contain duplicates. Core media processing stays local; agent providers may process returned text. See [usage and privacy](docs/usage.md) and [known limits](docs/testing.md).

## Project links

[Troubleshooting](docs/troubleshooting.md) · [Architecture](docs/architecture.md) · [Testing](docs/testing.md) · [Roadmap](docs/roadmap.md) · [Contributing](CONTRIBUTING.md)

Maintained by **Mahamud Hassan** ([Mahamoud-tech](https://github.com/Mahamoud-tech)). The project's own-code license is undecided. [Third-party notices](NOTICES.md).
