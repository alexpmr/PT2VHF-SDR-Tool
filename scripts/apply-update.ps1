# PT2VHF SDR Tool: external updater, same process as the PT2VHF SAT Tool. ASCII only: PowerShell 5.1
# reads a BOM-less script as ANSI. Called only after the SHA-256 of the package was verified.
# Espera o programa fechar, instala, grava o resultado e sempre reabre o programa.
# Configuracoes, memorias e gravacoes (%APPDATA%, data/) nunca sao tocadas.
param(
    [int]$WaitPid,
    [string]$Package,
    [string]$Destination,
    [string]$Executable,
    [ValidateSet('Portable','Setup')][string]$Mode,
    [string]$Version = '',
    [string]$ReadyFile = '',
    [switch]$ProbeOnly
)
$ErrorActionPreference = 'Stop'
$resultFile = Join-Path $env:TEMP 'PT2VHF-SDR-Tool-update-result.txt'
$setupLog = Join-Path $env:TEMP 'PT2VHF-SDR-Tool-setup.log'
$helperLog = Join-Path $env:TEMP 'PT2VHF-SDR-Tool-update-helper.log'
$status = 'erro'
$detail = ''
function Write-Step([string]$text) {
    try { "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') [$PID] $text" | Out-File -FilePath $helperLog -Append -Encoding UTF8 } catch { }
}
function Send-Ready {
    # O programa so fecha depois desta confirmacao.
    if ($ReadyFile) { Set-Content -LiteralPath $ReadyFile -Value 'READY' -Encoding UTF8 }
}
# Diagnostico: valida o PowerShell e a abertura do processo SEM instalar nada.
if ($ProbeOnly) {
    if (-not $ReadyFile) { throw 'OTA probe sem arquivo READY.' }
    Send-Ready
    Write-Step 'teste do auxiliar concluido; nada foi instalado'
    exit 0
}
Write-Step "inicio: modo=$Mode versao=$Version pid=$WaitPid destino=$Destination exe=$Executable pacote=$Package"

# Um atualizador por vez: o segundo sai sem instalar, sem resultado e sem reabrir; o primeiro reabre o programa.
$updaterMutex = New-Object System.Threading.Mutex($false, 'PT2VHF_SDR_Tool_Updater')
$owned = $false
try { $owned = $updaterMutex.WaitOne(0) } catch [System.Threading.AbandonedMutexException] { $owned = $true }
if (-not $owned) {
    Write-Step 'outro atualizador ja esta rodando; este sai sem instalar'
    Send-Ready
    exit 0
}

function Test-AppPath([string]$path) {
    # Pasta instalada ou extracao temporaria do EXE portatil (_MEIxxxx). Nunca o navegador do operador.
    if (-not $path) { return $false }
    if ($path -match '\\_MEI\d+\\') { return $true }
    return [bool]($Destination -and $path.StartsWith($Destination.TrimEnd('\') + '\', [System.StringComparison]::OrdinalIgnoreCase))
}

function Get-AppChildren([int]$root) {
    # Instantaneo da arvore enquanto o app ainda existe (decodificadores RS41, AIS-catcher, rtl_433...).
    $all = @(Get-CimInstance Win32_Process -ErrorAction SilentlyContinue | Select-Object ProcessId, ParentProcessId, ExecutablePath)
    $seen = New-Object System.Collections.Generic.List[int]
    $queue = New-Object System.Collections.Generic.Queue[int]
    $queue.Enqueue($root)
    while ($queue.Count -gt 0) {
        $p = $queue.Dequeue()
        foreach ($c in $all) {
            $id = [int]$c.ProcessId
            # O proprio atualizador e filho do app: nunca esperar por ele nem encerra-lo.
            if ($id -eq $PID -or $id -eq $root -or $c.ParentProcessId -ne $p -or $seen.Contains($id)) { continue }
            $seen.Add($id); $queue.Enqueue($id)
            if (Test-AppPath $c.ExecutablePath) { $id }
        }
    }
}

function Wait-Exit([int[]]$pids, [int]$seconds) {
    for ($i = 0; $i -lt $seconds; $i++) {
        $alive = @($pids | Where-Object { Get-Process -Id $_ -ErrorAction SilentlyContinue })
        if ($alive.Count -eq 0) { return }
        Start-Sleep -Seconds 1
    }
    $pids | Where-Object { Get-Process -Id $_ -ErrorAction SilentlyContinue }
}

function Get-InnoExitMeaning([int]$code) {
    switch ($code) {
        1 { 'o instalador nao iniciou; o programa pode ainda estar aberto' }
        2 { 'cancelado antes de instalar' }
        3 { 'erro fatal ao preparar a proxima etapa' }
        4 { 'erro fatal durante a instalacao' }
        5 { 'cancelado durante a instalacao ou arquivo em uso' }
        6 { 'instalador encerrado a forca' }
        7 { 'falha ao preparar a instalacao' }
        8 { 'reinicio do Windows necessario antes de instalar' }
        default { 'erro desconhecido' }
    }
}

try {
    if ($WaitPid -lt 1 -or -not $Package -or -not $Executable) { throw 'Parametros OTA incompletos.' }
    $children = @(Get-AppChildren $WaitPid)
    Send-Ready
    Write-Step "processos do app a esperar: $((@($WaitPid) + $children) -join ',') (atualizador: $PID)"
    $left = @(Wait-Exit (@($WaitPid) + $children) 90)
    foreach ($id in $left) {
        # So filhos do SDR Tool que ficaram para tras; o caminho e conferido de novo (o Windows reutiliza PIDs).
        if ($id -eq $WaitPid) { continue }
        $child = Get-Process -Id $id -ErrorAction SilentlyContinue
        if ($child -and (Test-AppPath $child.Path)) {
            Write-Step "encerrando processo filho restante: $id $($child.Name)"
            Stop-Process -Id $id -Force -ErrorAction SilentlyContinue
        }
    }
    if ($left -contains $WaitPid) {
        if (@(Wait-Exit @($WaitPid) 15).Count -gt 0) {
            $owner = Get-Process -Id $WaitPid -ErrorAction SilentlyContinue
            if ($owner -and $owner.Name -notlike 'PT2VHF-SDR-Tool*') { throw 'O processo esperado nao e o PT2VHF SDR Tool.' }
            Write-Step "app nao fechou em 105 s; encerrando o processo $WaitPid"
            Stop-Process -Id $WaitPid -Force -ErrorAction SilentlyContinue
            if (@(Wait-Exit @($WaitPid) 15).Count -gt 0) { throw 'O PT2VHF SDR Tool nao fechou a tempo. Feche-o e instale manualmente.' }
        }
    }
    Write-Step 'app encerrado'
    if ($Mode -eq 'Setup') {
        if (-not (Test-Path -LiteralPath $Package -PathType Leaf)) { throw 'Instalador ausente.' }
        # Decodificadores orfaos de uma copia antiga tambem travam arquivos da pasta instalada.
        if ($Destination) {
            $internal = Join-Path $Destination '_internal\'
            Get-Process -ErrorAction SilentlyContinue | Where-Object {
                $_.Path -and $_.Path.StartsWith($internal, [System.StringComparison]::OrdinalIgnoreCase)
            } | Stop-Process -Force -ErrorAction SilentlyContinue
        }
        # A tarefa do driver RTL-SDR pede UAC e nunca roda na atualizacao (o Inno lembra as tarefas marcadas).
        $setupArgs = @('/SILENT', '/SUPPRESSMSGBOXES', '/NORESTART', '/SP-', '/CLOSEAPPLICATIONS',
                       '/MERGETASKS="!rtlsdr"', '/OTA', "/LOG=`"$setupLog`"")
        if ($Destination) { $setupArgs += "/DIR=`"$Destination`"" }
        $code = -1
        for ($attempt = 1; $attempt -le 2; $attempt++) {
            Write-Step "instalador: tentativa $attempt"
            # Sem -Wait: ele esperaria tambem o programa reaberto pelo Setup /OTA.
            $p = Start-Process -FilePath $Package -ArgumentList $setupArgs -PassThru
            $null = $p.Handle   # mantem o ExitCode disponivel
            if (-not $p.WaitForExit(1800000)) { throw 'Instalador nao terminou em 30 minutos.' }
            $code = $p.ExitCode
            Write-Step "instalador: codigo $code"
            if ($code -ne 1 -and $code -ne 5) { break }
            if ($attempt -eq 1) { Start-Sleep -Seconds 5 }
        }
        if ($code -ne 0) {
            $last = ''
            if (Test-Path -LiteralPath $setupLog) {
                $last = (Get-Content -LiteralPath $setupLog -Tail 3 -ErrorAction SilentlyContinue) -join ' | '
            }
            throw "Instalador terminou com codigo $code ($(Get-InnoExitMeaning $code)). Ultima etapa: $last (log: $setupLog)"
        }
    } else {
        if (-not (Test-Path -LiteralPath $Package -PathType Leaf) -or
            -not $Package.EndsWith('.exe', [System.StringComparison]::OrdinalIgnoreCase)) {
            throw 'Portable EXE verificado nao encontrado.'
        }
        if (-not $Executable.EndsWith('-Portable.exe', [System.StringComparison]::OrdinalIgnoreCase)) {
            throw 'Destino nao e a edicao portable onefile.'
        }
        $backup = $Executable + '.previous'
        if (Test-Path -LiteralPath $backup) { Remove-Item -LiteralPath $backup -Force }
        if (Test-Path -LiteralPath $Executable) {
            Copy-Item -LiteralPath $Executable -Destination $backup -Force
        }
        $copied = $false
        for ($i = 0; $i -lt 10 -and -not $copied; $i++) {
            try { Copy-Item -LiteralPath $Package -Destination $Executable -Force; $copied = $true }
            catch { Start-Sleep -Seconds 2 }
        }
        if (-not $copied) {
            if (Test-Path -LiteralPath $backup) { Copy-Item -LiteralPath $backup -Destination $Executable -Force }
            throw 'Nao foi possivel substituir o EXE portatil (arquivo em uso).'
        }
    }
    $status = 'ok'
    $detail = "Atualizado para a versao $Version."
} catch {
    $detail = $_.Exception.Message
} finally {
    "$status`n$Version`n$detail" | Out-File -FilePath $resultFile -Encoding UTF8
    Write-Step "resultado: $status $detail"
    # O Setup /OTA abre o programa; o atualizador so abre se, em 15 s, nada estiver rodando na pasta.
    $running = $false
    if ($Mode -eq 'Setup' -and $status -eq 'ok' -and $Destination) {
        for ($i = 0; $i -lt 15 -and -not $running; $i++) {
            Start-Sleep -Seconds 1
            $running = @(Get-Process -Name 'PT2VHF-SDR-Tool*' -ErrorAction SilentlyContinue |
                Where-Object { $_.Name -notlike '*Setup*' -and (Test-AppPath $_.Path) }).Count -gt 0
        }
        Write-Step "programa aberto pelo instalador: $running"
    }
    if (-not $running) {
        $launch = $Executable
        if ($Destination -and ($Mode -eq 'Setup' -or -not ($launch -and (Test-Path -LiteralPath $launch)))) {
            $newest = Get-ChildItem -LiteralPath $Destination -Filter 'PT2VHF-SDR-Tool*.exe' -File -ErrorAction SilentlyContinue |
                Where-Object { $_.Name -notlike '*Setup*' } |
                Sort-Object LastWriteTime -Descending | Select-Object -First 1 -ExpandProperty FullName
            if ($newest) { $launch = $newest }
        }
        if ($launch -and (Test-Path -LiteralPath $launch)) {
            Write-Step "abrindo: $launch"
            try { Start-Process -FilePath $launch -WorkingDirectory (Split-Path -Parent $launch) }
            catch { Write-Step "falha ao abrir: $($_.Exception.Message)" }
        } else {
            Write-Step 'nenhum executavel encontrado para abrir'
        }
    }
}
