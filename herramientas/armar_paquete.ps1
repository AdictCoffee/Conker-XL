# Genera el ZIP de Releases a partir de la ROM y la compilación de prueba local.
param(
    [Parameter(Mandatory)][string]$Version,
    [Parameter(Mandatory)][string]$Rom,
    [Parameter(Mandatory)][string]$NativeTest,
    [Parameter(Mandatory)][string]$ExeOficial,
    [Parameter(Mandatory)][string]$ModJson
)
$ErrorActionPreference = 'Stop'
python -X utf8 (Join-Path $PSScriptRoot 'hacer_receta.py') $Version $Rom $NativeTest $ExeOficial $ModJson
if ($LASTEXITCODE -ne 0) { throw 'No se pudo generar el ZIP de Conker XL.' }
