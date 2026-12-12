$ErrorActionPreference = 'Stop'
# Instala y abre la copia v13 de 224 (su propio lanzador) y, en otra ventana, arranca
# el capturador de solo lectura, que espera a que empiece una partida RAPTOR.
$v12 = Split-Path -Parent $PSScriptRoot
$capturer = Join-Path $PSScriptRoot 'capturar_prueba_v12.py'
$python = (Get-Command python -ErrorAction Stop).Source

& $python -X utf8 $capturer --self-test | Out-Null
if ($LASTEXITCODE -ne 0) { throw 'La autoprueba del capturador fallÃ³; no se abre el juego.' }

& (Join-Path $v12 'JUGAR_RAPTOR128_EXPERIMENTAL.ps1')
$run = Get-Content -LiteralPath (Join-Path $v12 'native-roster128-run.json') -Raw | ConvertFrom-Json
if (-not $run.pid) { throw 'El lanzador no registrÃ³ el PID del juego.' }

$q = { param($s) "'" + ($s -replace "'", "''") + "'" }
$command = "& $(& $q $python) -X utf8 $(& $q $capturer) --pid $($run.pid) --duracion 600; " +
           "Write-Host ''; Write-Host 'Captura terminada. Puedes cerrar esta ventana.'"
Start-Process -FilePath 'powershell.exe' -WorkingDirectory $PSScriptRoot `
    -ArgumentList @('-NoExit', '-ExecutionPolicy', 'Bypass', '-Command', $command)

Write-Output ''
Write-Output "Juego v13i (224) abierto (PID $($run.pid)). El capturador espera en la otra ventana."
Write-Output 'Entra en MULTI > RAPTOR, sube TOTAL hasta 224 (179/45), objetivo 100, y juega 10 minutos.'
Write-Output 'Cuando veas algo raro, pulsa ENTER en la ventana del capturador.'
