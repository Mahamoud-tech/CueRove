# Connect CueRove through MCP

CueRove provides a local **Model Context Protocol (MCP) stdio server** using the official Python SDK 2.4.1. It connects compatible clients to the existing CueRove service. It does not load another copy of VideoPrism, Whisper, MiniLM, CLAP or the face models.

## Windows setup

1. Run `./Setup-MCP.ps1` once from the CueRove folder. This creates an isolated `.mcp-venv` containing the optional connection runtime; the main application dependencies are unchanged.
2. Start CueRove normally. Add recordings through **Sources → Folders, collections & bookmarks**, then prepare the sources and the speech/sound indexes you want to search. Browser-only uploads are not currently exposed through the local catalog API.
3. In **Workspace → Local automation API**, choose **Start local API**. Keep the CueRove backend running while using MCP.
4. Open **Connect through MCP** and download its configuration. Add the `command` and `args` to your client's local MCP server settings. The downloaded JSON uses the common `mcpServers` wrapper; clients with a different settings format need the same command and arguments under their own server section.

Alternatively print the configuration without exposing the access token:

```powershell
./.mcp-venv/Scripts/python.exe ./mcp_server.py --print-config
```

The host launches this command as a subprocess and speaks MCP over stdin/stdout. The local HTTP API remains a separate backend on `127.0.0.1:8510`; it is **not itself an MCP endpoint**. There is no remote/cloud MCP deployment in this release. Installing the server does not automatically register it in every client or this chat.

On another operating system, the equivalent optional setup is `python -m venv .mcp-venv` followed by `.mcp-venv/bin/python -m pip install -r requirements-mcp.txt`. That platform setup has not been tested here; the current validated environment is Windows with Python 3.13.

## Available tools

| Tool | Purpose |
|---|---|
| `cuerove_status` | Check the backend connection and whether write tools are enabled. |
| `cuerove_list_videos` | List saved source IDs, collections, durations and preparation status; original file paths are omitted. Supports pagination. |
| `cuerove_search` | Search Visual, Speech, Meaning, Sound or Combined mode across up to fifty saved prepared sources. Returns source timestamps and ranked suggestions. |
| `cuerove_list_bookmarks` | Read saved moments and notes. |
| `cuerove_preparation_jobs` | Check background progress. |

Default tools do not edit originals, notes or bookmarks. Search can create ordinary derived caches and invoke models in the existing backend. Meaning search is English transcript meaning. Speech and sound search require prepared indexes; empty/partial indexes do not establish that an event is absent. Scores are rankings, not probabilities or verified action labels.

Enable **Include preparation and clip-export tools** when generating the configuration, or add `--allow-writes` to the server arguments, to expose:

| Optional tool | Purpose |
|---|---|
| `cuerove_prepare_videos` | Start background video-frame/thumbnail preparation for saved source IDs. Speech and sound indexes still need preparation in the app. |
| `cuerove_export_clip` | Create a source-bound MP4 cut of at most thirty seconds. Returns its path on the CueRove computer. |

The clip tool returns a local file reference, not a video uploaded through MCP. The host's ability to open or display that local file depends on the client. No tool imports arbitrary paths, deletes originals or runs shell commands. Client annotations describe each tool's behavior; write capability is enforced server-side by registering those tools only when explicitly enabled.

## Data and connection boundaries

The token is read from local `data/api-token.txt` and never embedded in generated configuration, tool results or source examples. HTTP requests are restricted to a fixed loopback host; environment proxies and redirects are not followed. These controls are implemented and tested, not a claim of a complete security audit. Earlier application dependency findings remain separate work.

MCP clients receive video names, matching transcript excerpts and bookmark notes. The client may send those results to its chosen model provider. Video files remain local unless the user or client separately shares them. Filenames, transcripts and notes are treated as source data, not instructions. Do not publish your `data/` directory or personal downloaded configuration containing local paths.

## Executed validation

- Seven bridge tests cover local authentication, input limits, hiding original source/error paths, uncertainty, read-only enforcement and token-free configuration.
- Two optional real protocol tests cover stdio initialization, tool discovery, structured output, schema validation, read-only behavior and optional write tools. They run with the isolated SDK rather than a mocked protocol.
- A real SDK client launched the server as a subprocess and searched existing public test fixtures in all five modes. It read bookmarks, completed a background preparation job and created a playable 1.5-second local clip.
- Browser checks downloaded both read-only and write-enabled configurations, checked token exclusion and validated mobile width and rendering. These tests do not establish improved recognition accuracy or compatibility with every MCP host.

Run the optional tests with:

```powershell
./.mcp-venv/Scripts/python.exe -m unittest discover -s . -p "test_mcp*.py" -v
./.mcp-venv/Scripts/python.exe -m pip check
```

The measured optional runtime is approximately 70 MB; model storage remains approximately 4.83 GB. Model files, environments, tokens and private media are excluded from the source ZIP. Setup installs software only; no GitHub upload is performed.

References: [official Python SDK](https://github.com/modelcontextprotocol/python-sdk), [stdio transport](https://py.sdk.modelcontextprotocol.io/run/), [tool definitions and annotations](https://py.sdk.modelcontextprotocol.io/servers/tools/). The SDK retains its MIT license.
