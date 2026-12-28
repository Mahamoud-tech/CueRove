# Using CueRove

This guide describes the Windows preview. Older reports describe experiments and superseded behavior; start here for current operation.

## Install and launch

### Download the Windows installer

Open [CueRove releases](https://github.com/Mahamoud-tech/CueRove/releases) and select the latest preview. Download `CueRove-Setup-Preview.exe`; `SHA256SUMS.txt` records its checksum. Run the installer and choose separate application and model-storage folders. Draft releases remain private until the maintainer publishes them.

The release installer is the normal download. [Actions build artifacts](https://github.com/Mahamoud-tech/CueRove/actions/workflows/windows-preview.yml) are an alternative for development: they require GitHub sign-in and expire after 30 days. The automatically generated source archive is not the Windows installer.

Only Windows x64 is built and validated. macOS/Linux packaging and end-to-end support remain future work; Python dependencies alone do not establish platform compatibility.

The Windows installer preview includes Python 3.13. Choose a dedicated application folder and separate model-storage folder. First-run setup downloads selected dependencies/models and reuses completed downloads when resumed. The installer is unsigned. The released installer passed a noninteractive fresh hosted Windows setup with new dependency/model downloads and model-loading/server checks; additional user hardware, interactive wizard behavior and CUDA remain unverified.

Source checkouts need 64-bit Windows and Python 3.13. Run these wrappers from the repository root:

```powershell
./Setup.ps1
./Setup-Speech.ps1
./Start.ps1
```

Open http://127.0.0.1:8501 by default. **CueRove.exe** opens the local browser workspace. Initial setup needs internet access. Main and speech environments are separate.

Core model weights total about 4.833 GB. An earlier full core installed-runtime estimate was about 6.62 GB excluding imported recordings and prepared data. These are development measurements, not a guaranteed clean-install budget. Optional Explore adds approximately 2.03 GB of weights; OCR has a separate optional runtime. Keep additional free space for setup and derived media.

CPU inference can take minutes. Visual CUDA requires compatible PyTorch/drivers; the normal installer prepares a CPU runtime. Speech uses CPU int8. Final hardware requirements need measured clean-machine results.

## Import and prepare

Use **Import footage** or the import area in **Library**. Browser uploads accept up to five MP4, MOV, AVI or MKV files: 200 MB each, 500 MB combined and ten minutes per video. H.264 MP4 is preferable for browser playback.

Folder imports reference original files rather than copying them. They accept up to 200 files per import; saved recordings support up to 2 GiB and sixty minutes. Preparation can recover after interruption. Moving a referenced original makes it unavailable until restored or imported again.

Choose **Prepare videos** before visual search. This creates searchable data; an unprepared status alone does not mean the file is damaged. Speech and sound have separate preparation paths.

## Search

Select recordings under **Search in**, choose the mode, enter your query and choose **Find moments**.

- **Visual:** scene/action descriptions, reference images and moment similarity using VideoPrism. Capitalization is normalized without rewriting the user's description as a special keyword.
- **Speech:** recognized spoken words, ignoring case and punctuation. Prepare speech when prompted; source/model/language determine cached transcripts.
- **Meaning:** English transcript paraphrases using MiniLM.
- **Sound:** environmental audio descriptions using CLAP, rather than literal spoken words.
- **Combined:** merged visual/transcript candidates. Explicit required conditions give a stricter workflow than combined ranking alone.

Equivalent descriptions and broadened search are explicit controls. They cannot make a missed event certain. Result categories distinguish stronger candidates from more possibilities. Scores are rankings, not calibrated probabilities.

## Review and export

Use **Review moment**. The player retains the complete recording and highlights the selected interval. Use the jump control to return to it or watch surrounding context.

**Download video clip** saves the selected range as an MP4 from the matching original. **Adjust clip times** uses minutes:seconds; apply changes before exporting. JSON contains search details/bookmarks; SRT contains subtitles.

Save Correct/Wrong/Unsure feedback and notes locally. Feedback does not train the models. Bookmarks support clip collections and editor-sequence exports. Face groups represent automatic appearances and may contain duplicates or errors; they do not establish identity and can be corrected manually.

## Optional features

**Explore** is experimental: action-description tests failed. It is separate from normal retrieval and does not restore the retired yes/no checker. **Screen text** requires optional OCR and can misread text.

**MCP** shares the existing local backend through local stdio. It is read-only by default; preparation/export tools require explicit enablement. It does not load another model. [MCP setup](mcp.md).

## Privacy and storage

The app binds to localhost and has no public-service accounts or multi-user isolation. Core media processing is local. Setup downloads packages/models from their providers.

Uploaded bytes are held in the session and temporary files. Samples, previews, vectors, transcripts, playback conversions, exports, feedback and library data can persist under `src/cuerove/data/` in a source checkout (or `data/` in an installed copy). Referenced originals are not modified. Removing a library entry does not promise erasure of all prepared material. Stop the app and review derived-data locations before removing anything; preserve originals.

Models use the configured storage folder or the source checkout's existing data locations. The rename does not move caches. Preferred environment settings are `CUEROVE_MODEL_HOME` and `CUEROVE_DATA_HOME`; old `CUESEEK_*` names remain supported. Hidden `.cueseek-install.json` and `cueseek-provenance.json` deliberately keep their spelling for compatibility.

The local API uses a token: keep it private. MCP clients receive selected names, transcript excerpts and bookmark notes; their chosen provider may process that text. The MCP server itself does not upload video files.

Private media, transcripts, API tokens, model weights and runtimes do not belong in the source repository. See [security](../SECURITY.md) and the [dependency audit](testing.md).

## Limitations and help

Brief actions and visually similar motions can be missed/confused. Recognition, timing, meaning search, face grouping and OCR can be wrong. Non-English recognition has not been broadly benchmarked. Review candidates before relying on them.

Read [troubleshooting](troubleshooting.md). Reports should include mode, exact query, expected interval, app version and hardware without private footage, transcripts, tokens or full personal paths.
