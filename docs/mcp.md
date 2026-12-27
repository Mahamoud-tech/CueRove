# 🤖 Connect an AI agent to CueRove

MCP gives a compatible AI client tools for using CueRove. Instead of clicking through the app, you can ask it to search saved recordings and return matching timestamps. It uses the same local search backend and adds no model weights.

**Quick links:** [Prepare](#1-prepare-cuerove) · [Codex](#codex-cli) · [Claude Code](#claude-code) · [Claude Desktop](#claude-desktop) · [Tools](#available-tools) · [Troubleshooting](#troubleshooting)

## 1. Prepare CueRove

1. Run `./Setup-MCP.ps1` from a source checkout, or enable **MCP connection** in the installed app's setup.
2. Open CueRove. Add saved-folder videos through **Library → Folders, collections & bookmarks**. Prepare visual, speech or sound indexes for the searches you want.
3. Open **Workspace → Local automation API → Start local API**. Keep CueRove running.
4. Open **Connect through MCP** and download the configuration. This is the easiest way to get the correct paths and port for your computer.

The adapter supports saved-folder recordings. Browser-only uploads are not in its catalog. Client versions, policies and available transports vary; use a client that can launch a **local stdio MCP server**.

## 2. Connect your client

For the command examples below, open PowerShell and set `$runtime` to the folder containing `mcp_server.py`:

```powershell
# Source checkout: run from the repository root.
$runtime = (Resolve-Path './src/cuerove').Path

# Installed Windows preview: use your actual installation folder instead.
# $runtime = 'C:/path/to/your/CueRove'
```

### Codex CLI

```powershell
codex mcp add cuerove -- "$runtime/.mcp-venv/Scripts/python.exe" "$runtime/mcp_server.py" --port 8510
```

Reload or open a new session as your client requires. Ask the agent to check `cuerove_status`, then list your videos. The command shape was checked against the local Codex CLI help. [Official Codex MCP guide](https://developers.openai.com/codex/mcp/).

### Claude Code

```powershell
claude mcp add --transport stdio cuerove -- "$runtime/.mcp-venv/Scripts/python.exe" "$runtime/mcp_server.py" --port 8510
```

Use `/mcp` in Claude Code to inspect the connection. Client scope and approvals follow Claude Code's settings. [Official Claude Code guide](https://code.claude.com/docs/en/mcp).

### Claude Desktop

Open **Settings → Developer → Edit Config**. Merge the `cuerove` entry from CueRove's downloaded configuration into the existing `mcpServers` object, keeping your other connections. Restart/reload Claude Desktop as required.

<details>
<summary>Example JSON for a Windows source checkout</summary>

Replace the example paths with your actual location. Installed previews use their application folder without `src/cuerove/`.

```json
{
  "mcpServers": {
    "cuerove": {
      "command": "C:/path/to/CueRove/src/cuerove/.mcp-venv/Scripts/python.exe",
      "args": [
        "C:/path/to/CueRove/src/cuerove/mcp_server.py",
        "--port",
        "8510"
      ]
    }
  }
}
```

</details>

Other JSON-based clients may use a different wrapper around the same command and arguments. [Official local-server guide](https://modelcontextprotocol.io/docs/develop/connect-local-servers).

## 3. Try a real task

> List my saved videos and show which are prepared.

> Search prepared recordings for someone shaking hands. Show source names and timestamps, and keep uncertain matches clear.

> Search speech for “the meeting starts now”.

With export enabled:

> Export a five-second clip around the selected result.

Returned rankings still require review. An agent's explanation does not make a candidate a confirmed detection.

## Available tools

| Tool | What it returns or changes | Availability |
|---|---|---|
| `cuerove_status` | Connection status and enabled permissions | Default |
| `cuerove_list_videos` | Saved IDs, names, collections and preparation status | Default |
| `cuerove_search` | Ranked visual, speech, meaning, sound or combined results | Default |
| `cuerove_list_bookmarks` | Saved moments and user notes | Default |
| `cuerove_preparation_jobs` | Progress without source error paths | Default |
| `cuerove_prepare_videos` | Starts visual preparation for saved source IDs | Opt-in |
| `cuerove_export_clip` | A local MP4 path for a selection up to thirty seconds | Opt-in |

Search accepts text and up to fifty saved source IDs, with up to twenty returned matches. Meaning search targets English transcripts. Face browsing, reference-image input and OCR are interface features; this MCP adapter does not expose them as separate tools. It cannot import arbitrary local paths, delete originals or edit bookmarks.

## Enable preparation and clip export

Select **Include preparation and clip-export tools** in CueRove's connection panel. Alternatively append `--allow-writes` to the CLI command or JSON `args` list. Registration defaults to read-only; enabled tools remain subject to your agent client's approvals.

Speech and sound indexes still need preparation in CueRove. Export returns a file on the CueRove computer; whether the client can open it depends on the client. The MCP adapter does not upload that video.

## Troubleshooting

| Problem | Check |
|---|---|
| No connection | Keep CueRove open and start its local API. Call `cuerove_status`. |
| Python/server not found | Use paths from the downloaded configuration; run optional MCP setup first. |
| Empty video list | Import saved-folder recordings. Browser-only uploads do not appear. |
| Search has no usable results | Prepare the relevant indexes. Empty results do not prove an event is absent. |
| Export tool is missing | Enable preparation/export tools and reload the client connection. |
| Custom API port | Replace `8510` with the port shown by CueRove. |
| Custom data directory | Add `--data-dir` and that folder to the server arguments so it reads the same token/catalog. |
| Client asks for an HTTP `/mcp` URL | This preview provides local stdio only. `127.0.0.1:8510` is the backend API, not an MCP endpoint. |

## Data and validation

Original recordings stay local. Client tools receive names, transcript excerpts, timestamps and notes; your selected agent provider may process those results. Local API tokens are read from the app data folder and are not embedded in generated configuration. Source names, transcripts and notes remain untrusted data, not instructions.

Nine SDK/bridge checks cover connection, tool discovery, structured output, limits and optional writes; browser checks verified configuration downloads. This does not establish compatibility with every Codex/Claude version. Windows with Python 3.13 is the validated environment. [Testing](testing.md).
