param([string]$Destination,[string]$ModelHome,[string]$Features='visual,speech,meaning,sound,faces',[switch]$NonInteractive,[switch]$Prepare,[switch]$FilesOnly)
$ErrorActionPreference='Stop'
$installerRoot=$PSScriptRoot
function Install-CueRoveFiles([string]$AppPath,[string]$ModelsPath,[string]$Selection) {
    $AppPath=[IO.Path]::GetFullPath($AppPath)
    if ((Test-Path -LiteralPath $AppPath) -and (Get-ChildItem -LiteralPath $AppPath -Force | Select-Object -First 1) -and -not (Test-Path -LiteralPath (Join-Path $AppPath '.cueseek-install.json'))) {throw 'Choose an empty application folder or your existing CueRove installation.'}
    $privatePython=Join-Path $AppPath '.python/python.exe'
    $pythonCommand=$null
    if (Test-Path -LiteralPath $privatePython) {
        & $privatePython -I -c "import sys,struct;raise SystemExit(0 if sys.version_info[:2]==(3,13) and struct.calcsize('P')==8 else 1)"
        if ($LASTEXITCODE -eq 0) {$pythonCommand=$privatePython}
    }
    if (-not $pythonCommand) {
        $runtimeZip=Join-Path $installerRoot 'CueRove-Python.zip'
        $runtimeInfo=Get-Content -LiteralPath (Join-Path $installerRoot 'CueRove-Python.json') -Raw | ConvertFrom-Json
        if ((Get-FileHash -LiteralPath $runtimeZip -Algorithm SHA256).Hash -ne $runtimeInfo.sha256) {throw 'The bundled runtime did not pass its integrity check. Download setup again.'}
        $runtimeFolder=Join-Path $installerRoot ('python-runtime-'+[Guid]::NewGuid().ToString('N'))
        Expand-Archive -LiteralPath $runtimeZip -DestinationPath $runtimeFolder
        $pythonCommand=Join-Path $runtimeFolder 'python.exe'
        & $pythonCommand -I -c "import sys,struct,venv,ensurepip,ssl;raise SystemExit(0 if sys.version_info[:2]==(3,13) and struct.calcsize('P')==8 else 1)"
        if ($LASTEXITCODE -ne 0) {throw 'The bundled runtime could not start on this computer. CueRove requires 64-bit Windows.'}
    }
    & $pythonCommand (Join-Path $installerRoot 'release_install.py') --package (Join-Path $installerRoot 'CueRove-Source.zip') --destination $AppPath --model-home $ModelsPath --features $Selection
    if ($LASTEXITCODE -ne 0) { throw 'Installation did not finish. Choose an empty application folder or an existing CueRove installation.' }
    if ($runtimeFolder) {
        if (Test-Path -LiteralPath (Join-Path $AppPath '.python')) {throw 'The private runtime needs repair. Preserve your data and remove the .python folder before reinstalling.'}
        Copy-Item -LiteralPath $runtimeFolder -Destination (Join-Path $AppPath '.python') -Recurse
    }
    $firstRunPath=Join-Path $AppPath 'first-run.json'
    $firstRun=Get-Content -LiteralPath $firstRunPath -Raw | ConvertFrom-Json
    $firstRun.python_executable=$privatePython
    [IO.File]::WriteAllText($firstRunPath,($firstRun | ConvertTo-Json),(New-Object Text.UTF8Encoding($false)))
    Copy-Item -LiteralPath (Join-Path $installerRoot 'CueRove-Launcher.exe') -Destination (Join-Path $AppPath 'CueRove.exe') -Force
    $markerPath=Join-Path $AppPath '.cueseek-install.json'
    $marker=Get-Content -LiteralPath $markerPath -Raw | ConvertFrom-Json
    $marker.owned_files=@($marker.owned_files)+@('CueRove.exe')
    [IO.File]::WriteAllText($markerPath,($marker | ConvertTo-Json -Depth 4),(New-Object Text.UTF8Encoding($false)))
    if ($FilesOnly) {return}
    $iconPath=Join-Path $AppPath 'assets/cuerove.ico'
    $shortcutShell=New-Object -ComObject WScript.Shell
    $shortcut=$shortcutShell.CreateShortcut((Join-Path ([Environment]::GetFolderPath('Desktop')) 'CueRove.lnk'))
    $shortcut.TargetPath=Join-Path $AppPath 'CueRove.exe';$shortcut.Arguments='';$shortcut.IconLocation=$iconPath+',0';$shortcut.WorkingDirectory=$AppPath;$shortcut.WindowStyle=1;$shortcut.Save()
    $menu=Join-Path ([Environment]::GetFolderPath('Programs')) 'CueRove';New-Item -ItemType Directory -Force -Path $menu | Out-Null
    $menuShortcut=$shortcutShell.CreateShortcut((Join-Path $menu 'CueRove.lnk'));$menuShortcut.TargetPath=$shortcut.TargetPath;$menuShortcut.Arguments=$shortcut.Arguments;$menuShortcut.IconLocation=$shortcut.IconLocation;$menuShortcut.WorkingDirectory=$AppPath;$menuShortcut.WindowStyle=1;$menuShortcut.Save()
    $registry='HKCU:/Software/Microsoft/Windows/CurrentVersion/Uninstall/CueRove'
    New-Item -Path $registry -Force | Out-Null
    New-ItemProperty -Path $registry -Name DisplayName -Value 'CueRove Preview' -Force | Out-Null
    New-ItemProperty -Path $registry -Name InstallLocation -Value $AppPath -Force | Out-Null
    New-ItemProperty -Path $registry -Name DisplayVersion -Value '0.2.0-preview.3' -Force | Out-Null
    New-ItemProperty -Path $registry -Name DisplayIcon -Value $iconPath -Force | Out-Null
    New-ItemProperty -Path $registry -Name UninstallString -Value ('powershell.exe -NoProfile -File "'+(Join-Path $AppPath 'Uninstall-CueRove.ps1')+'"') -Force | Out-Null
}
if ($NonInteractive) {
    if (-not $Destination -or -not $ModelHome) { throw 'Noninteractive setup requires application and model folders.' }
    Install-CueRoveFiles $Destination $ModelHome $Features
    if ($Prepare) { & (Join-Path $Destination '.python/python.exe') (Join-Path $Destination 'setup_worker.py'); if ($LASTEXITCODE -ne 0) { throw 'First-run setup needs attention.' } }
    exit
}
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
$form=New-Object Windows.Forms.Form;$form.Text='Install CueRove';$form.ClientSize=New-Object Drawing.Size(620,405);$form.StartPosition='CenterScreen';$form.FormBorderStyle='FixedDialog';$form.MaximizeBox=$false
$form.Icon=New-Object Drawing.Icon((Join-Path $installerRoot 'CueRove.ico'))
$heading=New-Object Windows.Forms.Label;$heading.Text='CueRove';$heading.Font=New-Object Drawing.Font('Segoe UI',21,[Drawing.FontStyle]::Bold);$heading.SetBounds(24,18,560,42);$form.Controls.Add($heading)
$description=New-Object Windows.Forms.Label;$description.Text='Choose your folders. Models stay separate from the application and are preserved when you remove it.';$description.SetBounds(24,66,570,42);$form.Controls.Add($description)
function Add-FolderField([string]$Title,[int]$Top,[string]$Initial) {
    $label=New-Object Windows.Forms.Label;$label.Text=$Title;$label.SetBounds(24,$Top,500,22);$form.Controls.Add($label)
    $field=New-Object Windows.Forms.TextBox;$field.Text=$Initial;$field.SetBounds(24,($Top+24),490,26);$form.Controls.Add($field)
    $browse=New-Object Windows.Forms.Button;$browse.Text='Browse';$browse.SetBounds(526,($Top+23),72,27);$form.Controls.Add($browse)
    $browse.Add_Click({$dialog=New-Object Windows.Forms.FolderBrowserDialog;if ($dialog.ShowDialog() -eq 'OK') {$field.Text=$dialog.SelectedPath}}.GetNewClosure())
    return $field
}
$applicationField=Add-FolderField 'Application folder' 115 (Join-Path $env:LOCALAPPDATA 'Programs/CueRove')
$modelField=Add-FolderField 'Model storage folder' 180 (Join-Path $env:LOCALAPPDATA 'CueRove/Models')
$profile=New-Object Windows.Forms.ComboBox;$profile.DropDownStyle='DropDownList';$profile.Items.AddRange(@('Full search set â€” models about 4.83 GB','Visual search only â€” model about 0.99 GB'));$profile.SelectedIndex=0;$profile.SetBounds(24,255,574,27);$form.Controls.Add($profile)
$note=New-Object Windows.Forms.Label;$note.Text='Python is included. First-run setup downloads the selected search components; internet is required. This is an unsigned preview installer for 64-bit Windows.';$note.SetBounds(24,294,574,44);$form.Controls.Add($note)
$install=New-Object Windows.Forms.Button;$install.Text='Install and open first-run setup';$install.SetBounds(290,350,308,34);$form.Controls.Add($install)
$install.Add_Click({
    try {
        $install.Enabled=$false;$form.Refresh()
        $selection=if ($profile.SelectedIndex -eq 0) {'visual,speech,meaning,sound,faces'} else {'visual'}
        Install-CueRoveFiles $applicationField.Text $modelField.Text $selection
        Start-Process powershell.exe -ArgumentList @('-NoProfile','-File',('"'+(Join-Path $applicationField.Text 'First-Run-CueRove.ps1')+'"')) -WindowStyle Hidden
        $form.Close()
    } catch {[Windows.Forms.MessageBox]::Show($_.Exception.Message,'CueRove setup');$install.Enabled=$true}
})
[void]$form.ShowDialog()
