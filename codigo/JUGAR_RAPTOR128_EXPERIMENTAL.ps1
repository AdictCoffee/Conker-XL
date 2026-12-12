$ErrorActionPreference='Stop'
& (Join-Path $PSScriptRoot 'INSTALAR_SIN_ABRIR.ps1')
$taskExe=Join-Path $PSScriptRoot 'native-test/ConkerRecomp.exe'
$taskProcess=Start-Process -FilePath $taskExe -WorkingDirectory (Join-Path $PSScriptRoot 'native-test') -ArgumentList '--seconds','86400' -WindowStyle Normal -PassThru -RedirectStandardOutput (Join-Path $PSScriptRoot 'raptor128-console.out') -RedirectStandardError (Join-Path $PSScriptRoot 'raptor128-console.err')
try { $taskProcess.PriorityClass='High' } catch { Write-Output "No se pudo subir la prioridad: $_" }
$taskRunPath=Join-Path $PSScriptRoot 'native-roster128-run.json'
$taskRun=Get-Content -LiteralPath $taskRunPath -Raw | ConvertFrom-Json
$taskRun.pid=$taskProcess.Id
$taskRun.state='Experimental224 running; gameplay unverified'
$taskRun | ConvertTo-Json | Set-Content -LiteralPath $taskRunPath -Encoding UTF8
Write-Output "RAPTOR224 experimental (v13i) abierto. En MULTI > RAPTOR sube TOTAL hasta 224 (179/45), objetivo 100."
