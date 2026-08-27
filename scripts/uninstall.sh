#!/usr/bin/env bash
set -euo pipefail

INSTALL_DIR="/opt/auto-pdv-printer-bridge"
SERVICE_USER="auto-pdv"

echo "=== Printer Bridge - Desinstalacao ==="

if [ "$(id -u)" -ne 0 ]; then
    echo "Execute como root: sudo ./uninstall.sh"
    exit 1
fi

echo "[1/4] Parando e removendo servico..."
systemctl stop printer-bridge 2>/dev/null || true
systemctl disable printer-bridge 2>/dev/null || true
rm -f /etc/systemd/system/printer-bridge.service
systemctl daemon-reload

echo "[2/4] Removendo regra udev..."
rm -f /etc/udev/rules.d/99-printer-bridge.rules
udevadm control --reload-rules 2>/dev/null || true

echo "[3/4] Removendo arquivos..."
rm -rf "$INSTALL_DIR"

echo "[4/4] Removendo usuario de servico..."
if id "$SERVICE_USER" &>/dev/null; then
    userdel "$SERVICE_USER"
    echo "  Usuario $SERVICE_USER removido"
fi

echo ""
echo "Desinstalacao concluida."
echo "O PDV atual NAO foi alterado."
