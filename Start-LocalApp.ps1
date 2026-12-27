param([switch]$NoBrowser)
$ErrorActionPreference='Stop'
$appFolder=$PSScriptRoot;$appPython=Join-Path $appFolder '.venv/Scripts/python.exe';$scriptPath=Join-Path $appFolder 'app.py'
$firstRun=Join-Path $appFolder 'first-run.json'
if ((Test-Path -LiteralPath $firstRun) -and ((Get-Content -LiteralPath $firstRun -Raw | ConvertFrom-Json).status -ne 'ready')) {
    Start-Process powershell.exe -ArgumentList @('-NoProfile','-File',('"'+(Join-Path $appFolder 'First-Run-CueRove.ps1')+'"')) -WindowStyle Hidden
    exit
}
if (-not (Test-Path -LiteralPath $appPython)) { throw 'Run first-run setup or Setup.ps1 before launching CueRove.' }
$runtime=Join-Path $appFolder '.runtime';New-Item -ItemType Directory -Force -Path $runtime | Out-Null
$statePath=Join-Path $runtime 'server.json'
function Is-CueRoveProcess([int]$ProcessId) {
    $record=Get-CimInstance Win32_Process -Filter ('ProcessId='+$ProcessId) -ErrorAction SilentlyContinue
    return $record -and $record.CommandLine -and $record.CommandLine.Replace('/','\').IndexOf($appFolder.Replace('/','\'),[StringComparison]::OrdinalIgnoreCase) -ge 0
}
$port=$null
if (Test-Path -LiteralPath $statePath) {
    try {
        $saved=Get-Content -LiteralPath $statePath -Raw | ConvertFrom-Json
        $connection=Get-NetTCPConnection -LocalPort $saved.port -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1
        if ($connection -and (Is-CueRoveProcess $connection.OwningProcess)) {$port=[int]$saved.port}
    } catch {}
}
if (-not $port) {
    foreach ($candidate in 8501..8520) {
        $connection=Get-NetTCPConnection -LocalPort $candidate -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1
        if ($connection -and (Is-CueRoveProcess $connection.OwningProcess)) {$port=$candidate;break}
        if (-not $connection) {$port=$candidate;break}
    }
    if (-not $port) {throw 'No local app port is available. Close unused CueRove windows and try again.'}
    $listener=Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue
    if (-not $listener) {
        Start-Process -FilePath $appPython -ArgumentList @('-m','streamlit','run',('"'+$scriptPath+'"'),'--server.address','127.0.0.1','--server.port',$port,'--browser.gatherUsageStats','false') -WorkingDirectory $appFolder -WindowStyle Hidden -RedirectStandardOutput (Join-Path $runtime 'server.log') -RedirectStandardError (Join-Path $runtime 'server-errors.log') | Out-Null
    }
}
$ready=$false;$url='http://127.0.0.1:'+$port
for ($attempt=0;$attempt -lt 60;$attempt++) {
    try {
        $response=Invoke-WebRequest -Uri ($url+'/_stcore/health') -TimeoutSec 2 -UseBasicParsing
        $listener=Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1
        if ($response.StatusCode -eq 200 -and $listener -and (Is-CueRoveProcess $listener.OwningProcess)) {$ready=$true;break}
    } catch {}
    Start-Sleep -Milliseconds 500
}
if (-not $ready) {throw ('CueRove could not start. Reopen first-run setup or check '+(Join-Path $runtime 'server-errors.log'))}
@{port=$port;pid=$listener.OwningProcess;url=$url} | ConvertTo-Json | Set-Content -LiteralPath $statePath -Encoding UTF8
if (-not $NoBrowser) {Start-Process $url}
Write-Output $url
