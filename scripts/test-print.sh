#!/usr/bin/env bash
set -euo pipefail

echo "=== Printer Bridge - Teste de Impressao ==="
echo ""

HOST="${BRIDGE_HOST:-127.0.0.1}"
PORT="${BRIDGE_PORT:-5000}"
URL="http://$HOST:$PORT"

echo "Testando conexao com a ponte..."
HEALTH=$(curl -s "$URL/health" 2>/dev/null)
if [ $? -ne 0 ]; then
    echo "ERRO: Ponte nao respondeu em $URL"
    echo "Verifique: sudo systemctl status printer-bridge"
    exit 1
fi
echo "Resposta health: $HEALTH"
echo ""

echo "Enviando payload de teste..."
PAYLOAD=$(printf '\x1b\x40\x1b\x61\x01TESTE DE IMPRESSAO\x0a\x1b\x61\x00\x0a1234567890\x0a\x0a\x0a\x0a\x1d\x56\x00')

RESPONSE=$(curl -s -w "\n%{http_code}" \
    -X POST \
    "$URL/imprimir" \
    -H 'Content-Type: application/octet-stream' \
    -H 'X-Print-Job-Id: test-print-001' \
    --data-binary "$PAYLOAD" 2>/dev/null)

HTTP_CODE=$(echo "$RESPONSE" | tail -1)
BODY=$(echo "$RESPONSE" | head -n -1)

echo "HTTP Status: $HTTP_CODE"
echo "Resposta: $BODY"
echo ""

if [ "$HTTP_CODE" = "200" ]; then
    echo "SUCESSO: Trabalho aceito pela ponte"
else
    echo "FALHA: Verifique os logs com journalctl -u printer-bridge -f"
fi
