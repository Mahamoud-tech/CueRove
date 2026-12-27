[CmdletBinding(SupportsShouldProcess=$true)]
param()
$ErrorActionPreference='Stop'
$applicationRoot=[IO.Path]::GetFullPath($PSScriptRoot)
$markerPath=Join-Path $applicationRoot '.cueseek-install.json'
if (-not (Test-Path -LiteralPath $markerPath)) { throw 'This folder is not a registered CueRove installation.' }
$manifest=Get-Content -LiteralPath $markerPath -Raw | ConvertFrom-Json
if ($manifest.application -notin @('CueRove','CueSeek') -or $applicationRoot -eq [IO.Path]::GetPathRoot($applicationRoot)) { throw 'Unsafe application folder.' }
Write-Output 'Removing CueRove program files. Model storage, recordings, feedback and prepared data are preserved.'
foreach ($relative in $manifest.owned_files) {
    $target=[IO.Path]::GetFullPath((Join-Path $applicationRoot $relative))
    if (-not $target.StartsWith($applicationRoot+[IO.Path]::DirectorySeparatorChar,[StringComparison]::OrdinalIgnoreCase)) { throw 'Unsafe uninstall file entry.' }
    if ((Test-Path -LiteralPath $target -PathType Leaf) -and $PSCmdlet.ShouldProcess($target,'Remove installed application file')) { Remove-Item -LiteralPath $target }
}
foreach ($name in @('.venv','.speech-venv','.mcp-venv','.ocr-venv','.python')) {
    $target=[IO.Path]::GetFullPath((Join-Path $applicationRoot $name))
    if (-not $target.StartsWith($applicationRoot+[IO.Path]::DirectorySeparatorChar,[StringComparison]::OrdinalIgnoreCase)) { throw 'Unsafe runtime folder.' }
    if (Test-Path -LiteralPath $target) {
        $item=Get-Item -LiteralPath $target
        if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'A runtime folder is linked elsewhere; remove that link manually.' }
        if ($PSCmdlet.ShouldProcess($target,'Remove generated application runtime')) { Remove-Item -LiteralPath $target -Recurse }
    }
}
Write-Output ('Your preserved model folder is: '+$manifest.model_home)
$registry='HKCU:/Software/Microsoft/Windows/CurrentVersion/Uninstall/CueRove'
if (Test-Path -LiteralPath $registry) {
    $entry=Get-ItemProperty -LiteralPath $registry
    if ($entry.InstallLocation -eq $applicationRoot -and $PSCmdlet.ShouldProcess($registry,'Remove this installation registration')) {Remove-Item -LiteralPath $registry}
}
$shell=New-Object -ComObject WScript.Shell
foreach ($shortcutPath in @((Join-Path ([Environment]::GetFolderPath('Desktop')) 'CueRove.lnk'),(Join-Path ([Environment]::GetFolderPath('Programs')) 'CueRove/CueRove.lnk'))) {
    if (Test-Path -LiteralPath $shortcutPath) {
        $shortcut=$shell.CreateShortcut($shortcutPath)
        if ($shortcut.WorkingDirectory -eq $applicationRoot -and $PSCmdlet.ShouldProcess($shortcutPath,'Remove this installation shortcut')) {Remove-Item -LiteralPath $shortcutPath}
    }
}
