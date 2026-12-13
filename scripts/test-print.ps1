# Printer Bridge - teste de impressao no Windows
# Uso: powershell -ExecutionPolicy Bypass -File scripts\test-print.ps1
#
# Envia um ticket ESC/POS pequeno para a ponte, sem precisar de arquivo .bin.

param(
    [string]$BridgeHost = "127.0.0.1",
    [int]$BridgePort = 5000
)

$ErrorActionPreference = "Stop"
$Url = "http://${BridgeHost}:${BridgePort}"

Write-Host "=== Printer Bridge - Teste de Impressao ===" -ForegroundColor Cyan
Write-Host ""

# --- 1. Health ---------------------------------------------------------------
Write-Host "Consultando $Url/health ..."
try {
    $health = Invoke-RestMethod -Uri "$Url/health" -TimeoutSec 10
} catch {
    Write-Host "ERRO: a ponte nao respondeu em $Url" -ForegroundColor Red
    Write-Host "Confira se a Tarefa Agendada esta rodando:"
    Write-Host "  Get-ScheduledTask -TaskName 'Printer Bridge' | Select-Object State"
    Write-Host "Ou inicie manualmente: scripts\start-bridge.bat"
    exit 1
}

Write-Host "  transport:        $($health.transport)"
Write-Host "  usb_backend:      $($health.usb_backend)"
Write-Host "  printer_detected: $($health.printer_detected)"

if ($health.usb_backend -eq "missing") {
    Write-Host "AVISO: libusb nao carregou. Rode no .venv: pip install libusb-package" -ForegroundColor Yellow
}
if (-not $health.printer_detected) {
    Write-Host "AVISO: a impressora nao foi detectada. Confira o cabo e o driver WinUSB (Zadig)." -ForegroundColor Yellow
}
Write-Host ""

# --- 2. Payload ESC/POS ------------------------------------------------------
$ascii = [System.Text.Encoding]::ASCII
$payload = [byte[]](
    @(0x1B, 0x40) +                                 # ESC @ inicializa
    @(0x1B, 0x61, 0x01) +                           # ESC a 1 centraliza
    $ascii.GetBytes("PRINTER BRIDGE`n") +
    $ascii.GetBytes("TESTE DE IMPRESSAO`n") +
    @(0x1B, 0x61, 0x00) +                           # ESC a 0 alinha a esquerda
    $ascii.GetBytes((Get-Date -Format "dd/MM/yyyy HH:mm:ss") + "`n") +
    @(0x0A, 0x0A, 0x0A, 0x1D, 0x56, 0x00)           # avanca papel e corta
)

$jobId = "teste-" + (Get-Date -Format "yyyyMMddHHmmss")
Write-Host "Enviando ticket de teste (job $jobId) ..."

try {
    $response = Invoke-WebRequest -Uri "$Url/imprimir" `
        -Method Post `
        -ContentType "application/octet-stream" `
        -Headers @{ "X-Print-Job-Id" = $jobId } `
        -Body $payload `
        -TimeoutSec 20 `
        -UseBasicParsing

    Write-Host "HTTP $($response.StatusCode)" -ForegroundColor Green
    Write-Host $response.Content
    Write-Host ""
    Write-Host "Ticket aceito pela ponte. Se nao saiu papel, veja logs\bridge.log" -ForegroundColor Green
} catch {
    $resp = $_.Exception.Response
    if ($resp) {
        $code = [int]$resp.StatusCode
        $reader = New-Object System.IO.StreamReader($resp.GetResponseStream())
        $text = $reader.ReadToEnd()
        Write-Host "HTTP $code" -ForegroundColor Red
        Write-Host $text
        Write-Host ""
        if ($code -eq 503) {
            Write-Host "Impressora indisponivel: confirme o driver WinUSB (Zadig) e o VID/PID no .env." -ForegroundColor Yellow
        }
    } else {
        Write-Host "FALHA: $($_.Exception.Message)" -ForegroundColor Red
    }
    Write-Host "Log da ponte: logs\bridge.log"
    exit 1
}
