param([switch]$NoBrowser)
& (Join-Path $PSScriptRoot "Start-LocalApp.ps1") -NoBrowser:$NoBrowser
