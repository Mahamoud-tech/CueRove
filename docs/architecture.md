# Architecture

Application code lives in `src/cuerove/`; regression tests live in `tests/`. Root PowerShell commands launch the source checkout. The Windows source package uses the same runtime code in a flat application folder.

| Area | Main modules |
|---|---|
| Interface | `app.py`, `studio.py`, `style.css` |
| Visual retrieval | `search_engine.py`, `videoprism_backend.py`, `video_decode.py` |
| Speech, meaning and sound | `speech.py`, `speech_worker.py`, `meaning_search.py`, `sound_search.py` |
| Library and review | `library_store.py`, `library.py`, `feedback.py`, `player_controls.py` |
| Media and exports | `media_tools.py`, `moment_bundle.py`, `editor_export.py` |
| Agent connection | `local_api.py`, `mcp_bridge.py`, `mcp_server.py` |
| Setup and Windows launcher | PowerShell setup scripts and C# launcher/setup sources |

The active visual model is VideoPrism; Whisper supplies speech transcripts, MiniLM handles English transcript meaning, CLAP handles sound descriptions and YuNet/SFace support face appearances. Explore and OCR are optional. Earlier retrieval/checker code remains for compatibility and regression coverage; normal search does not load the retired checker.

Source identities and cache versions keep results tied to their recording and model settings. Review/export preserves source timing. Feedback records human corrections rather than retraining models. [Storage and privacy](usage.md#privacy-and-storage) · [MCP](mcp.md).
