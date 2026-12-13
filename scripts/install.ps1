# Printer Bridge - instalacao no Windows 11
# Uso: powershell -ExecutionPolicy Bypass -File scripts\install.ps1
#
# Cria o ambiente virtual .venv, instala as dependencias (incluindo o
# libusb-package), prepara o .env e a pasta de logs.

$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

Write-Host "=== Printer Bridge - Instalacao (Windows) ===" -ForegroundColor Cyan

# --- 1. Python ---------------------------------------------------------------
$pythonExe = $null
foreach ($candidate in @("python", "py")) {
    $cmd = Get-Command $candidate -ErrorAction SilentlyContinue
    if ($cmd) {
        $pythonExe = $cmd.Source
        break
    }
}

if (-not $pythonExe) {
    Write-Host "Python nao encontrado." -ForegroundColor Red
    Write-Host "Instale o Python 3.11+ em https://www.python.org/downloads/ e marque"
    Write-Host "'Add python.exe to PATH'. Depois abra um novo terminal e rode de novo."
    exit 1
}

$pyVersion = & $pythonExe --version 2>&1
Write-Host "[1/4] Python: $pyVersion"

if ($pyVersion -notmatch "Python 3\.(1[1-9]|[2-9][0-9])") {
    Write-Host "Versao antiga ou Python da Microsoft Store. Instale o 3.11+ do python.org." -ForegroundColor Red
    exit 1
}

# --- 2. Ambiente virtual -----------------------------------------------------
Write-Host "[2/4] Criando ambiente virtual em .venv ..."
if (-not (Test-Path ".venv")) {
    & $pythonExe -m venv .venv
} else {
    Write-Host "  .venv ja existe, reaproveitando"
}

$venvPython = Join-Path $Root ".venv\Scripts\python.exe"
if (-not (Test-Path $venvPython)) {
    Write-Host "Falha ao criar o ambiente virtual." -ForegroundColor Red
    exit 1
}

# --- 3. Dependencias ---------------------------------------------------------
Write-Host "[3/4] Instalando dependencias ..."
& $venvPython -m pip install --upgrade pip --quiet
& $venvPython -m pip install -r requirements.txt
if ($LASTEXITCODE -ne 0) {
    Write-Host "Falha ao instalar as dependencias." -ForegroundColor Red
    exit 1
}

# --- 4. .env e logs ----------------------------------------------------------
Write-Host "[4/4] Preparando .env e pasta de logs ..."
if (-not (Test-Path ".env")) {
    Copy-Item ".env.example" ".env"
    Write-Host "  .env criado a partir do .env.example"
}
if (-not (Test-Path "logs")) {
    New-Item -ItemType Directory "logs" | Out-Null
    Write-Host "  pasta logs criada"
}

# A tarefa agendada roda sem console: sem LOG_FILE nao sobra nenhum log.
$envContent = Get-Content ".env" -Raw
if ($envContent -match "(?m)^LOG_FILE=[ \t]*\r?$") {
    $envContent = $envContent -replace "(?m)^LOG_FILE=[ \t]*\r?$", "LOG_FILE=logs\bridge.log"
    Set-Content ".env" $envContent -Encoding ASCII -NoNewline
    Write-Host "  LOG_FILE definido como logs\bridge.log"
}

# Teste rapido de que o pyusb achou um backend libusb.
& $venvPython -c "from app.usb_backend import backend_name; n=backend_name(); print('  backend libusb:', n); raise SystemExit(0 if n!='missing' else 2)"
if ($LASTEXITCODE -ne 0) {
    Write-Host "  AVISO: libusb nao carregou. Rode 'pip install libusb-package' no .venv" -ForegroundColor Yellow
}

Write-Host ""
Write-Host "Instalacao concluida." -ForegroundColor Green
Write-Host ""
Write-Host "Proximos passos:"
Write-Host "  1. Zadig (https://zadig.akeo.ie): Options > List All Devices > selecione a"
Write-Host "     impressora > WinUSB > Replace Driver. Nao instale o driver do fabricante."
Write-Host "  2. Rode uma vez para escolher a impressora e gravar o VID/PID no .env:"
Write-Host "     .\.venv\Scripts\python.exe run.py"
Write-Host "  3. Ajuste o .env se precisar (ALLOWED_ORIGINS, LOG_LEVEL)."
Write-Host "  4. Subir junto com o Windows (Tarefa Agendada):"
Write-Host "     powershell -ExecutionPolicy Bypass -File scripts\install-task.ps1"
Write-Host "  5. Teste: curl http://127.0.0.1:5000/health"
Write-Host "     powershell -ExecutionPolicy Bypass -File scripts\test-print.ps1"
Write-Host ""
Write-Host "Guia completo: docs\WINDOWS.md"
