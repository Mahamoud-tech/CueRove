$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
python -m venv .speech-venv
if ($LASTEXITCODE -ne 0) { throw 'Could not create the speech environment.' }
& .\.speech-venv\Scripts\python.exe -m pip install -r speech-requirements.txt
if ($LASTEXITCODE -ne 0) { throw 'Speech installation failed.' }
