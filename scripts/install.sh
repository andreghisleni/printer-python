#!/usr/bin/env bash
set -euo pipefail

INSTALL_DIR="/opt/auto-pdv-printer-bridge"
SERVICE_USER="auto-pdv"
SERVICE_GROUP="auto-pdv"

echo "=== Printer Bridge - Instalacao ==="

if [ "$(id -u)" -ne 0 ]; then
    echo "Execute como root: sudo ./install.sh"
    exit 1
fi

echo "[1/7] Criando usuario de servico..."
if ! id "$SERVICE_USER" &>/dev/null; then
    useradd --system --no-create-home --shell /usr/sbin/nologin "$SERVICE_USER"
    echo "  Usuario $SERVICE_USER criado"
else
    echo "  Usuario $SERVICE_USER ja existe"
fi

echo "[2/7] Copiando arquivos para $INSTALL_DIR..."
mkdir -p "$INSTALL_DIR"
cp -r app "$INSTALL_DIR/"
cp requirements.txt "$INSTALL_DIR/"
cp .env.example "$INSTALL_DIR/"

if [ ! -f "$INSTALL_DIR/.env" ]; then
    cp .env.example "$INSTALL_DIR/.env"
    echo "  Arquivo .env criado - EDITE ANTES DE INICIAR"
fi

echo "[3/7] Configurando virtualenv..."
python3 -m venv "$INSTALL_DIR/.venv"
"$INSTALL_DIR/.venv/bin/pip" install --upgrade pip
"$INSTALL_DIR/.venv/bin/pip" install -r "$INSTALL_DIR/requirements.txt"

echo "[4/7] Configurando permissoes..."
chown -R "$SERVICE_USER:$SERVICE_GROUP" "$INSTALL_DIR"
chmod 600 "$INSTALL_DIR/.env"

echo "[5/7] Configurando regra udev para impressora..."
if [ ! -f /etc/udev/rules.d/99-printer-bridge.rules ]; then
    cat > /etc/udev/rules.d/99-printer-bridge.rules << 'UDEV'
# Printer Bridge - permissao para grupo auto-pdv
# Ajuste VENDOR_ID e PRODUCT_ID conforme sua impressora Tomate
# Exemplo: SUBSYSTEM=="usb", ATTR{idVendor}=="0456", ATTR{idProduct}=="0808", MODE="0660", GROUP="auto-pdv"
UDEV
    echo "  Regra udev criada - EDITE conforme sua impressora"
else
    echo "  Regra udev ja existe"
fi

echo "[6/7] Instalando servico systemd..."
cp printer-bridge.service /etc/systemd/system/
systemctl daemon-reload

echo "[7/7] Instalacao concluida!"
echo ""
echo "PROXIMOS PASSOS:"
echo "  1. Edite $INSTALL_DIR/.env com as configuracoes corretas"
echo "  2. Edite /etc/udev/rules.d/99-printer-bridge.rules para sua impressora"
echo "  3. Para iniciar:  sudo systemctl start printer-bridge"
echo "  4. Para habilitar auto-start:  sudo systemctl enable printer-bridge"
echo "  5. Para verificar status:  sudo systemctl status printer-bridge"
echo "  6. Para ver logs:  journalctl -u printer-bridge -f"
echo ""
echo "COMANDOS UTEIS:"
echo "  sudo systemctl stop printer-bridge"
echo "  sudo systemctl restart printer-bridge"
echo "  curl http://127.0.0.1:5000/health"
