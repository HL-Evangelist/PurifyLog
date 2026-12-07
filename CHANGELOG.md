# Alterações

## v0.6.1 — 18 de outubro de 2026

### Versões fixas dos protocolos (todas as edições)
- Um protocolo fica com uma **versão fixa** quando passa a **Established** ou quando um plano o usa pela primeira vez. A versão fixa não muda mais: a base de dados recusa alterá-la, e uma versão usada por um plano não pode ser apagada. Cada versão tem uma impressão digital SHA-256 dos passos, valores, resultados a registar e produto final.
- Mudar um protocolo com a versão fixa escreve a **versão seguinte**, com uma nota obrigatória sobre o que mudou e porquê. O nome e o estado mudam sem criar versão. Um rascunho que ninguém usou continua a editar-se livremente.
- Cada plano guarda a versão que seguiu e a sua impressão digital. O painel **Plan** diz quando o protocolo já vai numa versão mais recente.
- **Versions**, em cada protocolo: as versões com data, autor, nota, quantos planos as usaram, e o que mudou em relação à anterior, em frases (por exemplo “Step 2 · Centrifugation: RCF (× g) 40000 → 30000”). **Open** abre cada versão para imprimir.
- **Print**: o protocolo numa página para imprimir ou guardar como PDF.
- Um protocolo usado por um plano já não se pode apagar; passa-se a **Retired**.

### De uma purificação a um protocolo
- **Save as protocol**, na página da purificação, mostra primeiro o que vai fazer e não grava nada até se gravar no editor:
  - purificação exploratória: um protocolo novo com os passos como foram feitos e os resultados que o plano pedia;
  - purificação que seguiu um protocolo: escolher entre a **versão seguinte desse protocolo** e um protocolo novo. Antes de abrir o editor mostra o que mudaria; a nota da nova versão vem preenchida com essas mudanças;
  - os passos do protocolo que a purificação não fez ficam no lugar (pode desligar-se), e os passos feitos fora do plano entram a seguir ao passo anterior.

### O relatório da experiência fala do plano
- O relatório passa a dizer que protocolo, versão e impressão digital a purificação seguiu (ou que foi exploratória), as alterações ao plano com o motivo, os resultados próprios (por exemplo a referência do gel), os passos planeados que não foram registados e quantos dos resultados pedidos estão registados.
- Na secção 4, uma tabela **Plan**, passo a passo.
- Os relatórios congelados antes desta versão não descreviam o plano: não aparecem como desatualizados só por isso.

### Atualização
- Uma base da v0.6.0 é atualizada ao abrir: os protocolos estabelecidos ou já usados ficam com a versão atual fixa, com uma nota a dizer que as alterações anteriores foram feitas no lugar. Testado com uma base escrita pela v0.6.0 entregue.
## v0.6.0 — 18 de outubro de 2026

### Planear a purificação: protocolos e planos (todas as edições)
- Página nova **Protocols** (no menu, a seguir a Sample inventory): a biblioteca de protocolos do laboratório. Um protocolo tem os passos pela ordem, os valores de que cada passo parte (o mesmo formulário das operações), os **resultados a registar** em cada passo (sugeridos pelo tipo de passo, mais resultados próprios como “SDS-PAGE das frações”), o que preparar e o que o produto final tem de ter.
- Cada protocolo tem um estado: **Draft**, **Established** (o laboratório confia nele) ou **Retired** (não se planeia mais com ele; os planos antigos ficam).
- **Save as protocol** na página de uma purificação já feita escreve o protocolo a partir dela, para rever e gravar.
- **Plan a purification** (na página Protocols ou na lista de purificações): escolhe-se a expressão e um protocolo, ou **Exploratory** (sem protocolo, os passos acrescentam-se à medida). Antes de gravar aparece a **visão geral**: os passos, os tampões e materiais a preparar, o equipamento com avisos (avariado, manutenção em atraso ou nos próximos 14 dias) e os resultados a registar. Nada é criado até **Commit plan**.
- O commit cria a purificação com o plano. No painel **Plan** da purificação:
  - **Record this step** abre o formulário do passo já preenchido com os valores do plano;
  - cada resultado aparece com ✓ quando está registado e ○ quando falta, e o contador mostra quantos faltam;
  - o que mudou em relação ao plano aparece em **Changes from the plan** (por exemplo RCF 40000 → 30000), com um campo para o motivo;
  - **Add step** acrescenta um passo que não estava no plano (fica marcado como acrescentado depois);
  - passos registados fora do plano aparecem em “Not in the plan”.
- **Bench sheet**: a folha para levar para a bancada, com o que preparar, o equipamento, os valores planeados e espaços para os resultados, as alterações e quem fez. Imprime-se ou guarda-se como PDF.
- Os protocolos e os planos vão no backup JSON e voltam com a importação. Apagar uma purificação apaga o seu plano; apagar um protocolo não muda os planos já feitos, que têm a sua cópia dos passos.
- Servidor partilhado: o protocolo e o plano ficam com o nome da conta; contas read-only veem e pré-visualizam, mas não gravam.
- Demo: um protocolo estabelecido (“Demo: His6-TEV kinase domain”) escrito a partir da purificação da demo.

### Correções
- Uma página que acabava de carregar dados enquanto um formulário estava aberto ficava em “Loading…” até se mudar de página; agora redesenha-se quando o formulário fecha.
## v0.5.6 — 18 de outubro de 2026

### Sem instalar Python (todas as edições)
- Três downloads de cada edição:
  - **`_Windows.zip`**, com o Python dentro (pasta `python`);
  - **`_macOS.zip`**, com um Python para Macs com chip Apple (`python-arm64`) e outro para Macs Intel (`python-x86_64`); o lançador escolhe pelo Mac em que corre;
  - o download sem sufixo, como antes, para quem já tem Python 3.8+ (Linux, Windows 7, etc.).
- O Python incluído é o CPython 3.12.13 do projeto python-build-standalone (o mesmo que o `uv` usa), verificado contra as somas SHA-256 publicadas. Ficam de fora as partes que o PurifyLog não usa (Tk, IDLE, pip, cabeçalhos); os ficheiros incluídos não são alterados, por isso os do Mac mantêm a assinatura.
- Os lançadores procuram primeiro o Python incluído e, se não existir ou não arrancar, um Python instalado. No Mac, o `START_PURIFYLOG_MAC.command`, depois de aberto, retira a marca de “descarregado da internet” ao resto da pasta, para o macOS não perguntar por cada ficheiro.
- `bundle_runtime.py` (ferramenta de desenvolvimento, não vai nos pacotes) monta estes downloads a partir de cada edição.

## v0.5.5 — 17 de outubro de 2026

### Mais computadores (todas as edições)
- **Python 3.8 ou mais recente** (antes: 3.10). A 3.8 é a última para Windows 7, e o `python3` que o macOS instala com as Command Line Tools é a 3.9. Os testes passam de 3.8 a 3.13; duas funções novas do Python foram trocadas por equivalentes antigas, e um teste novo impede que voltem.
- **Mac:** lançador de duplo clique, `START_PURIFYLOG_MAC.command`. Sem Python, o lançador explica como o obter pelo próprio macOS.
- **Windows:** o lançador passa as opções ao programa (por exemplo `--browser firefox`), tem fins de linha do Windows, e o título já não diz “PurifyLog Professional 0.3.0”.
- **Browser:**
  - opção `--browser` (`chrome`, `edge`, `firefox`, `safari`, `default` ou o caminho do programa) e variável `PURIFYLOG_BROWSER`. Num Mac anterior ao macOS 11 prefere Chrome, Firefox ou Edge se estiverem instalados;
  - a página verifica o browser ao abrir. Num browser anterior a 2020 mostra uma mensagem com o endereço e o que fazer, em vez de ficar em branco; sem JavaScript também avisa;
  - funções novas acrescentadas quando faltam (`structuredClone`, `replaceAll`, `Object.fromEntries`, `flat`), e o construtor de tampões funciona sem `<dialog>` (Safari anterior a 15.4). Antes, a interface precisava de um browser de 2022 (Safari 15.4); agora basta um de 2020 (Chrome/Edge 80, Firefox 74, Safari 13.1).
- O terminal mostra o endereço e diz para o copiar para outro browser se a página não abrir.

## v0.5.4 — 17 de outubro de 2026

### Relatório da experiência (todas as edições)
- Na página de cada purificação, painel **Experiment report** com **Conclude & write report**: o PurifyLog escreve o relatório a partir dos registos, sem escrever nada outra vez.
  - Conteúdo: constructo (com a sequência expressa), expressão (culturas iniciais, pellets), cada passo pela ordem com os seus valores, as fases do método, os runs do FPLC com o cromatograma, os picos e os ficheiros dos aparelhos; pools e tubos com a localização; rendimento, qualidade e campos EXPERT; ficheiros com SHA-256.
  - Começa por um resumo em texto corrido, no estilo de uma secção de métodos (“Clarification by centrifugation at 40000 × g for 45 min at 4 °C…”).
- **Pré-visualização** antes de congelar; nada fica gravado sem a confirmação e sem saber quem é o autor.
- **Congelado e com versões:** a base de dados recusa alterar ou apagar uma versão. Se os registos mudarem, o painel avisa e **Write version N** escreve a seguinte, com o motivo obrigatório; cada versão aponta para a impressão digital da anterior. Mudar tubos de sítio ou o estado de um pool não conta como alteração da experiência.
- **Impressão digital SHA-256** do texto, dos dados, do autor, da data e do motivo, verificada sempre que o relatório é aberto; uma alteração feita fora do PurifyLog aparece como **Altered**.
- **Print / Save as PDF** (formato A4) e **Download HTML** na página do relatório; a assinatura e a impressão digital ficam no fim.
- **Servidor partilhado (Lab Manager, Organisation):** o autor é a conta com sessão iniciada, e uma segunda pessoa pode **rever** o relatório (contra-assinatura). O autor não pode rever o próprio relatório; contas read-only veem, mas não congelam nem reveem. Num só computador, o autor é a pessoa escolhida no canto superior direito (atribuição) e não há revisões.
- Apagar uma purificação não apaga os seus relatórios; a confirmação diz quantos ficam. Os relatórios vão nos backups completos e na exportação/importação JSON, e continuam válidos noutra base.
- Textos revistos: o PurifyLog é uma base de dados com relatórios congelados, não um ELN validado; se um relatório conta como registo oficial é decisão da instituição. `docs/DATABASE_VS_ELN.md` explica o que os relatórios garantem e o que não garantem; o manual do investigador e `docs/LAB_MANAGEMENT.md` explicam como usar.

## v0.5.3 — 17 de outubro de 2026

Junta as duas linhas de trabalho de 12–13 de outubro: esta versão continua a v0.5.2 (edições, servidor partilhado, Lab Manager) e traz o que tinha sido feito em paralelo.

### FPLC de qualquer marca (todas as edições)
- **Upload result file(s)** no passo FPLC aceita, além do ZIP de resultado do ÄKTA (UNICORN), as exportações de curvas de qualquer aparelho: CSV do Bio-Rad ChromLab (NGC), texto do Bio-Rad BioLogic/QuadTec, ASCII (.asc) do UNICORN, AIA/ANDI (.cdf, netCDF clássico, incluindo o formato de 64 bits) e qualquer CSV/TXT ou folha `.xlsx`/`.ods` com uma coluna de volume ou tempo. Separadores vírgula, ponto e vírgula e tabulação; vírgula decimal; UTF-8, UTF-16 e Windows-1252.
- O ficheiro original fica guardado sem alterações; cada run mostra um traçado pequeno do UV (com %B ou condutividade e as marcas de frações), os picos encontrados, o pico de eluição com a %B, o máximo de UV e o intervalo do run. O resumo do passo FPLC mostra o pico principal.
- Uma curva exportada à parte (por exemplo, o `.asc` do UNICORN) junta-se ao run do ZIP com o mesmo nome de resultado, em vez de criar outro run.
- Ajuda **Which file should I export?** no próprio formulário, por aparelho.
- A lista de sistemas FPLC deixou de ser só ÄKTA: Bio-Rad NGC (Quest, Scout, Discover, Discover Pro), BioLogic DuoFlow, Knauer AZURA (Bio lab, Bio purification), ÄKTA go, ÄKTAprime plus e ÄKTA purifier. O livro de inventário inclui-os (`templates/PurifyLog_Lab_Inventory_Template_v0.5.3.xlsx`).

### Correções
- Importar o ZIP de um ÄKTA avant (ou start, go…) marcava o sistema como **ÄKTA Pure**. Agora o nome que o aparelho escreveu é comparado com a lista; sem correspondência exata, fica esse nome, sem adivinhar outro modelo.
- O resumo das operações (lise, centrifugação…) mostrava campos internos (Uid, Created By, Created Logged At, Purification Code). Já não mostra; continuam no histórico.
- Um teste das folhas editadas no LibreOffice falhava a partir do dia seguinte ao da gravação dos ficheiros, porque as datas da demo contam a partir de hoje. A demo aceita agora uma data de referência.
- O teste da base de dados podia usar a pasta de dados da aplicação quando corria depois de outros testes; usa sempre uma pasta temporária.

### Ajuda
- O livro Excel do inventário explica todas as colunas no separador **How to use** (antes, 67 das 90 não tinham explicação).
- Glossário com mais 33 termos (cromatografia, identificadores, exportações), 63 no total.
- **Manual do investigador** em português para a edição Individual: `docs/MANUAL_INVESTIGADOR.md`.
- Testes novos: todas as colunas do livro de inventário têm explicação; o manual fala de todas as páginas do menu e só aponta para ficheiros que existem.

## v0.5.2 — 12 de outubro de 2026

### Edição Lab Manager (primeira versão)
Para técnicos e gestores de laboratório: núcleo + gestão do laboratório + servidor partilhado com contas, sem a parte científica (EXPERT, pesquisa por sequência, exportação para ML). Guia: `docs/LAB_MANAGEMENT.md`.
- **Etiquetas com código QR** (ID persistente do tubo) para folhas A4 de 65 etiquetas ou impressoras de etiquetas de 38 × 13 e 50 × 25 mm, a partir do inventário, de cada caixa e de cada constructo, expressão e purificação. Codificador QR próprio, sem bibliotecas.
- **Scan into box:** ler as etiquetas com um leitor de códigos, ou escrever os códigos, põe os tubos numa caixa, posição a posição. Tudo é gravado de uma vez, ou nada; avisa de lugares ocupados e de caixas cheias.
- **Caixas:** vista **Boxes** no inventário, com o mapa de cada caixa e a folha A4 para a porta do congelador.
- **Lista de tubos** em Excel: um tubo por linha, ordenado por caixa e posição (B2 antes de B10), e um resumo das caixas.
- **Manutenção do equipamento** (página nova): serviços, calibrações, verificações, reparações, limpezas e inspeções de instrumentos e colunas, com resultado, estado depois da intervenção, próxima data e quem registou.
  - As datas do instrumento (último serviço, próximo serviço, última limpeza da coluna) e o estado são atualizados.
  - O equipamento em atraso, a vencer nos próximos 30 dias ou fora de serviço aparece no Dashboard.
- **Data checks** assinala dois tubos registados na mesma posição; **Open** mostra-os no inventário.
- Ajuda em todos os campos novos (o que é, como escolher), primeiros passos próprios da edição e entradas no glossário.

### Todas as edições
- O formato da base é o mesmo em todas as edições: o registo de manutenção é uma tabela nova, vazia onde não é usada. As exportações JSON levam-no, e qualquer edição o importa.
- A cópia de segurança diária também vai para `backup_copy_dir` quando é feita no arranque, e não só enquanto o servidor corre.
- O Dashboard mostra até cinco indicadores numa linha e dois por linha num telemóvel. As caixas de pesquisa e filtro ficam na mesma linha.
- Os testes de cada edição correm dentro do seu pacote; os que precisam de um módulo ausente verificam que as suas rotas não existem.

## v0.5.1 — 12 de outubro de 2026

### Segurança (todas as edições)
- Corrigido: os pedidos de escrita (POST, PUT, DELETE) não verificavam o nome no cabeçalho `Host`, só os de leitura. Uma página maliciosa aberta no mesmo computador podia, com *DNS rebinding*, fazer o browser escrever na base local. Todos os pedidos passam agora pela mesma verificação, antes de qualquer outra coisa. Não há sinais de que tenha sido explorado; é uma correção preventiva.

### Servidor partilhado (edições Lab Manager e Organisation)
- Várias pessoas usam a mesma base ao mesmo tempo, cada uma com a sua conta. Cada alteração fica com quem tinha a sessão iniciada; deixa de ser possível escrever em nome de outra pessoa.
- Primeiro administrador criado no próprio servidor (no browser ou com `python app.py --create-admin`). O administrador cria contas ligadas às pessoas da página People, com uma palavra-passe temporária que cada pessoa troca no primeiro acesso.
- Papéis: **admin** (contas, perfil do laboratório, importações JSON, backups completos), **member** (criar e alterar registos) e **readonly** (ver e exportar).
- Palavras-passe guardadas como *hash* scrypt; sessões com cookie HttpOnly, só o *hash* do token na base; bloqueio temporário após tentativas erradas; entradas, falhas e saídas registadas.
- **Sign in with ORCID** (OAuth), quando configurado com um cliente da API pública do ORCID e um endereço HTTPS.
- Configuração em `purifylog.conf` (exemplo comentado em `purifylog.conf.example`): endereço, HTTPS com certificado próprio ou atrás de um proxy, nomes aceites, regras das palavras-passe, segunda pasta para a cópia diária.
- A cópia de segurança diária também é feita enquanto o servidor corre semanas seguidas.
- Guia de instalação: `docs/SHARED_SERVER.md`.

## v0.5.0 — 12 de outubro de 2026

### Edições separadas
- O código passa a ser um núcleo comum mais módulos, e cada edição é montada só com os seus (`editions.py`). Esta é a **PurifyLog Individual** (núcleo + ciência), com o mesmo comportamento da v0.4.2.
- `build_edition.py` cria o pacote de cada edição e corre os seus testes dentro do pacote antes de o fechar.
- O nome da edição aparece no menu lateral. Rotas e ecrãs de módulos que a edição não tem não existem nela.
- O script de compilação para Windows funciona com qualquer edição.


## v0.4.2 — 12 de outubro de 2026

### Ajuda dentro do software
- Todos os campos dos formulários (cerca de 300) mostram por baixo uma linha a dizer o que são, em que unidade e um exemplo. Os campos EXPERT continuam a mostrar a definição da Supplementary Sheet S2.
- Todas as listas de opções com valores fixos (mais de 50) têm **How to choose**, com o significado de cada opção, e uma nota com o significado da opção escolhida.
- Página **Help** (no menu): primeiros passos com botões, “How to choose” para as decisões principais (sistema de expressão e escala, resultado, papel do pool, âmbito da sequência, técnica de cromatografia, alvos confidenciais), referência de todos os campos por formulário, glossário, atalhos de teclado e onde ficam os dados. Tudo pesquisável.
- O Dashboard de uma base vazia mostra os primeiros passos.
- Uma só fonte para todos os textos (`help_texts.py`, servido em `GET /api/help`). O teste `tests/test_help.py` lê o código da interface e falha se um campo ou uma opção nova não tiver explicação.
- Os textos de ajuda são anunciados pelos leitores de ecrã (`aria-describedby`).

## v0.4.1 — 12 de outubro de 2026

### Velocidade com bases grandes
- Numa base de teste com 400 constructos, 1600 expressões e 5200 tubos, atualizar o ecrã depois de gravar passou de cerca de 5,6 s para 0,4 s: tubos, localizações, pellets e alíquotas são lidos em poucas consultas (antes, ~72 000 consultas), os registos EXPERT agrupam operações e pools uma vez, e o estado e o reporting vêm num só pedido (`GET /api/bootstrap`). Resultados verificados como idênticos aos da versão anterior.
- Pesquisa por sequência de 4,7 s para menos de 1 s, com pré-seleção pela diagonal (FASTA); encontra agora variantes com ~35% de identidade que antes escapavam.
- Listas longas (inventário, constructos, expressões, purificações, placas) mostram 200 linhas de cada vez, com **Show 200 more** e **Show all**; filtrar volta às primeiras 200. Antes, o inventário com 5200 tubos desenhava uma página com ~300 000 px de altura. A lista de purificações ganhou filtro (ID, proteína, expressão, workflow) e mostra o resultado de cada corrida.

### Atualização da v0.4.0 verificada
- Uma base criada pela v0.4.0 abre sem perder nem mudar nada (IDs, histórico, pessoas, sal de anonimização, localizações); teste permanente com uma base gravada pela própria v0.4.0.

### LibreOffice, OpenOffice e Google Sheets
- A importação aceita `.ods` (OpenDocument) além de `.xlsx`, para quem usa Apache OpenOffice (que não grava `.xlsx`) ou prefere o formato aberto do LibreOffice; o Google Sheets transfere nos dois formatos.
- Verificado com o LibreOffice 24.2: todos os livros do PurifyLog abrem sem diferenças em nenhuma célula e mantêm as listas pendentes; livros editados no LibreOffice e gravados como `.xlsx` ou `.ods` importam igual, incluindo datas, e texto começado por `=` continua texto. Ficheiros gravados pelo LibreOffice ficam nos testes.

### Respostas da API
- Cálculos e pré-visualizações por POST (pesquisa e propriedades de sequência, buffers, consulta ORCID) respondem 200 em vez de 201, porque não criam nada.

### Teclado, leitores de ecrã e ecrãs pequenos
- Linhas e cartões clicáveis (constructos, expressões, trabalho recente, registos EXPERT) recebem foco com Tab e abrem com Enter ou Espaço.
- Cada rótulo de formulário fica ligado ao seu campo (os leitores de ecrã anunciam “Target name”, “Unit”…); antes, 32 campos do formulário de constructo não tinham nome acessível.
- Nos formulários, Tab fica dentro do formulário aberto; Esc fecha (pedindo confirmação se houver alterações) e o foco volta ao botão que o abriu. Contorno de foco mais visível.
- Ecrãs baixos (portáteis de 700–768 px): o rodapé do menu lateral deixou de tapar “Lab setup” e “Backup & data”; o menu passa a deslizar.
- Telemóvel: os formulários já não saem pela direita do ecrã; o menu mostra os títulos de grupo numa linha própria.
- Texto: “1 plate”, “1 pool”, “1 operation” no singular.

### Verificação dos dados
- Página **Data checks** (com contagem no menu e aviso no Dashboard quando há problemas): valores que se contradizem (resultado “no expression” mas purificado; purificação antes da colheita; não purificado mas com pool final; tradução de C1 diferente de C2) e valores quase de certeza errados ou de unidades trocadas (temperatura fora de 4–42 °C, volume de cultura ≥ 50 L, concentração > 200 mg/mL, mais proteína do que 20% da massa do pellet, rendimento > 1000 mg/L, MW gravado a mais de 5% da sequência, constructos com a mesma sequência). Cada linha abre o registo. Limiares largos para não assinalar dados normais: a demo não tem nenhum aviso.

### Químicos com ChEBI / PubChem
- Separador **Chemicals** no livro Excel do inventário e em Lab setup: nome, outros nomes, ChEBI ID e PubChem CID (formato verificado, mostrados como ligações). Começa com 24 componentes de buffer comuns sem IDs, para o laboratório preencher.
- A exportação para ML acrescenta `chebi_id` e `pubchem_cid` a cada componente de buffer, encontrados pelo nome ou outro nome.

### Pesquisa por sequência
- Para cada constructo semelhante, a **melhor tentativa** (purificada com maior rendimento, depois sucesso, parcial, expressão solúvel) com as condições: sistema, hospedeiro, temperatura, indução, meio, tempo, escala, passos de purificação e rendimento. **Show all attempts** lista todas, com os resultados negativos no fim.

- **Alignment** em cada resultado: alinhamento em blocos de 60 com posições, | idênticos, + semelhantes (BLOSUM62 > 0), - lacunas.

### Proteção dos dados e rastreabilidade
- Cópia automática da base antes de qualquer atualização (guardada) e uma por dia de uso (últimas 10), em `data/snapshots/`. Se a cópia anterior à atualização falhar, a atualização não é feita.
- Restauro de uma cópia automática com `restore_backup.py` (além dos backups completos).
- O Dashboard lembra quando não há backup completo há mais de 14 dias; Backup & data mostra a data do último e a lista de cópias.
- **Change history** nas páginas de constructo, expressão e purificação: cada alteração do registo e dos detalhes EXPERT, com a pessoa (ORCID iD), a data e os valores antes → depois (`GET /api/history`).
- Antes de apagar, a confirmação diz qual o registo e tudo o que será apagado com ele (expressões, purificações, operações, pools, tubos, detalhes EXPERT), contado pela própria base de dados numa simulação desfeita, e a data da última cópia de segurança.

## v0.4.0 — 12 de outubro de 2026

### Pessoas e ORCID
- Página **People**: membros do laboratório identificados pelo ORCID iD (dígito de controlo verificado) ou, na falta dele, pelo perfil Google Scholar; afiliação com ROR; opção por pessoa para ser nomeada nas exportações.
- **Look up / Check on ORCID**: nome, afiliação atual (com ROR) e perfil Google Scholar lidos do registo público do ORCID, só quando pedido.
- **Quem está a trabalhar** (canto superior direito): cada alteração fica atribuída a essa pessoa no histórico; as páginas mostram quem criou e quem alterou por último. Atribuição, não autenticação (sem palavras-passe).
- Separador **People** no livro Excel do inventário.
- Perfil do laboratório: nome, instituição (ROR), licença das exportações e ID da base de dados.

### IDs persistentes
- UUID em constructos, placas, expressões, purificações, operações, pools, amostras físicas, instrumentos, colunas e pessoas; imutável (a base recusa alterações), único e nunca reutilizado (IDs de registos apagados ficam retirados).
- Pesquisa global e `GET /api/resolve` encontram um registo pelo ID persistente, incluindo registos apagados.
- Mantidos no backup/restauro e na exportação/importação JSON (que passa a levar também pessoas e perfil do laboratório).
- Bases antigas recebem IDs ao abrir, sem criar entradas no histórico.

### Identificadores externos
- Validação e ligações: UniProt, PDB (incluindo o formato longo `pdb_…`), NCBI Taxonomy, Addgene, GenBank/ENA/RefSeq, Cellosaurus, ORCID, Google Scholar, ROR, DOI.
- Campos novos no constructo: Addgene plasmid ID e acessos de sequência. NCBI Taxonomy e Cellosaurus nas estirpes e linhas celulares (Excel).
- Identificadores inválidos gravados antes desta versão são assinalados na página do constructo.

### Sequências
- Propriedades calculadas (massa, pI, ε280, A280 de 1 mg/mL, GRAVY, carga) com convenções ProtParam; aviso quando os valores gravados diferem; **Use these values**.
- **Sequence search** e painel **Similar constructs**: Smith–Waterman com BLOSUM62, E-value ≤ 0,001, e o historial de cada constructo encontrado (tentativas, sistemas, resultados, melhor rendimento).

### Exportações
- **ML dataset** (ZIP): records, constructs, purification_steps, buffer_components, contributors, FASTA, dicionário de dados, manifesto com SHA-256 e RO-Crate 1.1; anonimização com pseudónimos estáveis.
- EXPERT workbook: contribuidores com ORCID iD no README e IDs persistentes no separador Readiness.
- Metadata XLSX: coluna `uid` nas folhas de referência.

### Correções
- Gravações simultâneas (dois separadores, duas pessoas, uma importação Excel durante a edição) podiam falhar com “database is locked” (presente desde versões anteriores: num teste com 180 gravações simultâneas, a v0.3.0 perdeu 54). As transações de escrita reservam agora o acesso de escrita logo no início e esperam pela sua vez; o mesmo teste passa sem falhas e com cada alteração atribuída à pessoa certa.
- Anonimização do EXPERT workbook (presente desde a v0.3.0): as PTMs (T7), o nome do complexo (CX2) e o nome do plasmídeo usado como vetor (C4, quando não há backbone) de alvos confidenciais passavam para a exportação; são agora retirados, e o ID da tentativa de complexo (CX1) é substituído por um pseudónimo que mantém os componentes agrupados. Um teste preenche todos os campos identificativos com marcadores e confirma que nenhuma exportação anonimizada os contém.
- Importação JSON de um pool com um só tubo recriava o tubo como alíquota `-A01`; mantém agora o código original.
- Ligações SQLite fechadas no backup e no restauro (no Windows, um ficheiro aberto podia impedir o restauro ou a limpeza da pasta temporária).
- Os gatilhos do histórico passam a ser reconstruídos quando a tabela ganha colunas (antes, colunas acrescentadas numa versão nova ficavam fora do histórico).
- Formulários: campos sem texto de ajuda já não ficam mais altos do que os vizinhos.

### Outros
- 93 testes automáticos (63 na v0.3.0); executados em Python 3.10, 3.11, 3.12 e 3.13.
- Nova documentação: `docs/IDENTIFIERS_AND_ML.md`.

## v0.3.0 — 11 de outubro de 2026

### EXPERT (Supplementary Sheet S2)
- Os 53–55 campos dos quatro modelos S2 (E. coli, inseto, mamífero, cell-free) com o nível de importância de cada modelo; definição incluída em `expert_s2.json`, gerada a partir do S2 (SHA-256 registado).
- Campos novos: localização, PDB, PTMs, alvo confidencial, sequência do transcrito, sequência completa do vetor, ficheiro anotado; escala (screen/scale-up), aditivos, lise, nível de expressão solúvel; transfeção, geração de vírus, MOI, densidade celular, linha estável; 14 campos cell-free; P3–P6, rendimentos por passo (manuais ou calculados), remoção de tag; estado de agregação, Tm, confirmação por MS; função; pontuação O2.
- Registo EXPERT por expressão × purificação, com completude por nível, campos não aplicáveis (complexos, passos inexistentes, sem purificação) e pontuação sugerida.
- Exportação para depósito com o formato do S2 (um separador por sistema, seis linhas de cabeçalho), Readiness, Outcome definitions e Buffer format; anonimização de alvos confidenciais ou de todos.
- Definições de resultado do laboratório por fase, com exemplos do artigo.
- Verificação C1 ↔ C2 (tradução da sequência codificante).
- Correção: o parser rejeitava 2 dos 3 exemplos oficiais de buffer do S2 (`GLY, 5% (w/v)`); passa a aceitar as duas formas e a escrever a do S2.

### Equipamento em Excel
- Livro de inventário do laboratório (instrumentos, modelos, rotores com compatibilidade, modelos e unidades de colunas, estirpes, meios, antibióticos, fabricantes, listas) com pré-visualização das alterações, erros por linha e gravação numa transação.
- Datas de manutenção de instrumentos, limpeza de colunas e genótipo de estirpes; alertas de manutenção no Dashboard.

### Interface
- Correção: um erro de validação ou o fecho de uma notificação apagava o formulário a ser preenchido.
- Edição de expressões, placas, purificações e pools (antes só era possível apagar e recriar). Pellets, stocks e pools mantêm o histórico de localizações quando editados.
- Página de detalhe da expressão; painel EXPERT readiness com botões **Fill**; formulário EXPERT por sistema de expressão.
- Navegação agrupada, pesquisa global (`/`), Esc/Ctrl+Enter nos formulários, confirmação antes de descartar alterações.
- Dashboard, Constructs, Sample inventory, Lab setup (separadores, filtros) e nova página Backup & data. Libraries foi integrado em Lab setup.
- Dados de demonstração mais completos.

### Outros
- Documentação distingue a base de dados (onde os dados vivem) do caderno eletrónico (ELN, registo com valor legal): `docs/DATABASE_VS_ELN.md`, avisos no README, no arranque e na página Backup & data.
- JSON export/import inclui definições de resultado e datas de manutenção.
- 63 testes automáticos (35 na v0.2.0); executados em Python 3.10, 3.11, 3.12 e 3.13.

## v0.2.0 — 11 de outubro de 2026

- Reporting & Excel para constructos, expressões, purificações, operações e pools; 52 campos de metadados.
- Resultados negativos, critérios locais de sucesso/falha, evidências, protocolos, replicados e tentativas de complexos.
- DNA codificante, escopo da sequência, sistemas de expressão, pureza, identidade e armazenamento.
- Buffers estruturados com categorias e unidades explícitas conforme a notação EXPERT.
- Rendimento de pools finais com tratamento de ausências e proteção contra contagem simultânea de ancestrais/descendentes.
- XLSX/CSV/JSON enriquecidos; adaptador dos 14 campos da Tabela 2; importação Excel com pré-visualização e transação integral.
- Revisões concorrentes, datas Excel 1900/1904, validação de números/sequências e histórico das principais entidades.
- Backups consistentes, hashes no manifesto e restauro com adaptação de caminhos entre sistemas.
- Lançadores que usam Python existente sem instalar pacotes.

Base: PurifyLog Professional v0.1.1.
