param([switch]$MCP)
$ErrorActionPreference='Stop'
$repo=Split-Path -Parent $PSScriptRoot
$runtime=Join-Path $repo 'src/cuerove'
$environmentFolder=if($MCP){'.mcp-venv'}else{'.venv'}
$python=Join-Path $runtime ($environmentFolder+'/Scripts/python.exe')
if(-not (Test-Path -LiteralPath $python)){throw 'Run the corresponding setup script first.'}
$previousPythonPath=$env:PYTHONPATH
Push-Location -LiteralPath $repo
try {
    $env:PYTHONPATH=$runtime
    if($MCP){& $python -m unittest discover -s tests -p 'test_mcp*.py' -v}
    else {& $python -m unittest discover -s tests -p 'test_*.py' -v}
    if($LASTEXITCODE -ne 0){throw 'Application checks failed.'}
} finally {$env:PYTHONPATH=$previousPythonPath;Pop-Location}
