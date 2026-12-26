# Cenários de OTA no Windows com o Setup recém-gerado e o programa instalado (mesmos do PT2VHF SAT Tool).
#   Simulate: um "app" falso abre o apply-update.ps1 como filho e sai; o Setup /OTA instala e o programa reabre.
#   Real:     o próprio programa instalado aplica a si mesmo o Setup pelo caminho do OTA.
#   Double:   outra cópia aberta (segura o AppMutex) e dois atualizadores ao mesmo tempo.
#   Legacy:   o atualizador publicado numa versão antiga (-LegacyHelper) instala o Setup novo, com outra cópia aberta.
#   Missing:  pacote ausente falha sem alterar a instalação.
param(
    [Parameter(Mandatory)][string]$Version,
    [Parameter(Mandatory)][string]$Dir,
    [Parameter(Mandatory)][ValidateSet('Simulate', 'Real', 'Double', 'Legacy', 'Missing')][string]$Scenario,
    [string]$LegacyHelper = ''
)
$ErrorActionPreference = 'Stop'
$exe = Join-Path $Dir 'PT2VHF-SDR-Tool.exe'
$setup = (Resolve-Path (Join-Path $PSScriptRoot "..\dist\PT2VHF-SDR-Tool-v$Version-Win11-x64-Setup.exe")).Path
if (-not (Test-Path -LiteralPath $exe)) { throw "Programa instalado não encontrado: $exe" }
$work = Join-Path $env:TEMP "sdr ota $Scenario"   # com espaço: confere as aspas de toda a cadeia
New-Item -ItemType Directory -Force -Path $work | Out-Null
$pkg = Join-Path $work (Split-Path -Leaf $setup)
if ($Scenario -ne 'Missing') { Copy-Item $setup $pkg -Force }
$helper = Join-Path $work 'apply-update.ps1'
Copy-Item $(if ($Scenario -eq 'Legacy') { $LegacyHelper } else { Join-Path $PSScriptRoot 'apply-update.ps1' }) $helper -Force

$log = Join-Path $env:TEMP 'PT2VHF-SDR-Tool-update-helper.log'
$out = Join-Path $env:TEMP 'PT2VHF-SDR-Tool-update-helper.out'
$oldLog = Join-Path $env:TEMP 'PT2VHF-SDR-Tool-ota-helper.log'
$setupLog = Join-Path $env:TEMP 'PT2VHF-SDR-Tool-setup.log'
$resultFile = Join-Path $env:TEMP 'PT2VHF-SDR-Tool-update-result.txt'
Remove-Item $log, $out, $oldLog, $setupLog, $resultFile -ErrorAction SilentlyContinue
$originalHash = (Get-FileHash $exe -Algorithm SHA256).Hash

function Get-App { @(Get-Process -Name 'PT2VHF-SDR-Tool*' -ErrorAction SilentlyContinue | Where-Object { $_.Path -ieq $exe }) }

function Start-App {
    $p = Start-Process -FilePath $exe -WorkingDirectory $Dir -PassThru
    $null = $p.Handle
    return $p
}

# Como no programa, o atualizador é FILHO do processo que ele espera.
function Start-FakeApp([int]$n) {
    $pidFile = Join-Path $work "helper$n.pid"
    Remove-Item $pidFile -ErrorAction SilentlyContinue
    $launcher = Join-Path $work "fake-app$n.ps1"
    @"
`$h = Start-Process -FilePath 'powershell.exe' -PassThru -WindowStyle Hidden -ArgumentList @(
    '-NoProfile', '-NonInteractive', '-ExecutionPolicy', 'Bypass', '-File', '"$helper"', '-WaitPid', `$PID,
    '-Package', '"$pkg"', '-Destination', '"$Dir"', '-Executable', '"$exe"', '-Mode', 'Setup', '-Version', '$Version')
Set-Content -LiteralPath '$pidFile' -Value `$h.Id
Start-Sleep -Seconds 3
"@ | Set-Content -LiteralPath $launcher -Encoding UTF8
    Start-Process -FilePath 'powershell.exe' -ArgumentList @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', "`"$launcher`"") | Out-Null
}

# Sem Start-Process -Wait: ele esperaria também o programa reaberto e travaria o job.
function Wait-Helper([int]$n) {
    $pidFile = Join-Path $work "helper$n.pid"
    for ($i = 0; $i -lt 60 -and -not (Test-Path $pidFile); $i++) { Start-Sleep -Seconds 1 }
    Start-Sleep -Milliseconds 500
    $h = Get-Process -Id ([int](Get-Content $pidFile)) -ErrorAction SilentlyContinue
    if ($h -and -not $h.WaitForExit(600000)) { $h | Stop-Process -Force; throw "$Scenario`: o atualizador $n não terminou em 10 min" }
}

$old = $null
$expected = 'ok'
try {
    switch ($Scenario) {
        'Simulate' { Start-FakeApp 1; Wait-Helper 1 }
        'Missing' { $expected = 'erro'; Start-FakeApp 1; Wait-Helper 1 }
        'Real' {
            $env:PT2VHF_SELFTEST_OTA = $pkg; $env:PT2VHF_SELFTEST_OTA_VERSION = $Version; $env:PT2VHF_SELFTEST_OTA_DELAY_MS = '20000'
            $old = Start-App
            Remove-Item Env:PT2VHF_SELFTEST_OTA, Env:PT2VHF_SELFTEST_OTA_VERSION, Env:PT2VHF_SELFTEST_OTA_DELAY_MS
            for ($i = 0; $i -lt 300; $i++) {
                Start-Sleep -Seconds 2
                if ((Test-Path $log) -and ((Get-Content $log -Raw) -match 'programa aberto pelo instalador: True|abrindo:|nenhum executavel')) { break }
            }
        }
        'Double' {
            $old = Start-App
            Start-Sleep -Seconds 20   # a cópia aberta cria o mutex PT2VHF_SDR_Tool_Running
            Start-FakeApp 1; Start-Sleep -Milliseconds 700; Start-FakeApp 2
            Wait-Helper 1; Wait-Helper 2
        }
        'Legacy' {
            $old = Start-App
            Start-Sleep -Seconds 20
            Start-FakeApp 1; Wait-Helper 1
        }
    }
} finally {
    foreach ($f in $log, $oldLog, $out) { if (Test-Path $f) { Get-Content $f -Tail 40 | ForEach-Object { Write-Host "$(Split-Path -Leaf $f): $_" } } }
    if (Test-Path $setupLog) { Get-Content $setupLog | Select-String 'OTA:|EAbort|xit code|Log closed' | ForEach-Object { Write-Host "setup: $_" }
                               Get-Content $setupLog -Tail 12 | ForEach-Object { Write-Host "setup: $_" } }
    if (Test-Path $resultFile) { Write-Host "resultado: $((Get-Content $resultFile -Encoding UTF8) -join ' | ')" }
}

Start-Sleep -Seconds 15   # o programa reaberto precisa continuar aberto
$procs = Get-App
Write-Host "Programa antigo encerrado: $(if ($old) { $old.HasExited } else { '-' }) · processos depois do OTA: $($procs.Id -join ', ')"
$oldAlive = $old -and -not $old.HasExited
$reopened = @($procs | Where-Object { -not $old -or $_.Id -ne $old.Id }).Count -gt 0
$procs | Stop-Process -Force -ErrorAction SilentlyContinue
Remove-Item -LiteralPath $work -Recurse -Force -ErrorAction SilentlyContinue

if ($Scenario -eq 'Legacy') {
    # O programa reaberto lê e apaga o arquivo de resultado; o registro do atualizador antigo permanece.
    if (-not (Test-Path $oldLog) -or (Get-Content $oldLog -Raw) -notmatch 'RESULT \| ok ') { throw 'Legacy: o atualizador antigo não instalou o Setup novo' }
} else {
    if (-not (Test-Path $log)) { throw "$Scenario`: o atualizador não rodou" }
    $text = Get-Content $log -Raw
    if (([regex]::Matches($text, "resultado: $expected")).Count -ne 1) { throw "$Scenario`: esperado exatamente um 'resultado: $expected'" }
    if ($expected -eq 'ok' -and $text -match 'resultado: erro|codigo 1\b') { throw "$Scenario`: um atualizador terminou com erro" }
    if ($Scenario -eq 'Double' -and $text -notmatch 'outro atualizador ja esta rodando') { throw 'Double: o segundo atualizador devia sair sem instalar' }
}
if ($oldAlive) { throw "$Scenario`: a cópia antiga não foi fechada" }
if (-not $reopened) { throw "$Scenario`: o programa não reabriu (ou fechou logo depois de abrir)" }
if ((Get-FileHash $exe -Algorithm SHA256).Hash -ne $originalHash) { throw "$Scenario`: o executável instalado mudou inesperadamente" }
Write-Host "OTA_$($Scenario.ToUpper())=PASS"
