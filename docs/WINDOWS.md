# Printer Bridge no Windows 11

Guia para rodar a ponte de impressao no Windows 11 usando **USB raw**, igual ao
Linux: sem instalar o driver da impressora, sem spooler, sem Painel de Controle.

A ideia e simples. No Linux a ponte abre a impressora direto com `pyusb` e manda
os bytes ESC/POS pela interface USB. No Windows a mesma coisa funciona, com duas
diferencas:

1. O `pyusb` precisa de uma copia da `libusb-1.0.dll`. No Windows ela nao existe
   no sistema, entao a ponte usa o pacote `libusb-package` (que embute a DLL) ou
   um caminho em `LIBUSB_DLL`.
2. O Windows precisa entregar a impressora a um driver generico. O `libusb`
   conversa com o driver **WinUSB**, instalado pelo Zadig, e nao com o driver de
   impressao do fabricante. Esse e o "driver" que voce instala uma unica vez.

Depois disso a impressora sai de *Impressoras e scanners* e aparece como um
dispositivo USB comum. Ela continua imprimindo normalmente pela ponte.

## O que voce precisa

| Item | Detalhe |
|------|---------|
| Python 3.11 ou mais novo | [python.org](https://www.python.org/downloads/), marque *Add python.exe to PATH* |
| Zadig | [zadig.akeo.ie](https://zadig.akeo.ie) - instala o driver WinUSB na impressora |
| Impressora termica | Ligada por USB, ligada na tomada |
| Navegador com o PDV | Chrome/Edge 142+ pedem permissao de rede local na primeira impressao |

O `requirements.txt` ja instala a `libusb-package` quando o sistema e Windows,
entao nao existe download manual de DLL.

## Passo 1 - Instalar o driver WinUSB com o Zadig

1. Ligue a impressora no USB do PC.
2. Abra o Zadig como administrador.
3. Em *Options > List All Devices*, marque a opcao.
4. Na lista, escolha a impressora (normalmente o nome do fabricante ou
   "USB Printing Support"). Confira o VID/PID na linha do meio.
5. No campo de driver da direita, escolha **WinUSB**.
6. Clique em *Replace Driver* (ou *Install Driver*) e espere terminar.
7. Desconecte e reconecte o cabo USB.

Se a impressora ainda estiver em *Impressoras e scanners*, o passo 4 pegou o
dispositivo errado. Refaça escolhendo o item que tenha o VID/PID da tabela
abaixo (o mesmo que o `lsusb` mostra no Linux).

| VID | PID | Modelo |
|-----|-----|--------|
| 0x0416 | 0x5011 | Tomate TP-2100 |
| 0x0416 | 0x5015 | Tomate TP-2100II |
| 0x0456 | 0x0808 | Bematech MP-4200 TH |
| 0x0456 | 0x0809 | Bematech MP-2500 TH |
| 0x1FC9 | 0x2016 | Elgin N9 |
| 0x1FC9 | 0x2020 | Elgin N10 |
| 0x0FE6 | 0x811E | Xprinter XP-N160II |
| 0x0FE6 | 0x811D | Xprinter XP-80C |
| 0x0FE6 | 0x811F | Xprinter XP-370BI |
| 0x0493 | 0x0002 | Star Micronics TSP143 |
| 0x0493 | 0x0003 | Star Micronics TSP654 |

Para voltar ao driver original depois, abra o Gerenciador de Dispositivos,
clique com o botao direito no dispositivo e use *Atualizar driver > Pesquisar
automaticamente*.

## Passo 2 - Instalar a ponte

Abra o PowerShell na pasta do projeto (o atalho e *Shift + clique direito >
Abrir janela do PowerShell aqui*) e rode:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\install.ps1
```

O script cria o `.venv`, instala as dependencias, copia o `.env.example` para
`.env`, cria a pasta `logs`, aponta `LOG_FILE=logs\bridge.log` e no fim testa se
o `libusb` carregou, mostrando o nome do backend encontrado.

Se aparecer `AVISO: libusb nao carregou`, rode:

```powershell
.\.venv\Scripts\python.exe -m pip install libusb-package
```

## Passo 3 - Escolher a impressora

Com a impressora ligada e o `.env` ainda sem VID/PID:

```powershell
.\.venv\Scripts\python.exe run.py
```

A ponte escaneia o USB, lista as impressoras conhecidas e pergunta qual usar.
A escolha e gravada no `.env` (`PRINTER_USB_VENDOR_ID` e
`PRINTER_USB_PRODUCT_ID`). Se nenhum dispositivo aparecer, o proprio log mostra
o lembrete do Zadig.

Se preferir preencher na mao, edite o `.env`:

```env
BRIDGE_HOST=127.0.0.1
BRIDGE_PORT=5000
PRINTER_TRANSPORT=usb_raw
PRINTER_USB_VENDOR_ID=0x0416
PRINTER_USB_PRODUCT_ID=0x5011
MAX_PAYLOAD_BYTES=524288
ALLOWED_ORIGINS=
LOG_LEVEL=INFO
LOG_FILE=logs\bridge.log
# LIBUSB_DLL=C:\Windows\System32\libusb-1.0.dll
```

O `LIBUSB_DLL` so e necessario se voce quiser usar uma DLL propria em vez da que
vem no `libusb-package`.

## Passo 4 - Subir junto com o Windows

Dois jeitos:

**Manual** - duplo clique em `scripts\start-bridge.bat`. A janela fica aberta e
fecha quando o programa para. Bom para testar.

**Automatico** - Tarefa Agendada, sem janela, inicia no logon do usuario e
reinicia sozinha se o processo cair:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\install-task.ps1
```

O script registra a tarefa `Printer Bridge`, sobe agora e consulta o `/health`
para confirmar. Como ela roda com `pythonw`, sem console, o log vai todo para
`logs\bridge.log`.

Para parar: `Stop-ScheduledTask -TaskName "Printer Bridge"`.

## Passo 5 - Conferir

```powershell
curl http://127.0.0.1:5000/health
```

Resposta esperada:

```json
{"ok":true,"version":"1.0.0","transport":"usb_raw","usb_backend":"libusb-package","printer_detected":true,"active_job":false}
```

O campo `usb_backend` diz de onde veio a libusb: `libusb-package` (pacote pip),
`LIBUSB_DLL` (caminho no `.env`), `system` (DLL no PATH) ou `missing` (nenhuma).

Teste de impressao de verdade, com um ticket ESC/POS pequeno:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\test-print.ps1
```

O script consulta o `/health` (mostrando `usb_backend` e `printer_detected`),
envia `PRINTER BRIDGE / TESTE DE IMPRESSAO / data e hora` e corta o papel. Se a
impressora nao estiver detectada ele avisa antes de mandar o ticket.

## Permitir que o navegador fale com a ponte

A ponte escuta so em `127.0.0.1:5000`, entao o firewall do Windows nao entra no
caminho e nao existe nada para liberar.

O ponto de atencao e o navegador. Desde o Chrome/Edge 142, um site publico
(HTTPS) que tenta acessar `http://127.0.0.1:5000` passa pela protecao de
*Local Network Access*: na primeira impressao o navegador mostra um aviso
pedindo para "acessar dispositivos da rede local". Basta permitir (no Chrome
145+ o pedido aparece como *loopback network*). O PDV aberto em `localhost`
normalmente nao recebe o pedido, porque a origem ja e local.

Se o PDV for servido por um dominio publico e o CORS da ponte nao estiver em
`*`, coloque a origem exata no `.env`:

```env
ALLOWED_ORIGINS=https://seu-pdv.exemplo.com
```

Origem com esquema, dominio e porta, sem barra no final. Varias origens
separadas por virgula. Depois reinicie a ponte.

## Problemas comuns

| Sintoma | Causa provavel | Solucao |
|---------|----------------|---------|
| `/health` com `usb_backend: "missing"` | DLL do libusb nao encontrada | `pip install libusb-package` no `.venv` ou defina `LIBUSB_DLL` |
| `printer_detected: false` com a impressora ligada | Impressora ainda no driver do fabricante | Refaça o Zadig com WinUSB e reconecte o cabo |
| Log com `Erro ao enumerar dispositivos USB` | Outro programa usando o dispositivo ou driver errado | Feche outros apps, confira o WinUSB no Zadig |
| `Access denied (insufficient permissions)` | Driver nao e WinUSB | Refaça o Zadig |
| Nada imprime, log sem erro | Papel, cabo ou fonte da impressora | Teste o `curl` do Passo 5 e veja `logs\bridge.log` |
| Navegador bloqueia a chamada | Permissao de rede local negada | Permitir no aviso do navegador ou redefinir a permissao do site |
| Tarefa nao inicia | Tarefa foi criada com outro usuario | Rode `install-task.ps1` logado no usuario que usa o PDV |
| Nao quer mais o autostart | - | `powershell -ExecutionPolicy Bypass -File scripts\install-task.ps1 -Uninstall` |

## Remover tudo

```powershell
powershell -ExecutionPolicy Bypass -File scripts\uninstall.ps1
```

Remove a Tarefa Agendada, para o processo e apaga o `.venv`, mantendo `.env` e
logs. Com `-All` apaga tambem esses dois. O driver WinUSB continua instalado;
para reverter, use o Gerenciador de Dispositivos como explicado no Passo 1.

## Arquivos do projeto no Windows

| Arquivo | Para que serve |
|---------|----------------|
| `scripts\install.ps1` | Cria `.venv`, instala dependencias, prepara `.env` e `logs` |
| `scripts\start-bridge.bat` | Inicia a ponte manualmente, com janela |
| `scripts\install-task.ps1` | Registra/remove a Tarefa Agendada no logon |
| `scripts\test-print.ps1` | Manda um ticket ESC/POS de teste para a ponte |
| `scripts\uninstall.ps1` | Remove tarefa, processo e `.venv` |
| `app\usb_backend.py` | Acha a libusb (pacote, `LIBUSB_DLL` ou sistema) e evita crash sem backend |
| `logs\bridge.log` | Log da ponte quando `LOG_FILE` esta definido |
