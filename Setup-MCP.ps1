$ErrorActionPreference = 'Stop'
& (Join-Path $PSScriptRoot 'src/cuerove/Setup-MCP.ps1') @args
