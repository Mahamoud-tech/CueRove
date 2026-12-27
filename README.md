<p align="center">
  <img src="src/cuerove/assets/cuerove-wordmark.png" alt="CueRove" width="520">
</p>

**Find a moment in your recordings, then export the clip.**

Search a local video library by scene, spoken words, reference image or sound. Review timestamped candidates beside the full recording and save the part you need.

**Private Windows preview.** Screenshots and a demonstration will be added later.

## Get started

With 64-bit Windows and Python 3.13, open PowerShell in this repository:

```powershell
./Setup.ps1
./Setup-Speech.ps1
./Start.ps1
```

Open **http://127.0.0.1:8501**, import a recording in **Library**, choose **Prepare videos**, then **Find moments**. Speech has its own preparation step. Review a match and choose **Download video clip**.

Initial setup downloads dependencies and selected models. Core model weights are approximately **4.83 GB**, with additional space for runtimes and prepared recordings. CPU processing can be slow. [Setup, storage and usage](docs/usage.md).

## Connect an AI agent through MCP

Compatible local MCP clients, including **Codex, Claude Code and Claude Desktop**, can search prepared recordings, retrieve timestamps and read bookmarks. Optional tools prepare saved videos for visual search and export clips of up to thirty seconds.

Run `./Setup-MCP.ps1`, start CueRove's API under **Workspace → Local automation API**, then download the configuration under **Connect through MCP**. The adapter shares the existing backend and is read-only by default.

**[Codex and Claude setup instructions →](docs/mcp.md)**

## Keep in mind

Matches are suggestions: actions can be missed, speech/timing can be wrong and face grouping can produce duplicates. Review results before using them. Core media processing is local; optional agent providers may process returned text. The Windows launcher opens a local browser workspace. Its installer preview is unsigned and remains privately tested.

## More

[Troubleshooting](docs/troubleshooting.md) · [Architecture](docs/architecture.md) · [Testing](docs/testing.md) · [Roadmap](docs/roadmap.md) · [Contributing](CONTRIBUTING.md)

Maintained by **Mahamud Hassan** ([Mahamoud-tech](https://github.com/Mahamoud-tech)). The project's own-code license is undecided; third-party terms remain applicable. [Notices](NOTICES.md).
