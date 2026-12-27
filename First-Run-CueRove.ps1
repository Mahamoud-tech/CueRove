$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
$setupRoot=$PSScriptRoot;$stateFile=Join-Path $setupRoot 'setup-state.json';$logFile=Join-Path $setupRoot 'setup.log';$firstRunFile=Join-Path $setupRoot 'first-run.json'
$configuration=Get-Content -LiteralPath $firstRunFile -Raw | ConvertFrom-Json
$form=New-Object Windows.Forms.Form;$form.Text='CueRove first-run setup';$form.ClientSize=New-Object Drawing.Size(620,390);$form.StartPosition='CenterScreen';$form.MaximizeBox=$false
$form.Icon=New-Object Drawing.Icon((Join-Path $setupRoot 'assets/cuerove.ico'))
$heading=New-Object Windows.Forms.Label;$heading.Text='Get CueRove ready';$heading.Font=New-Object Drawing.Font('Segoe UI',19,[Drawing.FontStyle]::Bold);$heading.SetBounds(22,18,570,38);$form.Controls.Add($heading)
$status=New-Object Windows.Forms.Label;$status.Text='Prepare the selected runtime and models. Completed downloads are reused when you resume setup.';$status.SetBounds(22,70,570,54);$form.Controls.Add($status)
$progress=New-Object Windows.Forms.ProgressBar;$progress.Style='Marquee';$progress.Visible=$false;$progress.SetBounds(22,130,570,18);$form.Controls.Add($progress)
$storage=New-Object Windows.Forms.Label;$storage.Text='Model folder: '+$configuration.model_home;$storage.SetBounds(22,158,570,38);$form.Controls.Add($storage)
$choices=@{}
$featureNames=@{visual='Visual search (~0.99 GB)';speech='Speech (~3.09 GB)';meaning='Meaning search (~0.09 GB)';sound='Sounds (~0.62 GB)';faces='Faces (~0.04 GB)';mcp='MCP connection (~0.07 GB runtime)'}
$featureIndex=0
foreach ($feature in @('visual','speech','meaning','sound','faces','mcp')) {
    $box=New-Object Windows.Forms.CheckBox;$box.Text=$featureNames[$feature];$box.Checked=$configuration.features -contains $feature
    if ($feature -eq 'visual') {$box.Checked=$true;$box.Enabled=$false}
    $box.SetBounds((22+($featureIndex%2)*285),(204+[math]::Floor($featureIndex/2)*29),285,27);$form.Controls.Add($box);$choices[$feature]=$box;$featureIndex++
}
$showDetails=New-Object Windows.Forms.CheckBox;$showDetails.Text='Show setup details';$showDetails.SetBounds(22,295,570,26);$form.Controls.Add($showDetails)
$details=New-Object Windows.Forms.TextBox;$details.Multiline=$true;$details.ReadOnly=$true;$details.ScrollBars='Vertical';$details.Visible=$false;$details.SetBounds(22,390,570,150);$form.Controls.Add($details)
$showDetails.Add_CheckedChanged({
    $details.Visible=$showDetails.Checked
    if ($showDetails.Checked) {$form.ClientSize=New-Object Drawing.Size(620,560)} else {$form.ClientSize=New-Object Drawing.Size(620,390)}
})
$prepare=New-Object Windows.Forms.Button;$prepare.Text='Prepare / resume setup';$prepare.SetBounds(22,330,255,35);$form.Controls.Add($prepare)
$launch=New-Object Windows.Forms.Button;$launch.Text='Launch CueRove';$launch.Enabled=$false;$launch.SetBounds(337,330,255,35);$form.Controls.Add($launch)
$prepare.Add_Click({
    $launch.Enabled=$false
    $configuration.features=@($choices.Keys | Where-Object {$choices[$_].Checked})
    [IO.File]::WriteAllText($firstRunFile,($configuration | ConvertTo-Json),(New-Object Text.UTF8Encoding($false)))
    $python=$configuration.python_executable
    $setupProcess=Start-Process -FilePath $python -ArgumentList ('"'+(Join-Path $setupRoot 'setup_worker.py')+'"') -WorkingDirectory $setupRoot -WindowStyle Hidden -RedirectStandardOutput $logFile -RedirectStandardError (Join-Path $setupRoot 'setup-errors.log') -PassThru
    $form.Tag=$setupProcess.Id;$prepare.Enabled=$false;$progress.Visible=$true
})
$launch.Add_Click({Start-Process powershell.exe -ArgumentList @('-NoProfile','-File',('"'+(Join-Path $setupRoot 'Launch-CueRove.ps1')+'"')) -WindowStyle Hidden;$form.Close()})
$timer=New-Object Windows.Forms.Timer;$timer.Interval=700
$timer.Add_Tick({
    try {
        if (Test-Path -LiteralPath $stateFile) {
            $state=Get-Content -LiteralPath $stateFile -Raw | ConvertFrom-Json
            if ($form.Tag -and $state.pid -ne [int]$form.Tag -and (Get-Process -Id ([int]$form.Tag) -ErrorAction SilentlyContinue)) {return}
            $status.Text=$state.detail
            $alive=if ($state.status -eq 'running') { [bool](Get-Process -Id $state.pid -ErrorAction SilentlyContinue) } else {$false}
            $progress.Visible=$alive;$prepare.Enabled=-not $alive
            foreach ($feature in $choices.Keys) {if ($feature -ne 'visual') {$choices[$feature].Enabled=-not $alive}}
            if ($state.status -eq 'ready') {$launch.Enabled=$true;$prepare.Enabled=$true;$prepare.Text='Apply choices / check setup'}
            elseif ($state.status -eq 'running' -and -not $alive) {$status.Text='Setup was interrupted. Choose Resume to continue; completed downloads are retained.'}
        }
        if ($showDetails.Checked -and (Test-Path -LiteralPath $logFile)) {$details.Text=(Get-Content -LiteralPath $logFile -Tail 12) -join "`r`n"}
    } catch {}
})
$timer.Start();[void]$form.ShowDialog();$timer.Stop();$timer.Dispose()
