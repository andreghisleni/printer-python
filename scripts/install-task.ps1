# Printer Bridge - inicia junto com o Windows (Tarefa Agendada)
# Uso:   powershell -ExecutionPolicy Bypass -File scripts\install-task.ps1
# Remover: powershell -ExecutionPolicy Bypass -File scripts\install-task.ps1 -Uninstall

param(
    [switch]$Uninstall
)

$ErrorActionPreference = "Stop"

$TaskName = "Printer Bridge"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

if ($Uninstall) {
    $existing = Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue
    if ($existing) {
        Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false
        Write-Host "Tarefa '$TaskName' removida." -ForegroundColor Green
    } else {
        Write-Host "Tarefa '$TaskName' nao encontrada."
    }
    exit 0
}

$pythonw = Join-Path $Root ".venv\Scripts\pythonw.exe"
$runPy = Join-Path $Root "run.py"
$logDir = Join-Path $Root "logs"

if (-not (Test-Path $pythonw)) {
    Write-Host "Ambiente virtual nao encontrado. Rode antes:" -ForegroundColor Red
    Write-Host "  powershell -ExecutionPolicy Bypass -File scripts\install.ps1"
    exit 1
}

if (-not (Test-Path $logDir)) {
    New-Item -ItemType Directory $logDir | Out-Null
}

# A tarefa roda com pythonw (sem console): o .env precisa estar completo.
$envFile = Join-Path $Root ".env"
if (-not (Test-Path $envFile)) {
    Write-Host ".env nao encontrado. Rode antes:" -ForegroundColor Red
    Write-Host "  powershell -ExecutionPolicy Bypass -File scripts\install.ps1"
    exit 1
}

$envText = Get-Content $envFile -Raw
if ($envText -notmatch "(?m)^PRINTER_USB_VENDOR_ID=0x[0-9A-Fa-f]+" -or
    $envText -notmatch "(?m)^PRINTER_USB_PRODUCT_ID=0x[0-9A-Fa-f]+") {
    Write-Host "VID/PID da impressora ainda nao configurados no .env." -ForegroundColor Red
    Write-Host "Rode uma vez com a impressora ligada para escolher na lista:"
    Write-Host "  .\.venv\Scripts\python.exe run.py"
    exit 1
}

if ($envText -notmatch "(?m)^LOG_FILE=.+") {
    Write-Host "AVISO: LOG_FILE vazio. A tarefa roda sem janela e nao mostraria nenhum log." -ForegroundColor Yellow
    Write-Host "       Sugestao: LOG_FILE=logs\bridge.log no .env" -ForegroundColor Yellow
}

$action = New-ScheduledTaskAction -Execute $pythonw -Argument "`"$runPy`"" -WorkingDirectory $Root
$trigger = New-ScheduledTaskTrigger -AtLogOn -User $env:USERNAME
$principal = New-ScheduledTaskPrincipal -UserId $env:USERNAME -LogonType Interactive -RunLevel Limited
$settings = New-ScheduledTaskSettingsSet `
    -AllowStartIfOnBatteries `
    -DontStopIfGoingOnBatteries `
    -StartWhenAvailable `
    -ExecutionTimeLimit ([TimeSpan]::Zero) `
    -MultipleInstances IgnoreNew `
    -RestartCount 999 `
    -RestartInterval (New-TimeSpan -Minutes 1)

Register-ScheduledTask -TaskName $TaskName -Action $action -Trigger $trigger `
    -Principal $principal -Settings $settings -Description "Ponte de impressao USB raw (localhost:5000)" -Force | Out-Null

Write-Host "Tarefa '$TaskName' registrada. Iniciando agora ..." -ForegroundColor Green
Start-ScheduledTask -TaskName $TaskName

Start-Sleep -Seconds 3
try {
    $health = Invoke-RestMethod -Uri "http://127.0.0.1:5000/health" -TimeoutSec 5
    Write-Host "Ponte respondendo: transport=$($health.transport) usb_backend=$($health.usb_backend) printer_detected=$($health.printer_detected)" -ForegroundColor Green
} catch {
    Write-Host "A ponte ainda nao respondeu. Veja o log em logs\bridge.log" -ForegroundColor Yellow
}

Write-Host ""
Write-Host "Para parar:  Stop-ScheduledTask -TaskName '$TaskName'"
Write-Host "Para remover: powershell -ExecutionPolicy Bypass -File scripts\install-task.ps1 -Uninstall"
