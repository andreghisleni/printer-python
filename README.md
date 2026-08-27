# Printer Bridge

Ponte local de impressao USB para o auto PDV Pix. Servico Python que recebe tickets via HTTP e envia para impressora Tomate via USB.

## Requisitos

- Python 3.11+
- Linux
- Impressora Tomate conectada via USB

## Instalacao Rapida

```bash
# 1. Copie a pasta printer-bridge para o notebook
# 2. Execute o instalador
sudo ./scripts/install.sh

# 3. Edite as configuracoes
sudo nano /opt/auto-pdv-printer-bridge/.env

# 4. Inicie o servico
sudo systemctl start printer-bridge
```

## Configuracao

Edite `/opt/auto-pdv-printer-bridge/.env`:

```env
BRIDGE_HOST=127.0.0.1
BRIDGE_PORT=5000
PRINTER_TRANSPORT=usb_raw
PRINTER_USB_VENDOR_ID=0x0456
PRINTER_USB_PRODUCT_ID=0x0808
MAX_PAYLOAD_BYTES=524288
LOG_LEVEL=INFO
```

Para descobrir o vendor ID e product ID da impressora:

```bash
lsusb
# Exemplo: Bus 001 Device 003: ID 0456:0808 Xing-Ya Tech
# Vendor ID: 0x0456
# Product ID: 0x0808
```

## Uso

### Verificar saude

```bash
curl http://127.0.0.1:5000/health
```

### Enviar impressao

```bash
curl -i \
  -X POST \
  http://127.0.0.1:5000/imprimir \
  -H 'Content-Type: application/octet-stream' \
  -H 'X-Print-Job-Id: job-0001' \
  --data-binary @ticket-test.bin
```

### Consultar job

```bash
curl http://127.0.0.1:5000/jobs/job-0001
```

## Endpoints

| Metodo | Rota | Descricao |
|--------|------|-----------|
| GET | `/health` | Status da ponte e impressora |
| POST | `/imprimir` | Envia bytes para impressao |
| GET | `/jobs/{job_id}` | Consulta estado de um job |

## Respostas HTTP

| Codigo | Significado |
|--------|-------------|
| 200 | Trabalho aceito com sucesso |
| 400 | Payload invalido ou ausente |
| 409 | Impressora ocupada ou job duplicado |
| 413 | Payload muito grande |
| 503 | Impressora indisponivel |
| 500 | Erro inesperado |

## Gerenciamento do Servico

```bash
# Status
sudo systemctl status printer-bridge

# Iniciar/Parar
sudo systemctl start printer-bridge
sudo systemctl stop printer-bridge

# Reiniciar
sudo systemctl restart printer-bridge

# Logs
journalctl -u printer-bridge -f

# Logs ultimas 100 linhas
journalctl -u printer-bridge -n 100
```

## Testes

```bash
# Instale dependencias de teste
pip install pytest

# Execute testes
pytest tests/ -v
```

## Desinstalacao

```bash
sudo ./scripts/uninstall.sh
```

## Limitacoes Conhecidas

- Apenas transporte USB direto (CUPS nao implementado)
- Nao detecta falhas mecanicas (papel, guilhotina)
- Nao persiste status de impressao no banco
- Nao cria vendas ou registros financeiros
- Trabalha com um job por vez (fila de 1)

## Seguranca

- Escuta apenas em 127.0.0.1 (nao expoe na rede)
- Limite de tamanho do payload configuravel
- Valida Content-Type e Job ID
- Nao expoe dados sensiveis nos logs

## Arquitetura

```
Browser/PDV --> HTTP POST --> Printer Bridge --> USB --> Impressora Tomate
```

A ponte NAO:
- Cria vendas no banco
- Confirma pagamentos
- Consulta saldo
- Acessa o PDV atual
- Usa a impressora Bluetooth existente
