# CueRove rename and private repository preparation

27 December 2026. CueSeek became CueRove at the owner's request.

## Changes

Updated the interface, browser title, setup/launcher windows, executable/script names, exported filenames, local API identity and MCP names/configuration. The README now leads with the product workflow; launch screenshots are deferred. Documentation navigation, issue forms and release gates support the private repository.

## Compatibility

Library data, model weights and provenance remain in their existing directories. Hidden `.cueseek-install.json` and `cueseek-provenance.json` names deliberately stay unchanged. The installer accepts earlier ownership markers and archive roots, updating the product field when reinstalled. Preferred `CUEROVE_MODEL_HOME`/`CUEROVE_DATA_HOME` settings retain the old environment names as fallbacks.

MCP tool/config names now use `cuerove`; existing clients should import a fresh configuration. The adapter shares the existing backend and adds no model weights.

## Validation

Checks are in progress. Completed results and the final upload state will be recorded after verification. No public release or licensing choice is implied.
