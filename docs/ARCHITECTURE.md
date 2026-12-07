# Arquitetura — v0.5.2

## Edições e módulos

Um só código, várias edições. Cada edição é o núcleo comum mais os módulos de que o seu utilizador precisa (`editions.py`):

| Edição | Módulos | Para quem |
| --- | --- | --- |
| PurifyLog Individual | núcleo + ciência | um investigador ou grupo pequeno, no seu computador |
| PurifyLog Lab Manager | núcleo + laboratório + servidor | técnicos e gestores, num computador ou servidor do laboratório |
| PurifyLog Organisation | núcleo + ciência + servidor + grupos (laboratório opcional) | universidades e institutos, num servidor central |

- **Núcleo:** registos (constructos, expressões, purificações, pools, tubos e localizações), pessoas e ORCID, IDs persistentes, histórico, cópias de segurança, Excel/ODS, ajuda.
- **Ciência:** EXPERT (detalhes, reporting, depósito), Data checks, pesquisa por sequência, propriedades calculadas, exportação para ML.
- **Laboratório:** etiquetas QR, pôr tubos em caixas, mapas de caixas, lista de tubos, registo de manutenção do equipamento, verificação de posições ocupadas por dois tubos (`docs/LAB_MANAGEMENT.md`).
- **Servidor:** contas, sessões, papéis, login com ORCID, HTTPS (`docs/SHARED_SERVER.md`).
- **Grupos:** ver a edição Organisation.

**Um só formato de base.** As tabelas são as mesmas em todas as edições (as de um módulo ficam vazias onde ele não existe), por isso uma base passa de uma edição para outra sem conversão.

**Interface por módulo.** `static/ui.js` é a interface comum. Um módulo com interface própria tem o seu ficheiro (`static/reporting.js` na ciência, `static/lab.js` no laboratório), marcado em `index.html` com `data-module` e retirado da página nas edições sem esse módulo. `lab.js` carrega antes de `ui.js` e regista em `window.PL_EXT` páginas (Maintenance), formulários (etiquetas, Scan into box, manutenção), ações e *hooks* (vista Boxes do inventário, botões Labels, indicadores do Dashboard), que `ui.js` chama.

`build_edition.py <edição>` (ferramenta de desenvolvimento, não vai nos pacotes) copia só os ficheiros dos módulos da edição, põe por cima o README e o START_HERE da edição (`editions/<edição>/`), escreve `edition.json`, corre dentro do pacote os testes cujos módulos estão presentes e cria o ZIP. As rotas e os ecrãs de um módulo ausente não existem nessa edição (o servidor responde 404 e o menu não os mostra). Na pasta de desenvolvimento não há `edition.json`: todos os módulos estão ativos e todos os testes correm.

## Componentes

O PurifyLog tem duas camadas: a **base de dados** (`data/purifylog.sqlite` e `data/imports/`), onde os dados vivem, e a **interface** (páginas, formulários e exportações), que os mostra e transforma. Não é um caderno eletrónico (ELN) com valor legal; ver `DATABASE_VS_ELN.md`.

Aplicação HTTP com SQLite e biblioteca padrão Python. Na edição Individual escuta só em `127.0.0.1`; nas edições com o módulo servidor pode ser partilhada pela rede, com contas (ver `SHARED_SERVER.md`, nessas edições). A interface é servida pelo próprio programa; não há CDN, dependências JavaScript remotas ou serviço de sincronização.

Todos os pedidos (GET, POST, PUT, DELETE) passam por `_dispatch` em `app.py`, que verifica por esta ordem: o nome no cabeçalho `Host` (recusa nomes desconhecidos, contra *DNS rebinding*); se a rota pertence a um módulo da edição; e, em modo servidor, a sessão e a permissão do papel. Os pedidos de escrita verificam também que o `Origin`, quando existe, é o próprio servidor.

| Componente | Função |
| --- | --- |
| launch.py e lançadores | Seleção de Python existente, diagnóstico e início. |
| app.py | Servidor, API, ficheiros estáticos, importação e backups. |
| db.py | Modelo relacional, linhagem, equipamentos, amostras e transações. |
| reporting.py | Metadados, revisões, histórico, rendimento, definições de resultado e exportações. |
| expert.py | Registos EXPERT (expressão × purificação), completude por modelo S2, verificação C1↔C2, anonimização e livro de depósito. |
| expert_s2.json | Definição dos quatro modelos da Supplementary Sheet S2 e do formato de buffers (gerada a partir do ficheiro publicado). |
| lab_inventory.py | Livro Excel do inventário do laboratório: exportação, pré-visualização e importação transacional. |
| identifiers.py | Validação, normalização e ligações de identificadores externos (ORCID, Google Scholar, ROR, UniProt, PDB, NCBI Taxonomy, Addgene, GenBank/ENA/RefSeq, Cellosaurus, DOI). Verificação local, sem rede. |
| orcid.py | Leitura do registo público ORCID (nome, afiliação, ROR, Google Scholar), só a pedido; `PURIFYLOG_ORCID_API` aponta para outro servidor nos testes. |
| sequtils.py | Propriedades calculadas (convenções ProtParam) e pesquisa Smith–Waterman/BLOSUM62 com E-values. |
| ml_export.py | Exportação para ML: tabelas, FASTA, dicionário de dados, manifesto SHA-256 e RO-Crate. |
| quality.py | Verificação dos dados (página Data checks): contradições e valores implausíveis. |
| auth.py | Módulo servidor: contas (palavras-passe scrypt), sessões (cookie HttpOnly, só o hash do token é guardado), papéis admin/member/readonly, bloqueio após tentativas erradas, registo `auth_events`, login com ORCID (OAuth `/authenticate`). |
| server_config.py | Módulo servidor: leitura de `purifylog.conf` (endereço, HTTPS, nomes aceites, regras de palavras-passe, ORCID, login institucional). |
| lab_ops.py | Módulo laboratório: mover vários tubos numa só transação, posições ocupadas por dois tubos (Data checks), registo de manutenção e prazos. |
| labels.py, qr.py | Módulo laboratório: páginas de etiquetas em milímetros (folha A4 ou impressora de etiquetas) e codificador QR próprio (modo byte, nível M, versões 1–10, Reed–Solomon). |
| inventory_export.py | Módulo laboratório: lista de tubos em Excel, ordenada por lugar, com resumo das caixas. |
| help_texts.py | Textos de ajuda da interface (cada campo, cada opção, glossário, primeiros passos), servidos em `GET /api/help`; fonte única, verificada por `tests/test_help.py`. |
| demo.py | Dados de demonstração sintéticos. |
| buffers.py | Parser da notação de buffers descrita no artigo. |
| xlsx_io.py | Codec XLSX do runtime, sem bibliotecas adicionais: várias linhas de cabeçalho, larguras, listas de validação; leitura de qualquer folha (fórmulas rejeitadas ou, no inventário, valor em cache). |
| unicorn_parser.py | Interpretação opcional de ficheiros UNICORN e preservação de origem. |
| chromatogram.py | Leitura das curvas exportadas por qualquer FPLC (CSV/TXT/ASC, AIA `.cdf`, `.xlsx`/`.ods`): traçado reduzido, picos, %B, frações. Só biblioteca padrão. |
| restore_backup.py | Restauro validado numa nova pasta e adaptação de caminhos. |
| static/index.html | Formulários originais (constructos, expressões, FPLC, pools…). |
| static/ui.js, ui.css | Camada de interface v0.3/v0.4: páginas, navegação, formulários EXPERT, inventário Excel, pessoas, IDs persistentes, pesquisa por sequência. Substitui funções do script original com o mesmo nome. |
| static/reporting.js | Página EXPERT reporting (módulo ciência). |
| static/lab.js, lab.css | Interface do módulo laboratório (ver acima). |

A linhagem separa constructos, culturas/expressões, purificações, operações e pools ramificados. Amostras físicas e localizações são entidades distintas; equipamentos, rotores e colunas mantêm referências relacionais e snapshots de execução.

**Pessoas e atribuição.** Na edição Individual a interface envia, com cada pedido, o ID persistente da pessoa escolhida (`X-PurifyLog-User`); em modo servidor a pessoa vem da sessão iniciada e esse cabeçalho é ignorado. Cada transação de escrita grava essa pessoa na tabela de uma linha `session_actor` logo após `BEGIN` e limpa-a antes de `COMMIT`; os gatilhos do histórico copiam-na para `audit_events.actor_person_id`. Como o SQLite só tem um escritor de cada vez, a linha corresponde sempre à transação em curso. Um ID de pessoa desconhecido ou inativo faz a escrita falhar. “Criado por” e “última alteração por” são lidos do histórico.

**IDs persistentes.** A coluna `uid` (UUID v4) é atribuída em Python em cada inserção; um gatilho atribui um UUID a linhas inseridas por outras ferramentas, outro recusa alterações do `uid`, e um terceiro guarda o ID de linhas apagadas em `retired_ids`. Ao abrir uma base antiga, os IDs são atribuídos com os gatilhos de alteração do histórico desligados, que são reconstruídos logo a seguir; os gatilhos de atualização ignoram a passagem de `uid` NULL → valor.

A página e o formulário aberto são desenhados separadamente: redesenhar a página (notificações, atualizações) não toca no formulário.

Os metadados ficam em `reporting_metadata`, associados a tipo de entidade e ID. A revisão aumenta em cada atualização; o cliente apresenta a revisão que leu. A atualização não reescreve registos históricos nem infere medições.

Importações Excel são validadas integralmente e gravadas numa transação com revalidação de revisões. Importações JSON compõem as operações existentes numa transação única. Gatilhos SQLite registam alterações nos principais registos e metadados; o escopo está em `DATA_AND_BACKUPS.md`.

Os modelos em `templates/` são gerados pelo próprio codec a partir de uma base nova. O PurifyLog não precisa de pacotes externos (a consulta ao ORCID usa `urllib`); os testes usam openpyxl, quando disponível, para simular ficheiros gravados pelo Excel.
