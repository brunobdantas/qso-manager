# PU2BRU QSO Manager

[![Core Acceptance](https://github.com/brunobdantas/qso-manager/actions/workflows/release1-acceptance.yml/badge.svg)](https://github.com/brunobdantas/qso-manager/actions/workflows/release1-acceptance.yml)
[![Desktop](https://github.com/brunobdantas/qso-manager/actions/workflows/release2-local-app.yml/badge.svg)](https://github.com/brunobdantas/qso-manager/actions/workflows/release2-local-app.yml)
[![Integrations](https://github.com/brunobdantas/qso-manager/actions/workflows/release3-integrations.yml/badge.svg)](https://github.com/brunobdantas/qso-manager/actions/workflows/release3-integrations.yml)
[![Windows](https://github.com/brunobdantas/qso-manager/actions/workflows/release4-windows-installer.yml/badge.svg)](https://github.com/brunobdantas/qso-manager/actions/workflows/release4-windows-installer.yml)

**PU2BRU QSO Manager v2.7.0** é um gerenciador local-first para radioamadorismo que consolida, compara e reconcilia QSOs entre múltiplos logbooks, com foco em integridade de dados e escritas remotas auditáveis.

> **Status:** Windows 11 é o alvo de produção da v2.7.0. O aplicativo Android, em preview, roda o mesmo programa e tem as mesmas funções.

## Melhorias v2.7.0 — Android com as mesmas funções

- o app Android roda o mesmo programa do computador, com todas as telas e regras;
- logins guardados com a proteção do próprio aparelho, e arquivos salvos em Downloads;
- telas ajustadas para o celular.

## Melhorias v2.6.0 — conferir e corrigir QSOs

- avisa quando país, estado, grid, zonas ou IOTA de um QSO novo não combinam com o indicativo;
- corrige um QSO em todos os logbooks, com prévia e desfazer;
- depois de gravar no WRL, atualiza só os QSOs gravados, sem baixar o log inteiro.

## Melhorias v2.5.0 — WRL completo

- estado, IOTA e grid de 6 letras do QRZ preenchem o que falta no WRL, sem trocar nenhum valor;
- três gravações em paralelo, dentro do limite de 60 por minuto do WRL;
- ao chegar no limite do dia, para e deixa o resto na lista.

## Melhorias v2.4.0 — WRL alinhado com o QRZ

- cada QSO do WRL recebe o seu próprio grid, estado ou RST do QRZ, em lote;
- o LoTW serve de juiz: valor do QRZ que ele contradiz não é copiado;
- valor antigo guardado antes de gravar, com desfazer por gravação.

## Melhorias v2.3.0 — Conciliação por motivo

- casos agrupados por motivo, com uma decisão por grupo que dá para desfazer;
- detalhe do QSO com confirmações, campos que diferem e situação no Master;
- correções já preenchidas, sempre com prévia antes de gravar.

## Melhorias v2.2.0 — Painel com a rotina do dia

- fontes, eQSL → QRZ e Master em três passos, com o que ainda falta;
- Master e auditoria baixados com um clique;
- lista dos QSOs que ficam fora do Master e dos ajustes feitos, com o motivo.

## Melhorias v2.1.0 — novo eQSL → QRZ

- lista para aprovar ou ignorar cartões com até 5 minutos de diferença;
- QSOs com LoTW sempre recebem a marca do eQSL;
- cartões sem par separados por motivo;
- rotina automática opcional, desligada por padrão.

## Melhorias v2.0.9 — usabilidade

- QSL e Awards abre sem esperar a lista inteira, e a Conciliação filtra o log todo.
- O Log guarda os filtros e ganha linhas compactas; Esc fecha as janelas.

## Correção v2.0.8 — segurança e confiança na sincronização

- Usuário e senha do eQSL e do LoTW não ficam mais gravados no log do aplicativo.
- eQSL → QRZ: um QSO com problema não interrompe o lote, e o app avisa se algum deixar de aparecer como confirmado no QRZ.
- Os backups automáticos antigos deixam de se acumular.

## Correção v2.0.7 — nenhum indicativo fica fora do Master

- Os QSOs com indicativos que o UltimateAAC não reconhece, como W1AW/7OR, voltam a ser exportados. O programa mostra um aviso para eles.

## Correção v2.0.6 — estado confirmado e grid no Master

- Quando o LoTW confirma um estado e o grid de 6 caracteres fica em outro, o Master mantém o estado e reduz ou omite o grid.
- Zonas impossíveis para o grid ficam de fora, com registro na auditoria.

## Correção v2.0.5 — estado e grid no Master

- O estado do endereço da estação não vai mais para o Master quando o grid mostra que ela operava em outro lugar. QSOs confirmados no LoTW não mudam.

## Correção v2.0.4 — zona CQ no Master

- A zona do Club Log não substitui mais uma zona do QRZ que bate com a que o LoTW confirma para o mesmo grid.

## Correção v2.0.3 — Master sem QSOs fantasmas

- QSOs sem confirmação que só existem no LoTW ficam fora do Master e são listados na auditoria.
- Zonas CQ e ITU vêm do LoTW; sem ele, a zona CQ vem do Club Log e só depois do QRZ.

## Correção v2.0.2 — download do WRL

- Cada atualização baixa o logbook inteiro do World Radio League, em fatias iguais e em paralelo.
- Leituras no limite da API (120 por minuto, 100 QSOs por página), sem pausas por excesso de requisições.

## Correção v2.0.1 — Master ADIF para UltimateAAC

- Confirmação do LoTW não aparece mais como cartão recebido; datas de QSL só acompanham o status correspondente.
- Envios repetidos do mesmo QSO ao LoTW são unidos ao QSO certo.
- Texto reparado e gravado em ASCII, modos no padrão ADIF e frequência fora da banda omitida.

## Novidades v2.0.0 — interface nova e base modernizada

- **Interface redesenhada:** Painel com o estado do log, novo Log virtualizado para dezenas de milhares de QSOs, Conciliação unificada (fila + integridade) e paleta de comandos `Ctrl+K`.
- **Temas escuro, claro e alto contraste**, seguindo o tema do Windows por padrão; ícones e fontes embutidos, sem depender de internet.
- **Barra de status, notificações e telas de carregamento:** estado de cada fonte sempre visível, avisos que somem sozinhos e esqueletos no lugar de “Carregando…”.
- **Backup automático antes de atualizar o banco:** cópia verificada em `backups/pre-migration`; se a cópia falhar, nada é alterado.
- **Banco versionado com Alembic:** bancos das versões anteriores são adotados automaticamente, sem perda de dados.
- **App Android com o visual novo**, nos mesmos temas do desktop.
- Código: TypeScript gradual com tipos gerados da API, integradores de QRZ e eQSL unificados, Ruff, testes de interface (Vitest e Playwright).

## Novidades v1.1.3 — CRUD auditado dos logbooks

- **QRZ:** criar, editar campos descritivos e excluir por `LOGID`; toda edição/exclusão relê o QSO exato e valida sua identidade. O `REPLACE` preserva confirmações e não aceita alterar identidade, modo ou frequência.
- **World Radio League:** CRUD completo pelos endpoints REST oficiais, usando ID remoto e timestamp UTC ISO-8601.
- **Club Log:** criação e exclusão em tempo real; edição limitada à correção de indicativo pelo mecanismo oficial `QSLCALL`, com lote máximo de 10 exclusões.
- **HRDLog.net:** criar, editar e excluir pelo protocolo oficial `ADIFKey`; como não há API de leitura completa, o snapshot gerenciado continua sendo reconciliado por export ADIF.
- **eQSL e LoTW:** somente as operações realmente publicadas por cada serviço; nenhuma edição/exclusão é simulada.
- Prévia obrigatória, backup local antes da escrita, campos permitidos por plataforma, limite por lote, auditoria e confirmação digitada para exclusões permanentes.

## Melhorias v1.1.2 — saneamento e segurança operacional

- A visão geral separa os QSOs do QRZ das observações externas ainda sem pareamento; a união deixa de ser apresentada como log consolidado.
- Pendências são agrupadas por QSO e confirmações QSL não inflam mais a fila de problemas.
- Diferenças cadastrais de baixa relevância são normalizadas e separadas dos conflitos que exigem revisão.
- Fontes podem ficar fora do escopo sem apagar credenciais ou snapshots; o HRD local inicia fora do escopo.
- Planos de conciliação abrem sem seleção automática e explicam todos os bloqueios.
- O backup padrão exporta fielmente o QRZ; a união bruta fica disponível apenas para auditoria, com aviso explícito.
- A análise pesada de QSL passa a ser carregada sob demanda, reduzindo o tempo de abertura.

## Correção v1.1.1 — Club Log, PSK e falsos alertas

- Um Club Log que exporta `MODE=PSK` pode representar o mesmo QSO que `MODE=PSK31` no QRZ, quando indicativo, data, banda e segundo UTC coincidem e há evidência de frequência compatível; se o Club Log não informar frequência, a exigência é o mesmo segundo UTC.
- Se o PSK genérico puder corresponder a mais de um submodo específico, o caso exige revisão humana. PSK31/PSK63, FT8/FT4 e contatos de datas distintas continuam separados.
- `GF05` e `GF05TG` representam o mesmo grid com granularidades diferentes; deixa de ser uma divergência de localização.
- Diferenças em `QSL_SENT`/`QSL_RCVD` são tratadas por canal de QSL, não como conflito cadastral entre eQSL e QRZ.
- A versão atualizada invalida os caches de análise anteriores; **não é necessário apagar os logbooks nem reenviar contatos**.

## Melhorias v1.1.0 — Central de Integridade

- **P0 Conciliação por QSO:** quadro comparativo QRZ × WRL/Club Log/eQSL OutBox/HRDLog, com faltantes, sem pareamento, campos divergentes e coberturas por snapshot completo. Diferenças de totais não são confundidas com ausências reais.
- **P0 Duplicidades:** detecção conservadora por indicativo, data, banda, modo, horário, frequência, RST e grid; modos e bandas distintos não são automaticamente fundidos.
- **P0 Correções assistidas:** plano QRZ → provedor, prévia, seleção e confirmação para inclusão remota; operações de exclusão e edição continuam independentes e auditadas. Snapshots desatualizados, duplicados e contatos próximos são bloqueados.
- **P1 Exceções:** categorização de rejeições, autenticação e limites de API; monitor suspende novos pedidos automáticos a provedores com falhas recorrentes.
- **P1 Central de auditoria:** métricas, casos filtráveis, mudanças de estado, ações e evidências.
- **P1 QSL/DXCC:** oportunidades por DXCC e DXCC/banda/modo ainda sem evidência de confirmação, sem supor crédito de award.
- **P1 Decisões:** justificativas e evidências são persistidas em banco SQLite local, inclusive após reinício.
- **P2 Monitoramento:** opt-in para verificações e atualizações de leitura a cada 6–168 horas enquanto o aplicativo está aberto; sem CRUD automático.

### Como utilizar

Abra **Integridade** no menu. Atualize as fontes em **Fontes**, analise os cartões de cada plataforma e os casos. Para conciliar, escolha **Planejar QRZ → provedor**, revise, selecione os contatos e confirme o envio. Para exceções ou duplicidades, registre a decisão com justificativa. A aba **QSL / DXCC** apresenta oportunidades; **Decisões e auditoria** mantém o histórico. O **Monitoramento** só é ativado com sua autorização explícita.

## O que o produto faz

- consolida QRZ, World Radio League, Club Log, eQSL, LoTW, HRDLog e ADIF do Ham Radio Deluxe;
- pesquisa e compara QSOs sem precisar abrir cada plataforma;
- identifica ausências, divergências e duplicidades prováveis;
- mantém snapshots locais das fontes online;
- atualiza fontes remotas em paralelo com progresso por provedor e isolamento de falhas;
- usa evidências do eQSL Inbox e LoTW para análise de confirmação;
- mantém **LoTW completo e incremental**: QSOs aceitos + confirmações, usando cursores oficiais para baixar apenas deltas após a primeira carga;
- sincroniza confirmações recebidas no eQSL para o QRZ com política conservadora;
- oferece comparação avançada de arquivos ADIF;
- gera um **Master ADIF para awards** combinando QRZ + LoTW (e a zona CQ do Club Log) com política conservadora, auditoria e bloqueio automático contra regressão de cobertura;
- preserva backups e histórico de atividade;
- armazena credenciais localmente de forma criptografada.

## Integrações

| Fonte | Ler | Criar | Editar | Excluir | Observação |
| --- | :---: | :---: | :---: | :---: | --- |
| QRZ | ✅ | ✅ | ✅ restrita | ✅ | Campos descritivos; identidade e QSL protegidos |
| World Radio League | ✅ | ✅ | ✅ | ✅ | CRUD REST por ID remoto |
| Club Log | ✅ | ✅ | `CALL` | ✅ | `QSLCALL`; exclusão por identidade exata |
| eQSL OutBox | ✅ | ✅ | — | — | API pública documenta importação |
| eQSL Inbox | ✅ | — | — | — | Evidência de QSL recebida |
| LoTW | ✅ | — | — | — | Log aceito + evidência de QSL |
| HRDLog.net | ADIF | ✅ | ✅ | ✅ | Escrita oficial por chave ADIF |
| Ham Radio Deluxe local | ADIF | — | — | — | Fonte manual; banco local não é alterado |

As capacidades variam de acordo com a API pública oferecida por cada serviço. O QSO Manager não inventa operações que o provedor não documenta ou não permite.

Veja a pesquisa técnica e os limites operacionais em [Capacidades de escrita das APIs](docs/API_WRITE_CAPABILITIES.md).

## Downloads paralelos das fontes

A página **Fontes** permite atualizar todas as integrações remotas de uma vez. Os downloads independentes são executados em paralelo, com até seis workers, e a interface acompanha:

- percentual geral por fontes concluídas;
- estado individual de cada fonte: fila, baixando, concluído ou falha;
- quantidade de registros e duração por fonte concluída;
- falhas isoladas, sem descartar snapshots válidos das demais fontes.

Cada snapshot só é substituído depois que o download daquela fonte termina e é processado com sucesso. Uma falha em Club Log, LoTW, QRZ ou outra integração não apaga a cópia local anterior e não interrompe os demais downloads.

## LoTW completo e incremental

Na primeira atualização após instalar a v1.1.0, o LoTW migra o snapshot antigo de confirmações para o **log completo de QSOs aceitos**. Nas atualizações seguintes, o QSO Manager usa os marcadores `APP_LoTW_LASTQSORX` e `APP_LoTW_LASTQSL` para consultar somente QSOs/QSLs novos ou atualizados. O snapshot local continua completo; somente o tráfego remoto passa a ser incremental.

## eQSL → QRZ

A Central de QSL pode atualizar o QRZ a partir das confirmações recebidas no eQSL Inbox.

Uma atualização automática só é elegível quando houver:

1. mesmo CALL normalizado;
2. mesma data do QSO;
3. mesma banda;
4. modo compatível;
5. diferença de horário de no máximo 2 minutos;
6. relação estritamente 1:1;
7. data explícita de recebimento no eQSL;
8. LOGID estável no QRZ.

O sistema altera exclusivamente:

```text
EQSL_QSL_RCVD = Y
EQSL_QSLRDATE = <data explícita do eQSL>
```

Antes da primeira gravação, o lote inteiro passa por preflight. O sistema cria backup local e backup do ADIF live, executa um canário, busca o LOGID novamente antes de cada alteração e valida o registro após o `REPLACE`.

Campos protegidos — incluindo identidade do QSO, `CONTEST_ID` e confirmação/data LoTW — não podem mudar silenciosamente. Qualquer regressão interrompe o lote.

Casos ambíguos, colisões, ausência de data ou pareamentos fora da janela automática permanecem fora da gravação.

## Master ADIF para awards

Na área **Ferramentas → Master para awards**, o desktop usa por padrão os snapshots de QRZ, LoTW e Club Log já carregados em **Fontes**, sem exigir novo upload. O Club Log é opcional e fornece só a zona CQ dos QSOs sem zona no LoTW. O modo de arquivos externos continua disponível como opção avançada e nada é escrito em plataformas remotas.

A rotina usa pareamento conservador: primeiro por identidade e horário exatos; apenas pares 1:1 dentro de uma janela curta podem ser aproximados. Casos ambíguos permanecem separados e bloqueiam a exportação segura. O QRZ é usado para enriquecer metadados como IOTA e grids; o LoTW prevalece nos campos geográficos de award, inclusive nas zonas. QSOs sem confirmação que só existem no LoTW ficam fora do Master e aparecem na auditoria. Antes de liberar o download, o sistema compara métricas protegidas — DXCC, grids, IOTA e cobertura de estados por FT8/FT4. Regressões críticas bloqueiam o Master. Divergências de grid que não podem ser preservadas simultaneamente sem duplicar um QSO são mantidas como alertas auditados, com preferência conservadora pela localização do LoTW.

O relatório de auditoria registra conflitos, pareamentos ambíguos, hashes SHA-256 das fontes e do Master gerado. A indicação **SAFE** é uma validação interna do QSO Manager sobre integridade da fusão; não substitui a validação das entidades emissoras de awards.

## Segurança e privacidade

O Windows desktop opera localmente e publica a API somente em `127.0.0.1`.

Dados persistentes:

```text
%LOCALAPPDATA%\PU2BRU QSO Manager\
```

Banco principal:

```text
%LOCALAPPDATA%\PU2BRU QSO Manager\data\qso_manager.db
```

Snapshots das fontes:

```text
%LOCALAPPDATA%\PU2BRU QSO Manager\cloud_snapshots\
```

As credenciais cadastradas em **Fontes** são armazenadas localmente pelo credential store criptografado. A interface não devolve segredos completos depois de salvos.

Consulte [SECURITY.md](SECURITY.md) antes de reportar qualquer problema envolvendo credenciais, dados privados ou escrita remota.

## Instalação — Windows 11

O artefato de produção é:

```text
PU2BRU-QSO-Manager-Setup-v1.1.0.exe
```

Ele é gerado pelo workflow **Build · Windows Installer** e inclui o runtime necessário. Não é necessário instalar Python, Node.js ou npm.

A atualização/reinstalação do programa não remove os dados persistentes do usuário.

### SmartScreen

A v1.1.0 ainda não possui assinatura digital de code signing. O Windows pode exibir **Editor desconhecido**. Use somente o instalador produzido pelo workflow oficial deste repositório e valide sua origem antes da execução.

## Desenvolvimento

Requisitos:

- Python 3.12+
- Node.js 22+

No Windows:

```powershell
powershell -ExecutionPolicy Bypass -File .\setup.ps1
start.bat
```

Testes locais:

```powershell
test.bat
python scripts/verify_product_parity.py
python scripts/verify_production.py
```

Build do frontend:

```powershell
cd frontend
npm ci
npm run build
```

## Qualidade e release gates

A v1.1.0 exige, no CI:

- suíte de acceptance imutável;
- regressão completa do backend;
- build do frontend;
- verificação de integrações;
- contrato de capacidades do produto;
- verificação de metadados de produção;
- build PyInstaller;
- self-test do executável empacotado;
- GUI smoke test do executável empacotado;
- build Inno Setup;
- instalação silenciosa;
- self-test e GUI smoke test da cópia instalada.

A estratégia completa está em [docs/PRODUCTION_READINESS.md](docs/PRODUCTION_READINESS.md).

## Arquitetura

Modelo persistente de reconciliação:

```text
RawQSO -> NormalizedQSO -> QSOIdentity -> LogicalQSO -> QSOSourceLink
```

Snapshots de provedores são mantidos separados do modelo persistente para impedir que uma atualização de API reescreva silenciosamente a base reconciliada.

Mais detalhes: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Documentação do projeto

- [Changelog](CHANGELOG.md)
- [Arquitetura](docs/ARCHITECTURE.md)
- [Produção e release](docs/PRODUCTION_READINESS.md)
- [Segurança](SECURITY.md)
- [Contribuição](CONTRIBUTING.md)
- [Suporte](SUPPORT.md)

## Escopo de plataforma

| Plataforma | Estado |
| --- | --- |
| Windows 11 | **Produção** |
| Android | **Preview**, mesmas funções |

O app Android leva dentro dele o mesmo backend e a mesma interface do Windows (veja [mobile/README.md](mobile/README.md)). Os dados ficam no aparelho: celular e computador não trocam decisões, logins nem histórico. Exige Android 10 ou mais novo, de 64 bits.
