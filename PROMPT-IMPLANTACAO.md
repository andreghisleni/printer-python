# Prompt de implantação — Ponte Python USB para o Auto PDV Pix

Copie e use o texto abaixo com o agente responsável pela implantação. **Não execute agora**; este documento é somente o prompt de implementação.

---

## Prompt

Você é um engenheiro de software responsável por implantar uma ponte local de impressão para um auto PDV Pix em Linux. Antes de fazer qualquer alteração, leia o projeto existente, respeite o `AGENTS.md`, verifique o estado do Git e não altere o funcionamento do PDV atual.

### Contexto do sistema

O sistema possui um PDV atual usado em celular/tablet. Esse PDV deve continuar funcionando exatamente como está, com seus meios de pagamento e sua impressora Bluetooth.

Será acrescentado um segundo PDV de autoatendimento, instalado em um notebook Linux. O auto PDV terá uma tela touch voltada para o cliente, uma tela normal voltada para o operador e uma impressora térmica Tomate conectada inicialmente por USB.

O auto PDV aceitará somente Pix. O cliente montará o pedido na tela touch, visualizará o QR Code/Pix Copia e Cola, efetuará o pagamento pelo celular e apresentará o comprovante. O operador visualizará a mesma venda na tela normal, verificará visualmente se o valor do comprovante corresponde ao valor do pedido e acionará a liberação.

A venda oficial poderá ser criada no sistema depois da validação visual e antes da impressão. A ponte Python não criará vendas, não confirmará pagamentos, não consultará banco, não calculará totais e não decidirá se a venda pode ser liberada.

A função da ponte será exclusivamente receber os dados ou bytes de um ticket já autorizado pelo sistema e encaminhá-los à impressora Tomate via USB. Se a impressão falhar, a venda continuará existindo e o sistema exibirá uma opção de reimpressão. A reimpressão não poderá criar uma nova venda.

O resultado da impressão não é persistido no banco do sistema atual. Os estados `printing` e `printed` são atualmente mantidos no estado local do navegador. Não adicione um campo de status de impressão ao banco sem autorização explícita.

### Objetivo da implantação

Implante um serviço Python local, pequeno e independente, que:

1. execute no Linux do notebook do auto PDV;

1. escute somente localmente em `127.0.0.1`;

1. receba uma solicitação de impressão via HTTP local;

1. aceite o ticket em formato ESC/POS ou bytes já preparados pelo PDV;

1. envie os bytes para a impressora Tomate via USB;

1. permita verificar se a ponte está ativa;

1. impeça que duas impressões sejam misturadas;

1. retorne um resultado claro para sucesso, impressora ocupada ou erro;

1. permita reimpressão mediante nova solicitação explícita;

1. inicie automaticamente com o Linux e reinicie se cair;

1. não dependa de Windows, navegador ou diálogo gráfico de impressão;

1. não altere o PDV atual nem a impressora Bluetooth existente.

### Primeira regra: inspecione antes de implantar

Antes de instalar pacotes ou escrever arquivos:

1. verifique a distribuição e a versão do Linux;

1. verifique a versão do Python disponível;

1. confirme o usuário que executará o serviço;

1. localize a impressora com `lsusb`;

1. confirme se o modelo físico é Tomate `MDK-080` ou se o anúncio usa `MX-080` como nome comercial;

1. verifique se há fila CUPS existente com `lpstat -p -d`;

1. leia o manual e os arquivos de suporte da impressora, quando disponíveis;

1. confirme se ela aceita comandos ESC/POS pela USB;

1. verifique o estado do repositório Git;

1. leia o `AGENTS.md` e siga as convenções do projeto;

1. não sobrescreva scripts, serviços ou configurações existentes;

1. peça confirmação caso o modelo físico, o caminho USB ou o método de impressão não estejam claros.

Não assuma vendor ID, product ID, caminho `/dev/usb/lp0`, fila CUPS, nome da impressora ou comando de corte. Descubra esses valores no equipamento real.

### Limite de responsabilidade da ponte

A ponte Python deve ser somente uma camada de transporte e controle local da impressora.

Ela pode:

- validar o formato básico da solicitação;

- controlar o acesso exclusivo à impressora;

- enviar os bytes em ordem;

- aguardar a conclusão do `write` e do `flush` disponíveis no método escolhido;

- retornar um identificador de trabalho;

- registrar logs técnicos mínimos;

- informar se a solicitação foi aceita ou falhou;

- evitar duplicação acidental da mesma solicitação durante a vida do processo.

Ela não pode:

- criar venda no banco;

- criar pré-venda no banco;

- consultar saldo bancário;

- confirmar Pix;

- determinar se o comprovante é verdadeiro;

- calcular total ou preço;

- acessar credenciais bancárias;

- alterar estoque;

- alterar a sessão de vendas;

- alterar o PDV atual;

- acessar a impressora Bluetooth do PDV atual;

- imprimir sem receber uma solicitação explícita;

- reimprimir automaticamente em caso de incerteza.

### Interface HTTP local

Implemente uma API local simples. O contrato principal deve ser compatível com o fluxo que já existe no projeto, no qual a ponte de desenvolvimento é chamada por `POST http://localhost:5000/imprimir` com `Content-Type: application/octet-stream` e o corpo contendo bytes de impressão.

Mantenha o endpoint principal:

```
POST /imprimir
Content-Type: application/octet-stream
X-Print-Job-Id: identificador-unico-do-trabalho
```

O corpo deve ser o payload ESC/POS completo do ticket. A ponte deve encaminhar os bytes sem transformar o conteúdo, salvo se houver uma necessidade comprovada e documentada pelo teste do equipamento.

Implemente também:

```
GET /health
```

A resposta de saúde deve informar, sem expor segredos:

- se o processo está ativo;

- se a impressora foi detectada;

- qual método está sendo usado, por exemplo `usb_raw` ou `cups`;

- se existe um trabalho em andamento;

- versão da ponte.

Se for útil para diagnóstico, implemente adicionalmente:

```
GET /jobs/{job_id}
```

Esse endpoint pode consultar somente o estado local mantido pela ponte. Ele não deve representar status financeiro nem status oficial persistido no banco.

### Respostas HTTP

Use respostas previsíveis:

| Código | Situação |
| --- | --- |
| `200` | Trabalho aceito e bytes enviados com sucesso ao método de impressão configurado. |
| `400` | Corpo ausente, tipo inválido, payload vazio, tamanho excedido ou identificador inválido. |
| `403` | Origem ou credencial local não autorizada, quando essa proteção estiver habilitada. |
| `409` | Impressora ocupada ou trabalho duplicado em situação que não pode ser repetida automaticamente. |
| `413` | Payload maior que o limite configurado. |
| `503` | Impressora indisponível, não detectada ou fila sem acesso. |
| `500` | Erro inesperado da ponte. |

A resposta de sucesso deve indicar que o trabalho foi **aceito pela ponte**, e não afirmar que o papel saiu fisicamente ou que a guilhotina concluiu o corte. Uma impressora térmica USB pode não fornecer confirmação física completa de papel, corte ou falha mecânica.

Exemplo conceitual de resposta de sucesso:

```json
{
  "ok": true,
  "jobId": "job-20260826-0001",
  "status": "accepted",
  "transport": "usb_raw"
}
```

Exemplo conceitual de resposta de erro:

```json
{
  "ok": false,
  "jobId": "job-20260826-0001",
  "status": "error",
  "code": "PRINTER_UNAVAILABLE",
  "message": "Impressora USB não disponível"
}
```

### Identificação dos trabalhos

Exija um `X-Print-Job-Id` único. Se o cliente não enviar o cabeçalho, a ponte poderá gerar um ID, mas deve registrar que ele foi gerado localmente.

O ID do trabalho deve ser diferente do ID da venda e não deve criar uma nova venda. A finalidade é evitar que o mesmo clique ou a mesma requisição HTTP seja processada duas vezes involuntariamente.

Enquanto o serviço estiver ativo, se chegar novamente o mesmo `job_id` com o mesmo conteúdo, devolva o resultado já conhecido em vez de imprimir novamente. Se chegar o mesmo ID com conteúdo diferente, rejeite com `409`.

A ação de reimpressão deve ser explícita no cliente. Ela poderá reutilizar os mesmos dados do ticket, mas deverá enviar um novo identificador de trabalho, ou uma marca explícita de reimpressão, para que a ponte não confunda uma reimpressão autorizada com uma duplicação acidental.

Não implemente retry automático depois de uma resposta ambígua. Se a conexão cair depois que parte dos bytes foi enviada, o operador deverá decidir se deseja reimprimir.

### Controle de concorrência

A impressora é um recurso único. Garanta que apenas um trabalho seja enviado por vez.

Use um lock de processo ou mecanismo equivalente. Enquanto um trabalho estiver sendo enviado:

- não intercale bytes de outro ticket;

- rejeite ou serialize novas solicitações de forma determinística;

- não envie duas cópias sem autorização explícita;

- retorne `409` ou coloque em uma fila pequena e documentada;

- prefira rejeitar com `printer_busy` nesta primeira versão, pois o auto PDV trabalha com uma venda por vez.

### Integração USB

Priorize a comunicação USB, pois essa é a primeira forma de implantação definida.

Avalie os dois caminhos e escolha com base no teste real:

1. envio direto para o dispositivo USB usando uma biblioteca compatível e permissões Linux adequadas;

1. envio pela fila CUPS configurada para a impressora.

Não escolha automaticamente apenas porque um pacote está disponível. O método escolhido precisa:

- imprimir texto;

- preservar a acentuação necessária ou documentar a conversão utilizada;

- enviar os itens e valores corretamente;

- aceitar payload ESC/POS;

- não abrir diálogo gráfico;

- funcionar sob o usuário de serviço;

- não exigir execução permanente como root;

- informar erros de acesso ou dispositivo ausente;

- permitir o comando de corte quando ele estiver no payload.

Não adicione automaticamente um comando de corte no payload por padrão. Primeiro verifique se o ticket já contém o comando de guilhotina. Caso a ponte precise oferecer um modo opcional de anexar corte, crie uma configuração explícita, desabilitada por padrão, e teste para evitar corte duplicado.

### Permissões Linux

Configure a permissão mínima necessária para o usuário que executará a ponte acessar a impressora.

Se for necessário usar uma regra udev:

- use o vendor ID e product ID identificados no equipamento real;

- limite a regra ao dispositivo correto;

- atribua grupo apropriado;

- não use permissões universais como `0666` sem justificativa;

- documente como desfazer a regra;

- recarregue as regras de forma segura;

- confirme o acesso com o mesmo usuário do serviço.

Não mantenha o serviço rodando como root apenas para contornar permissões.

### Segurança da API local

Faça a ponte escutar somente em `127.0.0.1` ou `localhost`. Não escute em `0.0.0.0` e não exponha a porta na rede local sem autorização explícita.

Configure uma lista de origens permitidas para chamadas do navegador, usando a origem real do sistema. A proteção de origem não deve ser tratada como autenticação completa; o objetivo é reduzir chamadas acidentais de outras páginas.

Se o ambiente exigir um token local, leia-o de variável de ambiente ou arquivo de configuração com permissão restrita. Nunca grave o token no log. Não coloque segredo bancário na ponte.

A ponte deve:

- limitar o tamanho máximo do corpo, por exemplo 512 KiB ou outro valor justificado;

- rejeitar payload vazio;

- rejeitar métodos HTTP não utilizados;

- não aceitar comandos de shell vindos da requisição;

- não interpretar campos arbitrários como caminho de arquivo;

- não permitir que o cliente escolha livremente outro dispositivo USB;

- não expor logs ou arquivos pela API;

- não permitir acesso pela LAN;

- registrar apenas o necessário para diagnóstico.

### Logs

Crie logs técnicos mínimos, preferencialmente em formato legível ou JSON Lines. Registre:

- data e hora;

- `job_id`;

- tamanho do payload;

- método de transporte;

- início e fim da operação;

- resultado técnico;

- código de erro, se houver;

- tempo decorrido.

Não registre o conteúdo completo do QR Code, Pix Copia e Cola, comprovante, dados bancários ou informações pessoais desnecessárias.

Configure rotação ou limite de tamanho dos logs. O log local da ponte é apenas diagnóstico e não substitui o banco de dados do sistema nem registra confirmação financeira.

### Configuração

Use variáveis de ambiente ou arquivo `.env` local, sem versionar segredos. Crie um `.env.example` com nomes e valores fictícios.

Inclua configurações equivalentes a:

```
BRIDGE_HOST=127.0.0.1
BRIDGE_PORT=5000
PRINTER_TRANSPORT=usb_raw
PRINTER_USB_VENDOR_ID=
PRINTER_USB_PRODUCT_ID=
PRINTER_USB_DEVICE_PATH=
PRINTER_CUPS_QUEUE=
MAX_PAYLOAD_BYTES=524288
ALLOWED_ORIGINS=
LOCAL_PRINT_TOKEN=
APPEND_CUT_COMMAND=false
LOG_LEVEL=INFO
```

Não preencha IDs USB fictícios. Se o método escolhido for CUPS, não exija IDs USB. Se o método escolhido for USB direto, documente quais variáveis são obrigatórias.

### Estrutura recomendada

Organize o serviço como um projeto Python pequeno e legível, por exemplo:

```
printer-bridge/
├── app/
│   ├── __init__.py
│   ├── main.py
│   ├── config.py
│   ├── printer.py
│   ├── transport_usb.py
│   ├── transport_cups.py
│   ├── jobs.py
│   └── errors.py
├── tests/
│   ├── test_health.py
│   ├── test_validation.py
│   ├── test_idempotency.py
│   └── test_printer_mock.py
├── requirements.txt ou pyproject.toml
├── .env.example
├── printer-bridge.service
├── README.md
└── scripts/
    ├── install.sh
    ├── uninstall.sh
    └── test-print.sh
```

Não inclua dependências desnecessárias. Prefira a biblioteca padrão quando suficiente. Se usar FastAPI, Flask, PyUSB, `python-escpos`, CUPS ou outra biblioteca, justifique no README e fixe versões compatíveis.

### Inicialização com systemd

Crie uma unidade `systemd` apropriada para o Linux do notebook.

A unidade deve:

- iniciar depois dos dispositivos locais necessários;

- executar com usuário sem privilégios de administrador;

- usar um ambiente virtual ou instalação controlada;

- carregar configuração sem expor segredos na linha de comando;

- reiniciar em caso de falha;

- limitar permissões quando possível;

- gravar logs no journal ou em arquivo configurado;

- permitir `start`, `stop`, `restart` e `status`;

- iniciar automaticamente somente depois de o teste manual ser aprovado.

Não habilite o serviço de forma irreversível. Mostre os comandos de instalação, habilitação, desabilitação e remoção.

O serviço não deve ser instalado no repositório do PDV atual sem autorização. Prefira um diretório próprio do notebook, como `/opt/auto-pdv-printer-bridge` ou um caminho definido pelo usuário.

### Testes obrigatórios sem impressora real

Implemente testes com uma impressora falsa ou mock para validar:

- `GET /health`;

- payload vazio;

- payload acima do limite;

- tipo de conteúdo inválido;

- ausência do `job_id`;

- `job_id` repetido com mesmo payload;

- `job_id` repetido com payload diferente;

- dois trabalhos concorrentes;

- erro de dispositivo;

- resposta `503`;

- retorno de erro da camada de transporte;

- ausência de credencial/origem, quando configurada;

- não exposição de conteúdo sensível nos logs.

### Testes obrigatórios com a Tomate real

Depois que a impressora estiver disponível, execute os testes na ordem abaixo:

1. identificar o modelo e o dispositivo USB;

1. confirmar que o Linux reconhece a impressora;

1. testar uma página simples de diagnóstico;

1. testar texto ASCII;

1. testar acentos usados no ticket;

1. testar uma linha com item, quantidade e preço;

1. testar um ticket completo;

1. testar a guilhotina usando o payload correto;

1. remover o cabo USB e confirmar o erro controlado;

1. desligar a impressora e confirmar `503` ou erro equivalente;

1. reconectar a impressora e repetir o teste;

1. enviar dois trabalhos simultâneos e confirmar que não há mistura;

1. repetir o mesmo `job_id` e confirmar que não há duplicação acidental;

1. executar uma reimpressão explícita com novo `job_id`;

1. confirmar que a reimpressão não cria pedido ou venda no sistema.

A aprovação da ponte deve significar que o trabalho foi aceito pelo transporte configurado. Não declare que o sistema consegue detectar todos os defeitos físicos do papel, da guilhotina ou do rolo se a impressora não fornecer esse retorno.

### Teste de integração com o navegador

Valide uma chamada equivalente à usada pelo frontend:

```bash
curl -i \
  -X POST \
  http://127.0.0.1:5000/imprimir \
  -H 'Content-Type: application/octet-stream' \
  -H 'X-Print-Job-Id: test-0001' \
  --data-binary @ticket-test.bin
```

Também valide a chamada feita pelo navegador, incluindo CORS, origem permitida e preflight `OPTIONS` quando necessário.

A ponte deve funcionar sem o diálogo de impressão do navegador. O navegador somente envia os bytes ao serviço local.

### Integração futura com o auto PDV

A tela normal do auto PDV será responsável por:

1. receber ou espelhar a pré-venda local;

1. mostrar os mesmos produtos, quantidades, total e referência da tela touch;

1. permitir o botão **Validar/Liberar ticket**;

1. criar a venda oficial no sistema depois da validação visual;

1. montar o payload ESC/POS;

1. enviar o payload à ponte Python;

1. mostrar sucesso ou erro da impressão;

1. mostrar **Reimprimir ticket** quando houver erro;

1. manter a reimpressão somente no estado local, como no PDV atual;

1. não criar uma segunda venda ao reimprimir.

A ponte não deve criar uma rota bancária nem escrever no banco do sistema. Ela deve retornar um resultado técnico para o frontend decidir se exibe impressão concluída ou reimpressão.

### Não alterar o PDV atual

Durante a implantação:

- não mude o método de impressão Bluetooth;

- não troque a implementação atual de `sendTicket` sem autorização;

- não altere a criação de vendas existentes;

- não adicione status de impressão ao modelo atual;

- não altere relatórios existentes;

- não mude o comportamento de dinheiro, saldo ou Pix do PDV atual;

- não compartilhe a fila da Tomate com a impressora Bluetooth;

- não faça migração de banco apenas para instalar a ponte.

Se for necessário alterar o frontend para chamar a ponte no auto PDV, faça a alteração somente no novo fluxo e documente todos os arquivos tocados. Primeiro apresente um resumo das mudanças e aguarde aprovação se a alteração atingir componentes compartilhados.

### Entregáveis obrigatórios

Ao concluir a implantação, entregue:

1. código completo da ponte Python;

1. arquivo de dependências com versões;

1. `.env.example`;

1. unidade `systemd`;

1. regra udev, somente se necessária;

1. script de instalação;

1. script de desinstalação;

1. script de teste;

1. testes automatizados;

1. README com instalação, configuração, diagnóstico e rollback;

1. exemplo de `curl`;

1. resultado dos testes sem impressora real;

1. resultado dos testes com a Tomate real;

1. identificação do método escolhido: USB direto ou CUPS;

1. identificação do modelo e do caminho USB descobertos;

1. lista de limitações conhecidas;

1. confirmação explícita de que o PDV atual não foi alterado, se isso for verdadeiro.

### Critérios de aceite

Considere a implantação aprovada somente quando:

- o serviço iniciar no Linux sem root, salvo necessidade documentada;

- escutar somente em `127.0.0.1`;

- responder a `/health`;

- aceitar `POST /imprimir` com bytes ESC/POS;

- imprimir na Tomate via USB;

- acionar a guilhotina quando o payload e o modelo permitirem;

- impedir mistura de dois trabalhos;

- detectar erro de impressora indisponível;

- não duplicar o mesmo trabalho acidentalmente;

- permitir reimpressão explícita;

- não criar vendas, pagamentos ou registros bancários;

- não persistir status de impressão no banco do sistema;

- não alterar o PDV atual;

- possuir documentação suficiente para reinstalação e remoção.

Se qualquer critério não puder ser confirmado, pare, explique a limitação e não declare a implantação concluída.

Ao final, apresente um relatório curto com:

- ambiente Linux detectado;

- modelo real da impressora;

- método de comunicação escolhido;

- arquivos criados fora do projeto;

- comandos executados;

- testes aprovados e reprovados;

- limitações;

- próximos passos necessários para integrar o auto PDV.

---

## Fim do prompt

Esse prompt foi preparado para a implantação futura da ponte Python. Ele não autoriza a alteração do PDV atual nem a execução da implantação sem uma aprovação posterior.
