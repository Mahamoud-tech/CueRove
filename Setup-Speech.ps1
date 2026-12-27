$ErrorActionPreference = 'Stop'
& (Join-Path $PSScriptRoot 'src/cuerove/Setup-Speech.ps1') @args
