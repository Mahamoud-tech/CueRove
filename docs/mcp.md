# Connect CueRove through MCP

CueRove provides a local **Model Context Protocol (MCP) stdio server** using the official Python SDK 2.4.1. It connects compatible clients to the existing CueRove service. It does not load another copy of VideoPrism, Whisper, MiniLM, CLAP or the face models.

## Windows setup

1. Run `./Setup-MCP.ps1` once from the CueRove folder. This creates an isolated `.mcp-venv` containing the optional connection runtime; the main application dependencies are unchanged.
2. Start CueRove normally. Add recordings through **Library → Folders, collections & bookmarks**, then prepare the sources and the speech/sound indexes you want to search. Browser-only uploads are not currently exposed through the local catalog API.
3. In **Workspace → Local automation API**, choose **Start local API**. Keep the CueRove backend running while using MCP.
4. Open **Connect through MCP** and download its configuration. Add the `command` and `args` to your client's local MCP server settings. The downloaded JSON uses the common `mcpServers` wrapper; clients with a different settings format need the same command and arguments under their own server section.

Alternatively print the configuration without exposing the access token:

```powershell
./src/cuerove/.mcp-venv/Scripts/python.exe ./src/cuerove/mcp_server.py --print-config
```

The host launches this command as a subprocess and speaks MCP over stdin/stdout. The local HTTP API remains a separate backend on `127.0.0.1:8510`; it is **not itself an MCP endpoint**. There is no remote/cloud MCP deployment in this release. Installing the server does not automatically register it in every client or this chat.

For another operating system, run the equivalent optional environment setup from `src/cuerove/`. That platform setup has not been tested here; the current validated environment is Windows with Python 3.13.

## Connect Codex or Claude

CueRove exposes tools to an agent, rather than requiring the agent to click through the interface. The examples below are for local clients that support stdio MCP. Replace `C:/path/to/CueRove` with your actual installation folder and use the API port shown in CueRove; the default is `8510`. Keep the application and its local API running.

### Codex CLI

After installing the optional adapter, register its Python command:

```powershell
codex mcp add cuerove -- "C:/path/to/CueRove/src/cuerove/.mcp-venv/Scripts/python.exe" "C:/path/to/CueRove/src/cuerove/mcp_server.py" --port 8510
```

Follow your client's reload or new-session flow, then ask the agent to call `cuerove_status` and `cuerove_list_videos`. The command shape was checked against the installed Codex CLI help. [Official Codex MCP guidance](https://developers.openai.com/codex/mcp/).

### Claude Code

Register the same local process with Claude Code's stdio transport:

```powershell
claude mcp add --transport stdio cuerove -- "C:/path/to/CueRove/src/cuerove/.mcp-venv/Scripts/python.exe" "C:/path/to/CueRove/src/cuerove/mcp_server.py" --port 8510
```

Open `/mcp` in Claude Code to inspect the connection. Client/project scope and approvals follow Claude Code's settings. [Official Claude Code MCP guidance](https://code.claude.com/docs/en/mcp).

### Claude Desktop and JSON-based clients

Use CueRove's downloaded configuration. For Claude Desktop, open its developer configuration and merge the `cuerove` entry into your existing `mcpServers` object without replacing other connections. A Windows example is:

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

Reload the client as its instructions require, then check `cuerove_status`. Other clients may use a different configuration wrapper while launching the same command/arguments. [Official local-server connection guide](https://modelcontextprotocol.io/docs/develop/connect-local-servers).

To permit visual preparation and clip export, enable **Include preparation and clip-export tools** when generating CueRove's configuration, or append `--allow-writes` to the command/argument list. Speech/sound indexes still need preparation in CueRove. If your backend uses a custom data folder, also pass `--data-dir` with that same folder so the adapter can read its local API token.

The adapter has real SDK protocol tests; these client examples do not claim end-to-end testing in every Codex or Claude version. Remote-only clients need a different deployment, which this preview does not provide.

## Things to ask a connected agent

- “List my saved video collections and which recordings are prepared.”
- “Search the prepared recordings for someone shaking hands and show the source timestamps.”
- “Find where someone says 'the meeting starts now'.”
- “Show my saved bookmarks.”
- With export tools enabled: “Export a five-second clip around this selected result.”

The agent chooses among CueRove's documented tools. Returned candidates still require review; an agent's explanation does not make an uncertain result correct. Original videos remain local, while your agent provider may process returned names, transcript excerpts and notes.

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
./src/cuerove/.mcp-venv/Scripts/python.exe -m unittest discover -s tests -p "test_mcp*.py" -v
./src/cuerove/.mcp-venv/Scripts/python.exe -m pip check
```

The measured optional runtime is approximately 70 MB; model storage remains approximately 4.83 GB. Model files, environments, tokens and private media are excluded from the source ZIP. Setup installs software only; no GitHub upload is performed.

References: [official Python SDK](https://github.com/modelcontextprotocol/python-sdk), [stdio transport](https://py.sdk.modelcontextprotocol.io/run/), [tool definitions and annotations](https://py.sdk.modelcontextprotocol.io/servers/tools/). The SDK retains its MIT license.

For a source checkout, the commands above run from the repository root. An installed Windows preview keeps its runtime files in the chosen application folder; use that actual folder or the configuration generated by the app.
