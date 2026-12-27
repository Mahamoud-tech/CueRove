param([string]$SourcePackage=(Join-Path $PSScriptRoot '../CueRove-GitHub-Ready.zip'),[string]$Output=(Join-Path $PSScriptRoot '../CueRove-Setup-Preview.exe'))
$ErrorActionPreference='Stop'
$source=(Resolve-Path -LiteralPath $SourcePackage).Path
$outputPath=[IO.Path]::GetFullPath($Output)
$buildFolder=Join-Path ([IO.Path]::GetTempPath()) ('cuerove-build-'+[Guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $buildFolder | Out-Null
Copy-Item -LiteralPath $source -Destination (Join-Path $buildFolder 'CueRove-Source.zip')
Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'Install-CueRove.ps1') -Destination $buildFolder
Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'release_install.py') -Destination $buildFolder
$runtime=Join-Path $PSScriptRoot '../runtime/CueRove-Python.zip'
if (-not (Test-Path -LiteralPath $runtime)) {throw 'Build the pinned runtime first: python build_runtime.py'}
Copy-Item -LiteralPath $runtime -Destination $buildFolder
Copy-Item -LiteralPath ([IO.Path]::ChangeExtension($runtime,'.json')) -Destination $buildFolder
Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'assets/cuerove.ico') -Destination (Join-Path $buildFolder 'CueRove.ico')
$framework=Join-Path $env:WINDIR 'Microsoft.NET/Framework64/v4.0.30319'
$compiler=Join-Path $framework 'csc.exe'
if (-not (Test-Path -LiteralPath $compiler)) {throw 'The Windows .NET Framework compiler is unavailable on this build machine.'}
$launcher=Join-Path $buildFolder 'CueRove-Launcher.exe'
$references=@(('/reference:'+(Join-Path $framework 'System.Windows.Forms.dll')),('/reference:'+(Join-Path $framework 'System.Drawing.dll')),('/reference:'+(Join-Path $framework 'System.Core.dll')),('/reference:'+(Join-Path $framework 'System.Management.dll')),('/reference:'+(Join-Path $framework 'System.Web.Extensions.dll')),('/reference:'+(Join-Path $framework 'Microsoft.CSharp.dll')))
& $compiler /nologo /target:winexe /optimize+ /debug- ('/out:'+$launcher) ('/win32icon:'+(Join-Path $buildFolder 'CueRove.ico')) @references (Join-Path $PSScriptRoot 'desktop_launcher.cs') (Join-Path $PSScriptRoot 'windows_runtime.cs')
if ($LASTEXITCODE -ne 0) {throw 'Launcher compilation failed.'}
Copy-Item -LiteralPath $launcher -Destination (Join-Path $PSScriptRoot 'CueRove.exe') -Force
$setupWindow=Join-Path $buildFolder 'CueRove-SetupWindow.exe'
& $compiler /nologo /target:winexe /optimize+ /debug- ('/out:'+$setupWindow) ('/win32icon:'+(Join-Path $buildFolder 'CueRove.ico')) @references ('/reference:'+(Join-Path $framework 'System.IO.Compression.dll')) ('/reference:'+(Join-Path $framework 'System.IO.Compression.FileSystem.dll')) (Join-Path $PSScriptRoot 'setup_window.cs') (Join-Path $PSScriptRoot 'windows_runtime.cs')
if ($LASTEXITCODE -ne 0) {throw 'Setup window compilation failed.'}
Copy-Item -LiteralPath $setupWindow -Destination (Join-Path $PSScriptRoot 'CueRove-Setup.exe') -Force
$payload=Join-Path $buildFolder 'payload.zip'
Compress-Archive -LiteralPath @((Join-Path $buildFolder 'CueRove-Source.zip'),(Join-Path $buildFolder 'Install-CueRove.ps1'),(Join-Path $buildFolder 'release_install.py'),(Join-Path $buildFolder 'CueRove-Python.zip'),(Join-Path $buildFolder 'CueRove-Python.json'),(Join-Path $buildFolder 'CueRove.ico'),$launcher,$setupWindow) -DestinationPath $payload
& $compiler /nologo /target:winexe /optimize+ /debug- ('/win32icon:'+(Join-Path $buildFolder 'CueRove.ico')) ('/out:'+$outputPath) ('/resource:'+$payload+',cuerove.payload') ('/reference:'+(Join-Path $framework 'System.IO.Compression.dll')) ('/reference:'+(Join-Path $framework 'System.Windows.Forms.dll')) (Join-Path $PSScriptRoot 'installer_bootstrap.cs')
if ($LASTEXITCODE -ne 0 -or -not (Test-Path -LiteralPath $outputPath)) {throw 'Installer compilation failed.'}
Write-Output $outputPath
