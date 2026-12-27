$ErrorActionPreference = 'Stop'
$mcpFolder = $PSScriptRoot
$mcpPython = Join-Path $mcpFolder '.mcp-venv/Scripts/python.exe'
if (-not (Test-Path -LiteralPath $mcpPython)) {
    python -m venv (Join-Path $mcpFolder '.mcp-venv')
    if ($LASTEXITCODE -ne 0) { throw 'Could not create the optional MCP environment. Install Python 3.11 or newer.' }
}
& $mcpPython -m pip install --no-cache-dir -r (Join-Path $mcpFolder 'requirements-mcp.txt')
if ($LASTEXITCODE -ne 0) { throw 'MCP setup did not finish.' }
Write-Output 'MCP connection installed. Start CueRove and its local API, then add the generated configuration to your MCP client.'
& $mcpPython (Join-Path $mcpFolder 'mcp_server.py') --print-config
