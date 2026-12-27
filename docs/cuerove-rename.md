# CueRove rename and private repository preparation

27 December 2026. CueSeek became CueRove at the owner's request.

## Changes

Updated the interface, browser title, setup/launcher windows, executable/script names, exported filenames, local API identity and MCP names/configuration. The README now leads with the product workflow; launch screenshots are deferred. Documentation navigation, issue forms and release gates support the private repository.

## Compatibility

Library data, model weights and provenance remain in their existing directories. Hidden `.cueseek-install.json` and `cueseek-provenance.json` names deliberately stay unchanged. The installer accepts earlier ownership markers and archive roots, updating the product field when reinstalled. Preferred `CUEROVE_MODEL_HOME`/`CUEROVE_DATA_HOME` settings retain the old environment names as fallbacks.

MCP tool/config names now use `cuerove`; existing clients should import a fresh configuration. The adapter shares the existing backend and adds no model weights.

## Validation

- Main suite: 195 checks run, 193 passed, two optional protocol checks skipped in that environment.
- Isolated MCP suite: all nine bridge/protocol checks passed, including those two protocol checks.
- Python undefined-name/import lint passed for the app and prepared source.
- Browser checks passed for the CueRove title/home control, Review-to-Library navigation, desktop rendering and 390px mobile overflow.
- Windows launcher, setup window and installer compiled; launcher product metadata is CueRove. The rebuilt launcher successfully started the local app.
- Desktop and Start Menu shortcuts now use CueRove. Earlier shortcuts are retained in a local backup.
- The initial 246-file repository tree matched the prepared package's Git file hashes before its branch update.

The full application was uploaded to the **private** [Mahamoud-tech/CueRove repository](https://github.com/Mahamoud-tech/CueRove) in [the source upload commit](https://github.com/Mahamoud-tech/CueRove/commit/fece2b725dd60b7046f087d928744681a4b6a1d0). The original README commit is preserved. No public release, hosting, collaborators or own-code license were added. Launch screenshots remain deferred. [Hosted checks](https://github.com/Mahamoud-tech/CueRove/actions).

These checks verify application behavior and packaging, not recognition accuracy. The installer remains unsigned; a second clean Windows computer remains untested.

## Hosted Windows path comparison correction

The first hosted application run completed all 195 checks but failed three assertions because its temporary folder used the Windows short spelling `RUNNER~1`, while the application correctly resolved the same location to `runneradmin`. Expected model locations and editor file URIs now resolve their paths before comparison. This preserves the storage, source-order and export assertions; no checks were skipped to obtain a pass. All eleven affected local installation/workflow checks passed after the correction. The separate hosted MCP job passed. Hosted application checks are rerun for the corrected tests.
