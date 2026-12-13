# Printer Bridge

Ponte local de impressao USB para o auto PDV Pix. Servico Python que recebe tickets via HTTP e envia para impressora Tomate via USB.

## Requisitos

- Python 3.11+
- Linux ou Windows 11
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

## Windows 11

Guia completo, com tabela de VID/PID, solucao de problemas e desinstalacao:
[docs/WINDOWS.md](docs/WINDOWS.md).

No Windows a ponte funciona do mesmo jeito que no Linux: ela fala direto com a
impressora via USB raw, **sem instalar o driver da impressora** e sem passar
pelo spooler. O que muda e que o pyusb precisa de uma copia da
`libusb-1.0.dll` e que a impressora precisa estar ligada ao driver **WinUSB**
(generico, do proprio Windows) em vez do driver de impressao.

1. Instale o Python 3.11 ou mais novo marcando *Add python.exe to PATH*
   ([python.org](https://www.python.org/downloads/)).
2. Instale o [Zadig](https://zadig.akeo.ie), ligue a impressora no PC e em
   *Options > List All Devices* selecione a impressora, escolha **WinUSB** e
   clique em *Replace Driver*. Depois disso a impressora sai de *Impressoras e
   scanners* e passa a ser um dispositivo USB comum, que e exatamente o que a
   ponte precisa.
3. Rode o instalador (cria o `.venv`, instala as dependencias, copia o `.env`,
   cria a pasta `logs` e aponta o log para `logs\bridge.log`):

```powershell
powershell -ExecutionPolicy Bypass -File scripts\install.ps1
```

O `requirements.txt` instala a `libusb-package` no Windows, que ja vem com a DLL
do libusb; nao e preciso baixar nada a mao. Para usar uma DLL do sistema,
defina `LIBUSB_DLL=C:\Windows\System32\libusb-1.0.dll` no `.env`.

4. Descubra o VID/PID rodando a ponte uma vez:

```powershell
.\.venv\Scripts\python.exe run.py
```

Com `PRINTER_USB_VENDOR_ID` e `PRINTER_USB_PRODUCT_ID` vazios, ela lista as
impressoras conhecidas encontradas e pergunta qual usar, gravando os IDs no
`.env`. Se a DLL do libusb nao for encontrada, o log mostra o passo a passo do
Zadig em vez de estourar um `NoBackendError`.

5. Para iniciar junto com o Windows, use uma Tarefa Agendada que roda a ponte
   com `pythonw` (sem janela), reinicia sozinha se cair e grava log em
   `logs\bridge.log`:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\install-task.ps1
```

Para iniciar manualmente, use `scripts\start-bridge.bat`; para remover o
autostart, rode o mesmo script com `-Uninstall`, ou remova tudo (tarefa,
processo e `.venv`) com `scripts\uninstall.ps1`.

6. Confira e imprima um ticket de teste:

```powershell
curl http://127.0.0.1:5000/health
powershell -ExecutionPolicy Bypass -File scripts\test-print.ps1
```

O `/health` mostra `transport`, `usb_backend` (`libusb-package`, `LIBUSB_DLL`,
`system` ou `missing`) e `printer_detected`. O `test-print.ps1` avisa se a
impressora nao foi detectada e manda um ticket ESC/POS com corte de papel.

### Permitir que o PDV (navegador) fale com a ponte

Com o PDV aberto em `localhost` a chamada a `http://127.0.0.1:5000` passa direto.
Ja um site publico (HTTPS) chamando `http://127.0.0.1:5000` cai na protecao de
*Local Network Access* do Chrome/Edge 142 ou mais novo: na primeira impressao o
navegador pede permissao para acessar dispositivos da rede local e basta
permitir (no Chrome 145+ o pedido aparece como "loopback network"). Em qualquer
versao, se o CORS nao estiver em `*`, a origem do PDV precisa estar em
`ALLOWED_ORIGINS=https://seu-pdv.exemplo`.

O firewall do Windows nao atrapalha porque a ponte escuta so em `127.0.0.1`;
nao abra a porta para a rede.

### Solucao de problemas no Windows

| Sintoma | Causa provavel | Solucao |
|---------|----------------|---------|
| `/health` com `usb_backend: missing` | DLL do libusb nao encontrada | `pip install libusb-package` no `.venv` ou defina `LIBUSB_DLL` |
| `printer_detected: false` com a impressora ligada | Impressora ainda no driver original | Refaca o passo do Zadig (WinUSB) e reconecte o cabo |
| `Erro ao enumerar dispositivos USB` | Outro programa usando a impressora ou driver errado | Feche outros apps e confirme o WinUSB no Zadig |
| Nao imprime e o log nao mostra erro | Papel ou conexao | Teste com `curl` no `/imprimir` e veja `logs\bridge.log` |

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

No Linux (systemd):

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

No Windows: `powershell -ExecutionPolicy Bypass -File scripts\uninstall.ps1`.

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
