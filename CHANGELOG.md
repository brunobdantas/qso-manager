## [1.1.1] - 2026-11-09

### Correção de falso QSO ausente no Club Log

- Regressão LU7EAT de 02/11/2015 às 23:03 UTC: QRZ PSK31 e Club Log PSK são conciliados como um único contato quando a evidência de banda, tempo e frequência sustenta o pareamento.
- Proteções contra confundir contatos distintos PSK31/PSK63 e FT8/FT4 ou correspondências ambíguas.
- Precisão Maidenhead (GF05 × GF05TG) deixa de aparecer como divergência de localização.
- `QSL_SENT` e `QSL_RCVD` não são comparados como campos cadastrais entre provedores com canais de QSL distintos.
- Testes com registros reproduzindo o caso informado pelo usuário.

## [1.1.0] - 2026-11-09

### Integridade, inteligência e monitoramento

- Conciliação por QSO do QRZ contra cada snapshot completo e métricas auditáveis por provedor.
- Motor de detecção de duplicidades com regras conservadoras e decisões de revisão.
- Inclusões assistidas do QRZ com prévia, assinatura de snapshots, confirmação e execução em lote auditada.
- Exceções persistentes de provedor, classificação de falhas e bloqueio de tentativas automáticas repetidas.
- Central de integridade com páginas de casos, QSL/DXCC, auditoria e monitoramento.
- Decisões e evidências persistidas em SQLite no armazenamento de usuário.
- Monitoramento opcional somente leitura, em intervalos de 6 horas ou mais enquanto o aplicativo estiver em execução.
- Revalidação da elegibilidade imediatamente antes de escritas em lote.

## [1.0.9] - 2026-11-09

### Cold start e atualização de fontes

- Mantém em disco o resultado das análises do workspace e QSL (gzip), reaproveitando-o na abertura seguinte quando os snapshots estão iguais.
- Invalida automaticamente o cache quando qualquer snapshot muda ou a versão do aplicativo é atualizada.
- Abre a interface e o status das fontes antes de executar a análise pesada.
- Permite atualizar uma fonte em segundo plano com progresso por página, sem bloquear a tela.
- WRL tenta páginas maiores (250), recuando para 100 quando a API rejeitar a solicitação; a paginação por cursor permanece sequencial.
- Oferece importação do ADIF completo exportado do WRL, evitando centenas de chamadas à API na carga inicial.
- ADIF WRL inválido não substitui o snapshot e registros sem ID remoto são bloqueados para alterações/exclusões via API.
- Testes de regressão para cache persistente, invalidação e ingestão WRL.

## [1.0.8] - 2026-11-09

### Desempenho e gestão remota

- interface utilizável antes da reconciliação completa; execução da análise em segundo plano;
- cache persistente e validado dos resumos dos snapshots, sem carregar todas as linhas em chamadas de status;
- WRL com medição de páginas/contatos, retentativas apenas para GET e proteção de cursor;
- interface para simular e executar inclusão, atualização e exclusão de QSOs conforme capacidade da API;
- bloqueio de publicação automática de duplicidades prováveis; status por registro em operações em lote;
- atualizações em lote com falha parcial explícita e sem exclusão implícita da origem;
- testes de regressão para cache de snapshots e paginação do WRL.

# Changelog

## [2.7.0] - 2027-01-01

### Android com as mesmas funções do computador

- O app Android passa a rodar o mesmo backend e a mesma interface do Windows, no lugar do app separado de consulta.
- Logins protegidos pelo Keystore do Android; arquivos salvos em Downloads/QSO Manager.
- Downloads e gravações continuam com a tela apagada.
- Telas ajustadas para o celular: detalhe do QSO, conferência de QSOs novos, comparação de ADIF e Fontes.
- CI: testes do backend com os pacotes do app e abertura do app num Android emulado.

## [2.6.0] - 2026-12-31

### Conferência dos QSOs novos

- Avisa quando país, estado, grid, zonas CQ/ITU ou IOTA de um QSO não combinam com o indicativo, com a sugestão e o motivo. Fica no Painel, na aba "QSOs novos" da Conciliação e no detalhe do QSO.
- Indicativos como W1AW/9WI são lidos como Estados Unidos (WI), e não como Malásia. A tabela de prefixos é a do AD1C, de 24/12/2026.
- O que o LoTW confirma não gera aviso. "Está certo" vale para a estação e pode ser desfeito.
- A conferência só lê as cópias locais. O botão "Corrigir…" leva a sugestão para a tela de correção, que mostra a prévia antes de gravar. O país continua sendo corrigido no site do QRZ.

### "Corrigir no WRL" sem baixar o log inteiro de novo

- Depois de gravar no WRL (corrigir, incluir ou apagar QSOs, um ou em lote), o app atualiza só os QSOs gravados com o que o próprio WRL devolve, em vez de baixar o log inteiro (cerca de 2 minutos para 28 mil QSOs). Se o WRL não devolver o QSO, o app o lê uma vez; se nem isso der, baixa o log inteiro como antes.
- O botão Atualizar continua baixando o log inteiro do WRL: cerca de 2 minutos é o piso da API (100 QSOs por página, 120 leituras por minuto).

### Corrigir um QSO em todos os logbooks

- Botão "Corrigir" no detalhe do QSO: grid, estado, condado, IOTA, zonas, nome, QTH, RST e comentário. Antes de gravar, a prévia mostra o que muda em cada logbook e por que algum não muda.
- Quando a gravação pela API do QRZ pode apagar a estrela ou a marca S, 2 ou R, o QRZ vem desmarcado e com aviso. Com outro QSO da mesma estação a menos de 30 minutos, na mesma banda, a gravação no QRZ fica bloqueada.
- Cada gravação é conferida no próprio logbook (o HRDLog não permite) e pode ser desfeita: na própria tela, no QSO ou em Conciliação. Desfazer não traz de volta uma estrela perdida.
- "Corrigir no WRL…" usa essa prévia. Adicionar e excluir ficam em "Adicionar ou excluir".

## [2.5.0] - 2026-12-30

### Preencher no WRL o que falta

- Novo grupo "Falta no WRL" em "Alinhar o WRL com o QRZ…": estado e IOTA vazios no WRL, e grid de 4 letras que o QRZ tem com 6.
- Nada é trocado nesse grupo. Grid padrão, IOTA de outro país, estado inválido ou que o LoTW contradiz ficam de fora.
- O download do WRL passa a ler a IOTA. Parques e cumes já gravados no contato são mantidos.
- Três gravações em paralelo, dentro do limite do WRL. No limite do dia, a gravação para e o resto continua na lista.
- Estado e IOTA são gravados antes dos grids mais longos.
- O grupo IOTA EU-155 passa a valer só para a Itália, também no Master.
- Mais 15 grids padrão reconhecidos como suspeitos.

## [2.4.1] - 2026-12-29

- **IOTA de outro país fora do Master.** Um grupo IOTA que não existe no país do QSO é omitido, mesmo confirmado no LoTW. Se a outra fonte traz um grupo válido, ele é usado.
- Nada é omitido sem o país do QSO, em estação /MM ou quando o grupo não está na tabela.
- Cada caso aparece na auditoria do Master.

## [2.4.0] - 2026-12-29

### Alinhar o WRL com o QRZ

- Gravação em lote no WRL do grid, estado e RST do QRZ, cada QSO com o seu próprio valor.
- Três grupos: o LoTW concorda com o QRZ, sem prova no LoTW, e QRZ possivelmente errado, que só é mostrado.
- Cada QSO é lido no WRL antes e depois de gravar. O que mudou no WRL depois do download não é mexido.
- O valor antigo é guardado antes da gravação, e cada gravação pode ser desfeita.
- Botão para parar, ritmo dentro do limite do WRL, e parada se a primeira gravação ou três seguidas falharem.

## [2.3.1] - 2026-12-29

- **Aviso de cópia:** se o QRZ criar um segundo registro em vez de atualizar o QSO, o resultado mostra os dois LOGIDs. A gravação para na segunda cópia.
- O QSO original não volta para a lista de aprovação enquanto a cópia marcada existir.
- O aplicativo não apaga a cópia sozinho.

## [2.3.0] - 2026-12-28

### Conciliação por motivo e novo detalhe do QSO

- A Conciliação agrupa os casos por motivo, dos mais raros aos mais comuns. "Manter o QRZ e tirar da fila" resolve o grupo inteiro, é local e pode ser desfeito.
- Um QSO tirado da fila volta se os dados dele mudarem. Uma decisão tomada sobre uma fila antiga é recusada.
- A lista QSO por QSO e a Integridade continuam disponíveis e seguem as mesmas decisões.
- O detalhe do QSO mostra as confirmações, só os campos que diferem e a situação no Master, com anterior, próximo e correções já preenchidas. Toda gravação remota continua com prévia e confirmação.

## [2.2.0] - 2026-12-28

### Painel com a rotina do dia

- Três passos no Painel: atualizar as fontes, levar o eQSL para o QRZ e gerar o Master. "Fazer os passos restantes" para na revisão do eQSL, que continua pedindo confirmação antes de gravar.
- Master e auditoria baixados juntos. A montagem é feita uma vez por conjunto de fontes e reaproveitada até algum log mudar.
- O Painel avisa quando as fontes mudaram depois do último Master.
- Ferramentas mostra os QSOs que ficaram fora do Master e os ajustes feitos, com motivo, busca e filtros.

## [2.1.0] - 2026-12-28

### Novo eQSL → QRZ

- Lista para aprovar ou ignorar os cartões com até 5 minutos de diferença, inclusive na virada do dia.
- QSOs confirmados pelo LoTW são sempre gravados; a perda do status do QRZ só gera aviso, depois de até 3 minutos de espera.
- Cartões sem par separados por motivo; relatórios de radioescuta não confirmam QSOs.
- Leitura e conferência no QRZ em blocos, com volta automática à leitura individual.
- Rotina automática opcional, desligada por padrão.

## [2.0.9] - 2026-12-28

### Usabilidade

- QSL e Awards: a lista de confirmações é carregada em páginas de 50, com filtro por eQSL ou LoTW. Antes a tela baixava 52 MB e desenhava mais de dez mil linhas.
- Conciliação: os filtros valem para a fila inteira, e o contador e a lista mostram o mesmo número. As fontes são comparadas com o QRZ, e "07" e "+07" contam como o mesmo RST. Só os campos que diferem ficam destacados.
- Log: os filtros são mantidos ao trocar de área, com "Limpar filtros" e "Linhas compactas".
- As janelas fecham com Esc e devolvem o foco para onde ele estava.
- Nenhum texto menor que 12 px; termos técnicos em português.

## [2.0.8] - 2026-12-28

### Segurança e confiança na sincronização

- O log do aplicativo não registra mais usuário e senha do eQSL e do LoTW. Na primeira abertura, os logs antigos são limpos e reduzidos.
- eQSL → QRZ: um QSO recusado é informado e pulado, sem parar o lote. A rodada só para se a chave for recusada, se a primeira gravação não conferir ou após falhas seguidas.
- eQSL → QRZ: o app confere se o QSO continua confirmado no QRZ depois da gravação e avisa quando não continua. Após três perdas na mesma rodada, os demais QSOs confirmados não são alterados.
- Backups automáticos completos: ficam os 10 mais recentes e o último de cada mês, por fonte. As cópias ADIF dos QSOs alterados não são apagadas.
- Ações em lote fazem uma única cópia do log por rodada, em vez de uma por QSO.

## [2.0.7] - 2026-12-28

### Master ADIF para o UltimateAAC

- Os QSOs com indicativos que o UltimateAAC não reconhece, como W1AW/7OR e KM6RM, voltam ao Master. A 2.0.6 os deixava de fora. O UltimateAAC mostra um aviso para eles e não lhes dá crédito.
- As demais regras da 2.0.6 não mudam.

## [2.0.6] - 2026-12-28

### Master ADIF para o UltimateAAC

- Nos QSOs que o LoTW confirma com um estado, mas com um grid de 6 caracteres que fica em outro, o estado é mantido e o grid é reduzido a 4 caracteres. Se nem o grid de 4 caracteres combina, ele é omitido, desde que outro QSO da mesma banda já tenha esse grid. Antes, o UltimateAAC creditava o estado vizinho.
- Nos QSOs sem confirmação no LoTW, o estado passa a ser conferido com o grid de 6 caracteres.
- Zonas CQ e ITU impossíveis para o grid são omitidas: estações embarcadas (/MM), zona CQ 2 no Canadá abaixo de 50 graus norte, e zonas que contrariam as demais estações do mesmo grid no LoTW.
- Indicativos que o UltimateAAC não reconhece, como W1AW/7OR, ficam fora do Master. O programa não dá nenhum crédito a esses QSOs.
- Tudo aparece na auditoria em CSV.

## [2.0.5] - 2026-12-28

### Master ADIF para o UltimateAAC

- Nos QSOs sem confirmação no LoTW, o estado e o condado são omitidos quando não cabem no grid. Eles vêm do endereço da estação no QRZ, e o grid é o que ela transmitiu.
- Nos Estados Unidos, uma zona CQ do QRZ ou do Club Log que não existe no estado ou no grid é trocada pela correta, ou omitida quando o grid cobre mais de uma.
- O grid AA00, que o QRZ usa quando a estação não informou a localização, é omitido.
- "PR" não é mais enviado como estado em estações de Porto Rico com indicativo do continente.
- Toda omissão ou troca aparece na auditoria em CSV.

## [2.0.4] - 2026-12-28

### Master ADIF para o UltimateAAC

- A zona CQ do Club Log, que é estimada pelo indicativo, não substitui mais uma zona do QRZ que bate com a que o LoTW confirma para o mesmo grid. Quando o QRZ não tem zona e o Club Log discorda do LoTW para aquele grid, vale a do LoTW.

## [2.0.3] - 2026-12-27

### Master ADIF para o UltimateAAC

- QSOs sem confirmação que só existem no LoTW ficam fora do Master. O LoTW nunca apaga um QSO, então os excluídos do QRZ voltavam e geravam crédito falso de awards. Os confirmados continuam, os casos ambíguos continuam bloqueando a exportação, e a auditoria CSV lista cada QSO deixado de fora (seção `excluded`).
- Zonas CQ e ITU: o LoTW confirmado prevalece sobre o QRZ em qualquer divergência. Sem zona no LoTW, valem o histórico e o consenso do LoTW e, depois deles, a zona CQ do Club Log. O QRZ fica por último.
- A cobertura mínima exigida do Master não conta os QSOs deixados de fora.
- A tela mostra o snapshot do Club Log e a quantidade de QSOs deixados de fora. Sem o Club Log carregado, o Master é gerado do mesmo jeito.
- A busca de envios repetidos do LoTW compara só QSOs do mesmo indicativo, data, banda e modo. Em um log de 28 mil QSOs, a montagem caiu de cerca de 2 minutos para 15 segundos.

## [2.0.2] - 2026-12-13

### Download completo do World Radio League mais rápido

- Cada "Atualizar" baixa o logbook inteiro do WRL, para trazer edições e exclusões feitas no site (a API não informa o que mudou).
- O download é dividido em fatias com a mesma quantidade de QSOs, calculadas pelas datas do último download, e as fatias são baixadas em paralelo. Assim nenhuma parte longa fica sendo paginada sozinha no fim.
- As leituras usam o limite de 120 por minuto da API inteiro, guiadas pelos cabeçalhos `X-RateLimit-*`, e param logo antes de estourar. O download não toma mais as pausas do erro 429. Sem esses cabeçalhos, o ritmo fica em 115 leituras por minuto.
- Páginas de 100 QSOs direto (o máximo da API), sem a tentativa de 250 que o WRL sempre recusava.
- Corrigido no modo incremental (não usado pelo botão Atualizar): a quantidade de QSOs da página (`meta.count`) era tratada como total do logbook, e uma data de QSO no futuro escondia os QSOs novos.

## [2.0.1] - 2026-12-13

### Master ADIF para o UltimateAAC

- A confirmação do LoTW chega nos campos `LOTW_QSL_RCVD`/`LOTW_QSLRDATE` e nunca mais como cartão recebido (`QSL_RCVD`/`QSLRDATE`). Datas de QSL só saem quando o status correspondente indica recebido ou enviado, como pede o ADIF.
- O mesmo QSO enviado mais de uma vez ao LoTW é unido ao QSO reconciliado mais próximo (quando ele é o único mais próximo) ou à cópia confirmada. USB/LSB do QRZ casa com SSB do LoTW.
- Texto com acentos corrompidos (UTF-8 lido como Latin-1) é reparado, e todo o arquivo é gravado em ASCII, como o formato ADI exige; estados e condados corrompidos são omitidos e registrados na auditoria.
- Modos gravados como MODE + SUBMODE do ADIF (USB/LSB → SSB, FT4/JS8/MFSK16 → MFSK, DSTAR → DIGITALVOICE, PSK31/63/125 → PSK).
- Frequência fora da banda do QSO é omitida, mantendo a banda, e registrada na auditoria.

## [2.0.0] - 2026-12-13

Versão de modernização: interface nova, temas, base de código renovada e backup automático antes de atualizar o banco. Bancos da 1.1.x são atualizados sozinhos na primeira abertura, com cópia de segurança prévia.

### Mobile com o visual novo

- O app Android usa os mesmos tokens de design do desktop, agora em `shared/ui/tokens.css`: temas escuro, claro e alto contraste. Ele segue o tema do celular por padrão, e um botão no topo troca o tema, que fica salvo com a mesma chave do desktop.
- Ícones Lucide no menu e no topo, fontes Inter e JetBrains Mono embutidas, menu com os mesmos nomes do desktop (Painel, Log, Conciliação, QSL, Fontes e Ferramentas) e textos pequenos aumentados para leitura no celular.
- Removidos `mobile/src/App.jsx` e `mobile/src/mobile.css`, que não eram usados.

### TypeScript no frontend

- TypeScript gradual: `lib/` (API, formatação, rotas, temas, confirmações, notificações) e os componentes novos (barra de status, notificações, esqueletos, paleta Ctrl+K) agora são `.ts`/`.tsx` com `strict`; o restante continua em JavaScript e pode migrar aos poucos.
- Tipos da API gerados do OpenAPI do FastAPI (`src/api/schema.d.ts`). `apiGet()` recusa em tempo de compilação um caminho ou parâmetro que o backend não tem.
- Tipos de domínio (`src/types/domain.ts`) para fontes, pendências, linhas do log e jobs de sincronização.
- CI: `npm run typecheck` e `npm run api:check`, que falha se os tipos da API ficarem desatualizados em relação ao backend.

### Integradores de QRZ e eQSL unificados

- Um único adaptador por plataforma: `QRZCloudAdapter` (`adapters/qrz_cloud.py`) e `EQSLCloudAdapter` (`adapters/eqsl_cloud.py`) reúnem o código das versões antiga e reforçada, que antes conviviam como classe base e subclasse.
- Novo registro `adapters/providers.py` (`PROVIDERS`, `adapter_for`) com QRZ, WRL, Club Log, eQSL e HRDLog. O registro não depende mais de qual módulo é importado primeiro.

### Barra de status, notificações e carregamento

- Barra de status fixa no rodapé: cada fonte com indicador de estado e há quanto tempo foi atualizada, o progresso da atualização em andamento, os casos pendentes da Conciliação e o botão Atualizar tudo.
- Avisos globais viram notificações (toasts) que somem sozinhas; erros ficam mais tempo, são anunciados a leitores de tela e podem ser fechados.
- Esqueletos de carregamento no Log, na Conciliação, na Central de QSL e no detalhe do QSO, no lugar de textos “Carregando…”. Respeitam a preferência de movimento reduzido.

### Backup antes de atualizar o banco

- Antes de qualquer migração num banco que já tem dados, o QSO Manager salva uma cópia consistente em `backups/pre-migration` (API de backup online do SQLite), confere a cópia com `PRAGMA integrity_check` e guarda as 10 mais recentes.
- Se a cópia falhar (por exemplo, por falta de espaço em disco), a atualização não é feita, o banco fica intacto e o aplicativo explica o motivo.
- Testes de upgrade de um banco da 1.1.3 com dados, rodando também no Windows do CI.

### Backend mais sólido (modernização, fase 3)

- Esquema do banco versionado com **Alembic**: instalações novas são criadas pelas migrações, e bancos de versões anteriores são adotados automaticamente, sem perda de dados.
- Corrige bancos antigos sem as colunas de janela de cobertura das importações (`coverage_start`, `coverage_end`, `coverage_metadata`).
- `datetime.utcnow()` (obsoleto no Python 3.12) substituído por `utc_now()`, mantendo o mesmo formato gravado.
- Falhas antes silenciosas (gravação de auditoria, resultado de sincronização, fechamento de conexões, proteção DPAPI da chave local) agora são registradas no log.
- Módulos renomeados sem sufixos de versão (`product_service`, `online_service`, `qrz_cloud`, `eqsl_cloud`, `online_providers`); classes `ProductService` e `OnlineService`.
- Ruff no CI; imports e variáveis sem uso removidos; script legado quebrado `backend/scripts/verify_release.py` e a dependência `aiofiles`, sem uso, removidos.
### Conciliação unificada e busca global (modernização, fase 2, parte 3)

- Pendências e Integridade viram uma só área, **Conciliação**: a aba Fila lista faltantes, divergências e duplicados; a aba Integridade mantém casos por fonte, QSL/DXCC, auditoria e monitoramento (com URL própria, `#/integrity`).
- Comparação lado a lado por fonte, com os campos divergentes destacados e as fontes ausentes indicadas; navegação na fila com `j`/`k` ou setas.
- Correções e exclusões continuam passando por prévia, confirmação e verificação; a nova tela só lê.
- Paleta de comandos (`Ctrl+K` / `Cmd+K`): ir para qualquer área, atualizar fontes, recalcular a conciliação ou abrir um QSO pelo indicativo.
- Menu renomeado conforme o protótipo: Painel, Log, Conciliação, QSL e Awards, Fontes, Ferramentas.

### Novo Log (modernização, fase 2, parte 2)

- Log carregado com TanStack Query em páginas de 200 contatos, buscando a próxima página automaticamente ao rolar.
- Tabela virtualizada (`@tanstack/react-virtual`): logs com dezenas de milhares de QSOs rolam sem travar.
- Visões rápidas: Todos, Sem QSL, Divergências e Duplicados; busca com debounce e filtros de banda, modo, provedor e ausência.
- Seleção em lote, exportação ADIF, painel de detalhes e ações em lote mantidos.
- Testes unitários do Log e teste E2E com importação de 450 contatos.

### Rotas e novo Painel (modernização, fase 2, parte 1)

- Cada área tem sua própria URL (`#/log`, `#/sources`…): o botão voltar, os favoritos e abrir em outra janela passam a funcionar. O item ativo do menu é anunciado a leitores de tela.
- Novo Painel, conforme o protótipo aprovado: manchete com o estado do log, resumo de casos por tipo, indicadores clicáveis, os 5 casos prioritários e o estado de cada fonte com a última atualização.
- Em uma instalação nova, o Painel orienta a configurar as fontes em vez de dizer que o log está em dia.

### Design system e temas (modernização, fase 1)

- Tokens de design em `frontend/src/styles/tokens.css` (hoje `shared/ui/tokens.css`): todas as cores da interface agora vêm de variáveis semânticas (fundo, superfície, linha, texto, destaque, sucesso, alerta, erro), no lugar de 241 cores fixas.
- Temas escuro, claro e alto contraste. Sem escolha explícita, o app segue o tema do Windows; a escolha fica salva no computador.
- Ícones SVG (Lucide) na navegação, no lugar dos caracteres Unicode.
- Fontes Inter e JetBrains Mono incluídas no pacote, sem depender de internet.
- Diálogo de confirmação acessível no lugar dos 8 `window.confirm`: título, texto completo, foco no botão de confirmação, Esc cancela e o foco volta ao ponto de origem. A confirmação digitada `EXCLUIR` para exclusões remotas continua igual.
- Foco visível em todos os controles e respeito a `prefers-reduced-motion`.

### Fundação do frontend desktop (modernização, fase 0)

- `App900.jsx` (3.787 linhas) dividido em módulos: `lib/` (API, formatação, constantes, versão), `components/` e `pages/`. Nenhuma mudança visual ou de comportamento: capturas de tela de todas as áreas são idênticas pixel a pixel às da v1.1.3.
- Vite 8 e `@vitejs/plugin-react` 6 no build do desktop.
- ESLint e Prettier, com o CSS do design system formatado de forma legível.
- Vitest e Testing Library com os primeiros testes de componentes, cliente da API e formatação.
- Teste de fumaça com Playwright que sobe o backend real com dados vazios e abre todas as áreas sem erros.
- CI do desktop roda lint, formatação, testes unitários e teste de fumaça.
- Gates de release leem a versão em `frontend/src/lib/version.js` e os marcadores de capacidade em toda a árvore `frontend/src`.
- Limpeza do timer de inicialização quando o app é desmontado.

## [1.1.3] - 2026-11-10

### CRUD auditado por plataforma

- QRZ com edição segura por `INSERT OPTION=REPLACE`, pré-leitura exata, preservação de confirmações, verificação pós-escrita e exclusão por `LOGID`.
- World Radio League com criação, edição e exclusão REST; correção do payload de criação para timestamp UTC ISO-8601.
- Club Log com correção de indicativo via `QSLCALL`, exclusão exata e limite de segurança de 10 registros por lote.
- HRDLog.net com `INSERT`, `UPDATE` e `DELETE` segundo a biblioteca oficial do mantenedor, usando `ADIFKey` com `CALL`, `QSO_DATE` e `TIME_ON`.
- Snapshot HRDLog atualizado atomicamente após respostas confirmadas, sem fingir uma API de leitura completa inexistente.
- eQSL, LoTW e HRD local permanecem limitados às operações oficialmente disponíveis.
- Matriz dinâmica de capacidades, campos editáveis por provedor, prévia obrigatória, backup e confirmação digitada para exclusão.
- Testes simulados para todos os contratos de escrita, sem modificar contas reais.

## [1.0.7] - 2026-09-30

### Award Master Safe V6

- permite histórico CQZ/ITUZ do mesmo indicativo + mesmo DXCC + grid4 corrigir um QSO com grid6/8 quando faltam confirmações na precisão exata;
- mantém proibido qualquer fallback geográfico entre indicativos diferentes para uma precisão de grid mais grosseira;
- adiciona segunda passagem de deduplicação para registros somente-LoTW próximos de um QSO QRZ+LoTW já reconciliado;
- colapsa o registro somente quando o pareamento é único e recíproco dentro de 120 segundos, com mesma chamada/data/banda/modo e frequência compatível;
- preserva registros separados quando houver mais de um candidato de qualquer lado;
- registra cada colapso no ADIF, nas métricas e na auditoria CSV;
- adiciona regressões para DO9SAM/JO61 e para cenários de deduplicação 1:1 e ambígua.

## [1.0.6] - 2026-09-28

### Award Master Safe V5

- impede qualquer fallback de grid8 para grid6/grid4 e de grid6 para grid4 durante normalização geográfica;
- aplica consenso LoTW somente na mesma precisão Maidenhead do QSO;
- reconhece grids Maidenhead válidos de 4, 6 e 8 caracteres;
- reduz grids malformados somente ao maior prefixo válido já presente na fonte, sem inventar caracteres;
- remove grids sem qualquer prefixo Maidenhead válido;
- registra toda sanitização de grid na auditoria CSV e nas métricas de qualidade;
- adiciona regressões para o caso real EA4HPY/IN70X e para preservação de grids8 válidos.

## [1.0.5] - 2026-09-27

### Award Master Safe V4

- preserva integralmente CQZ/ITUZ quando QRZ e LoTW concordam;
- mantém as correções nativas do LoTW e o histórico do mesmo indicativo;
- reintroduz consenso geográfico entre indicativos somente para zonas cuja origem ainda é exclusivamente QRZ;
- exige mesmo DXCC e mesmo grid;
- grid6 exige pelo menos 2 confirmações LoTW unânimes;
- grid4 exige pelo menos 5 confirmações LoTW unânimes;
- o consenso geográfico nunca pode alterar valores marcados como CONSENSUS, LOTW, QRZ_REVIEW, LOTW_INFERRED ou LOTW_CORRECTED;
- registra a correção como LOTW_GEO_CONSENSUS na auditoria e no ADIF;
- adiciona regressões para os casos reais detectados na validação da v1.0.4.

## [1.0.4] - 2026-09-27

### Award Master Safe V3

- impede que histórico LoTW sobrescreva um valor em que QRZ e LoTW já concordam;
- remove completamente a normalização cruzada por DXCC + grid entre indicativos diferentes;
- restringe correções históricas a mesmo indicativo + mesmo DXCC + mesmo grid, com pelo menos duas confirmações LoTW unânimes;
- usa grid de 6 caracteres quando disponível; registros com grid de 6 caracteres não fazem fallback para consenso de 4 caracteres;
- trata zonas numericamente equivalentes como iguais (ex.: 5 = 05, 7 = 07);
- registra explicitamente a origem de CQZ/ITUZ no Master para bloquear reprocessamentos indevidos;
- preserva correções por sinalizadores nativos do LoTW e a limpeza de IOTA da v1.0.3;
- adiciona regressões baseadas nos casos W3GLH, K8FER e KF5SFJ observados na auditoria real.

## [1.0.3] - 2026-09-27

### Award Master Safe V2

- elimina placeholders inválidos de IOTA sem alterar os logs de origem;
- usa os sinalizadores nativos `APP_LOTW_*_INVALID` e `APP_LOTW_*_INFERRED` para corrigir ou retirar somente metadados explicitamente invalidados pelo LoTW;
- mantém o UltimateAAC exclusivamente como validador externo, nunca como fonte de correção;
- preserva o QRZ em conflitos CQ/ITU não explicados quando QRZ e LoTW descrevem a mesma localização, registrando o caso na auditoria;
- usa consenso de histórico LoTW confirmado, com pelo menos duas observações coerentes, para normalizar CQZ/ITUZ;
- dá preferência ao IOTA confirmado pelo LoTW quando houver conflito;
- não remove grids plausíveis sem evidência nativa; grids explicitamente marcados como inválidos pelo LoTW são descartados ou substituídos;
- adiciona métricas de qualidade e testes de regressão para os casos identificados na validação do UltimateAAC.

## [1.0.2] - 2026-09-24

### LoTW incremental hotfix — 2026-09-26

- serializa as consultas incrementais de QSOs e QSLs do LoTW para evitar duas requisições simultâneas à mesma conta;
- adiciona retentativa limitada para HTTP 429/500/502/503/504, com backoff e suporte a `Retry-After`;
- preserva o snapshot local quando o LoTW permanece indisponível após as tentativas;
- adiciona testes de regressão para HTTP 503 e para a ordem sequencial das consultas incrementais.

### Android hotfix — 2026-09-25

- corrige a leitura do QRZ Logbook no Android quando o campo ADIF chega codificado ou duplamente codificado;
- preserva caracteres literais do ADIF, incluindo valores com `+`, sem corromper o conteúdo ao interpretar a resposta;
- adiciona timeout ampliado e retentativas limitadas para leituras QRZ em falhas transitórias;
- mantém o fallback oficial de `FETCH ALL` para paginação por `MAX:250,AFTERLOGID` e preserva o snapshot anterior em download incompleto;
- alinha automaticamente a versão do APK Android à versão do pacote mobile.

- muda o LoTW de feed de confirmações para **log completo**: QSOs aceitos + QSLs/confirmações;
- adiciona sincronização incremental LoTW usando `APP_LoTW_LASTQSORX` e `APP_LoTW_LASTQSL`;
- migra automaticamente snapshots antigos do LoTW que continham somente QSLs;
- gera o **Master para awards diretamente das fontes já carregadas**, sem reenviar QRZ/LoTW;
- mantém upload manual de ADIF apenas como modo avançado;
- preserva os guardrails, auditoria e bloqueios de segurança do Master;
- mantém downloads paralelos e progresso por fonte da v1.0.1.


## [1.0.1] - 2026-09-24

- corrige a validação LoTW para usar uma consulta pequena, com timeout e mensagens de erro acionáveis;

- executa downloads paralelos das fontes remotas, com até seis integrações simultâneas;
- adiciona barra de progresso geral e estado individual por fonte;
- mantém falhas isoladas por provedor sem interromper os demais downloads nem apagar snapshots anteriores;
- preserva compatibilidade do endpoint de sincronização existente, agora também executado em paralelo;

- adiciona **Award Master** QRZ + LoTW com preview read-only, auditoria, guardrails de cobertura e bloqueio de exportação quando houver pareamento ambíguo ou regressão;
- preserva metadados úteis para awards sem sobrescrever silenciosamente identidade de QSO;
- corrige a marca lateral para exibir o indicativo completo **PU2BRU** sem corte;
- inclui testes de regressão e gates de produção específicos para a nova rotina.


All notable changes to PU2BRU QSO Manager are documented here.

The project follows semantic versioning for production releases.

## [1.0.0] - 2026-09-14

### Added
- Production Windows desktop distribution with local-first architecture.
- Unified QSO workspace across QRZ, World Radio League, Club Log, eQSL, LoTW, HRDLog and manual Ham Radio Deluxe ADIF.
- Complete eQSL Inbox download with generated-file validation.
- Audited eQSL → QRZ confirmation synchronization.
- Strict 1:1 matching for automatic QSL updates with a two-minute tolerance.
- Exact QRZ LOGID preflight, live ADIF backup, canary update and post-write verification.
- Protection for `CONTEST_ID`, LoTW confirmation fields and QSO identity during QRZ replacement.
- Local encrypted credential storage.
- Windows installer self-test and installed-copy GUI smoke test.
- Android companion build pipeline (preview).

### Safety
- No automatic remote delete in the eQSL → QRZ workflow.
- QRZ arbitrary replacement remains unavailable outside the audited QSL workflow.
- Ambiguous matches, missing dates and collisions are never auto-written.

## [1.1.2] - 2026-11-10

### Saneamento dos logbooks e segurança operacional

- QRZ exibido como referência, separado da união observada e de registros externos não pareados.
- Uma pendência por QSO, com múltiplos tipos agrupados; QSL e metadados informativos não entram no contador acionável.
- Normalização de acentos, pontuação e espaços em nome, QTH e comentário; severidade alta para RST incompatível em modos digitais.
- Escopo persistente por fonte, com HRD local fora da comparação por padrão sem apagar seu ADIF.
- Plano de conciliação sem pré-seleção e com total de faltantes, elegíveis, bloqueados e motivos.
- Backup fiel do snapshot QRZ como padrão e união bruta claramente separada para auditoria.
- Análise QSL sob demanda para reduzir o custo da inicialização.
- Instalador, pacote portátil e checksums produzidos pela mesma esteira Windows validada.

