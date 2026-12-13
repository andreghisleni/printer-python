# Printer Bridge - desinstalacao no Windows 11
# Uso: powershell -ExecutionPolicy Bypass -File scripts\uninstall.ps1
#
# Remove a Tarefa Agendada, para o processo e apaga o .venv.
# O .env e os logs sao mantidos; use -All para apagar tudo.

param(
    [switch]$All
)

$ErrorActionPreference = "Stop"

$TaskName = "Printer Bridge"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

$task = Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue
if ($task) {
    Stop-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue
    Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false
    Write-Host "Tarefa '$TaskName' removida." -ForegroundColor Green
} else {
    Write-Host "Tarefa '$TaskName' nao encontrada."
}

# Mata processos que estejam usando o run.py desta pasta.
$procs = Get-CimInstance Win32_Process -Filter "Name = 'python.exe' OR Name = 'pythonw.exe'" |
    Where-Object { $_.CommandLine -and $_.CommandLine -like "*$Root*" }
foreach ($p in $procs) {
    Stop-Process -Id $p.ProcessId -Force -ErrorAction SilentlyContinue
    Write-Host "Processo $($p.ProcessId) encerrado."
}

if (Test-Path ".venv") {
    Remove-Item ".venv" -Recurse -Force
    Write-Host ".venv removido." -ForegroundColor Green
}

if ($All) {
    if (Test-Path ".env") { Remove-Item ".env" -Force; Write-Host ".env removido." }
    if (Test-Path "logs") { Remove-Item "logs" -Recurse -Force; Write-Host "logs removidos." }
}

Write-Host ""
Write-Host "Pronto. O driver WinUSB continua instalado; para voltar ao driver"
Write-Host "original use o Gerenciador de Dispositivos (propriedades > Atualizar driver)."
