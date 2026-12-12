$ErrorActionPreference='Stop'
$taskRoot=$PSScriptRoot
$taskRelease=Get-Content -LiteralPath (Join-Path $taskRoot 'RELEASE_RAPTOR128.json') -Raw | ConvertFrom-Json
$taskBuild=Get-Content -LiteralPath (Join-Path $taskRoot 'native-roster128-build.json') -Raw | ConvertFrom-Json
$taskNumeric=Get-Content -LiteralPath (Join-Path $taskRoot 'native-numeric-options64-build.json') -Raw | ConvertFrom-Json
$taskCheck=Get-Content -LiteralPath (Join-Path $taskRoot 'raptor128-compiled-check.json') -Raw | ConvertFrom-Json
$taskStatus=Get-Content -LiteralPath (Join-Path $taskRoot 'raptor128-build-status.json') -Raw | ConvertFrom-Json
$taskEntries=Get-Content -LiteralPath (Join-Path $taskRoot 'native-current-entry-audit.json') -Raw | ConvertFrom-Json
if($taskStatus.result -ne 'PASSED' -or $taskCheck.result -ne 'PASSED' -or $taskCheck.mod_sha256 -ne $taskBuild.sha256 -or $taskStatus.mod_sha256 -ne $taskBuild.sha256){throw 'Missing current128 checks'}
if($taskEntries.short_entries.Count -ne 0 -or $taskEntries.mod_sha256 -ne $taskBuild.sha256){throw 'Unverified native entries'}
foreach($taskItem in $taskRelease.required_files.PSObject.Properties){
    $taskPath=Join-Path $taskRoot $taskItem.Name
    if((Get-FileHash -LiteralPath $taskPath).Hash.ToLower() -ne $taskItem.Value){throw "Changed release file: $($taskItem.Name)"}
}
if(Test-Path -LiteralPath (Join-Path $taskRoot 'native-test/conker_data/mods')){throw 'Legacy migration source must not contain mods'}
if(Test-Path -LiteralPath (Join-Path $taskRoot 'native-test/mods/conker_bot_diagnostics.nrm')){throw 'Old16 diagnostic found in experimental128'}
$taskExe=Join-Path $taskRoot 'native-test/ConkerRecomp.exe'
if(@(Get-Process ConkerRecomp -ErrorAction SilentlyContinue | Where-Object {$_.Path -eq $taskExe}).Count){throw 'Close this experimental copy before installing'}
Copy-Item -LiteralPath (Join-Path $taskRoot 'cbfd-native-source/mods/participant_vectors_roster64/build/conker_participant_vectors.nrm') -Destination (Join-Path $taskRoot 'native-test/mods/conker_participant_vectors.nrm')
Copy-Item -LiteralPath (Join-Path $taskRoot 'cbfd-native-source/mods/numeric_options64/build/conker_numeric_pilot.nrm') -Destination (Join-Path $taskRoot 'native-test/mods/conker_numeric_pilot.nrm')
$taskRun=[ordered]@{state='Installed224; game closed';pid=0;participants=224;teams=@(179,45);goal=100;mod_sha256=$taskBuild.sha256;numeric_sha256=$taskNumeric.sha256;gameplay_verified=$false;installed=(Get-Date).ToString('o')}
$taskRun | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $taskRoot 'native-roster128-run.json') -Encoding UTF8
$taskRun | ConvertTo-Json
