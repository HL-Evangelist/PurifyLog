# PurifyLog Individual v0.6.1

Base de dados local para expressão e purificação de proteínas, com linhagem completa (constructo → placa → expressão → purificação → pools → alíquotas), inventário físico de amostras, equipamento de laboratório e registo dos metadados **EXPERT**.

> **Base de dados com relatórios congelados, não um caderno eletrónico (ELN) validado.** Os dados vivem em `data/purifylog.sqlite` (e os ficheiros dos aparelhos em `data/imports/`). Os registos são editáveis e cada alteração fica no histórico com a pessoa que a fez (identificada pelo ORCID iD; nesta edição por atribuição, sem palavra-passe). Quando uma purificação termina, **Conclude & write report** escreve e congela o relatório da experiência, com versões e impressão digital SHA-256; o PDF pode ir para o ELN ou caderno da instituição, ou ficar como o seu registo. Consulte `docs/DATABASE_VS_ELN.md`.

Esta é a edição **Individual**: para um investigador ou grupo pequeno, no seu próprio computador. As edições Lab Manager (técnicos e gestores de laboratório) e Organisation (universidades e institutos) são pacotes separados com o mesmo formato de dados.

**Novo na v0.6.1: versões fixas dos protocolos.** Um protocolo estabelecido ou já usado fica com uma versão fixa (com impressão digital SHA-256); mudá-lo escreve a versão seguinte com uma nota. **Save as protocol** transforma uma purificação na versão seguinte do protocolo que seguiu, ou num protocolo novo. O relatório da experiência diz que protocolo e versão seguiu e o que mudou em relação ao plano.

**Novo na v0.6.0: planear a purificação.** Página **Protocols** com os protocolos do laboratório (estabelecidos ou em rascunho). **Plan a purification** mostra antes a visão geral (passos, o que preparar, equipamento com avisos e os resultados a registar em cada passo); depois do commit, o painel **Plan** da purificação mostra o que já está registado, o que falta e o que mudou em relação ao plano, e há uma folha para a bancada. Também há planos exploratórios, sem protocolo. Ver `docs/MANUAL_INVESTIGADOR.md`, secção 4.

**Novo na v0.5.6:** downloads para Windows e Mac com o Python incluído; não é preciso instalar nada.

**Novo na v0.5.5:** funciona com Python 3.8 a 3.13 (no Mac, o `python3` do próprio macOS); lançador de duplo clique para Mac; escolha do browser e aviso claro em browsers antigos.

**Novo na v0.5.4: relatório da experiência.** Na página de cada purificação, **Conclude & write report** escreve o relatório a partir dos registos (constructo, expressão, cada passo com os cromatogramas, pools e tubos, rendimento, qualidade e campos EXPERT, com um resumo em texto corrido no estilo de uma secção de métodos) e congela-o: não pode ser alterado nem apagado, as correções são versões novas com o motivo, e a impressão digital SHA-256 mostra qualquer alteração feita fora do PurifyLog. Imprime-se ou guarda-se como PDF. Manual em `docs/MANUAL_INVESTIGADOR.md`.

**Novo na v0.5.3:** ficheiros de FPLC de qualquer marca (ÄKTA/UNICORN, Bio-Rad ChromLab e BioLogic, AIA `.cdf`, CSV/TXT/folhas), com traçado e picos.

**Novo na v0.4.2: ajuda dentro do software.** Cada campo explica-se por baixo (o que é, unidade, exemplo), cada lista tem **How to choose** com o significado de cada opção, e a página **Help** reúne primeiros passos, as decisões principais, a referência de todos os campos e um glossário.

**Novo na v0.4.0** (`docs/IDENTIFIERS_AND_ML.md`):

- **Pessoas identificadas pelo ORCID iD** (ou, na falta dele, pelo perfil Google Scholar). Cada alteração fica atribuída à pessoa escolhida no canto superior direito.
- **IDs persistentes** em todos os registos: não mudam, não são reutilizados e acompanham backups e exportações.
- **Identificadores externos validados e ligados**: UniProt, PDB, NCBI Taxonomy, Addgene, GenBank/ENA/RefSeq, Cellosaurus, ROR.
- **Propriedades calculadas** a partir da sequência (massa, pI, ε280) e **pesquisa por sequência** nos constructos da base, que mostra o que aconteceu a proteínas iguais ou parecidas.
- **Exportação para ML**: tabelas organizadas, FASTA, dicionário de dados, somas SHA-256 e metadados RO-Crate.

A v0.3.0 implementou a **Supplementary Sheet S2** do artigo *“EXPERT” A Practical and Forward-Looking Guide to Capturing Protein Expression and Purification Metadata to develop Machine Learning Models* (Journal of Biological Chemistry, Journal Pre-proof, DOI [10.1016/j.jbc.2026.113610](https://doi.org/10.1016/j.jbc.2026.113610)): os quatro modelos (E. coli, células de inseto, células de mamífero e cell-free), os níveis de importância de cada campo e a notação de buffers. Consulte `docs/EXPERT_ALIGNMENT.md`.

## Abrir a aplicação

Extraia o ZIP completo para uma pasta onde tenha permissão para gravar. Os downloads **`_Windows`** e **`_macOS`** trazem o Python dentro: não é preciso instalar nada (no Mac há um Python para chips Apple e outro para Intel, e o lançador escolhe). O download sem sufixo precisa de **Python 3.8 ou superior já disponível** (testado de 3.8 a 3.13 em Linux; no Mac, o `python3` que o macOS instala com as Command Line Tools é a 3.9 e deve servir, mas ainda não foi testado num Mac nem no Windows). O programa usa apenas a biblioteca padrão do Python; os lançadores não instalam nada.

| Sistema | Como iniciar |
| --- | --- |
| Windows | Abra `START_PURIFYLOG_WINDOWS.bat`. Procura Python existente, incluindo Anaconda/Miniconda. |
| macOS | Duplo clique em `START_PURIFYLOG_MAC.command` (da primeira vez, botão direito > Abrir). Sem Python, o macOS oferece instalar as *command line developer tools*, que o incluem. |
| Linux | No Terminal, execute `sh START_PURIFYLOG_MAC_LINUX.sh`. |
| Qualquer sistema | `python launch.py --diagnose`, depois `python launch.py` (ou `python3`). |

**Browser.** O PurifyLog abre no browser habitual do computador e funciona com Chrome, Microsoft Edge e Firefox recentes e com Safari 13.1 ou mais recente (browsers de 2020 em diante). Num browser demasiado antigo, a página não fica em branco: diz que o browser é antigo e o que fazer. Para escolher o browser, junte `--browser chrome` (ou `edge`, `firefox`, `safari`, `default`) ao lançador, ou defina `PURIFYLOG_BROWSER`. Num Mac anterior ao macOS 11, cujo Safari pode ser antigo, o PurifyLog prefere Chrome, Firefox ou Edge quando estão instalados. Testado em Chromium; Firefox e Safari ainda não foram testados.

Mantenha a janela do terminal aberta. O endereço aparece no terminal, normalmente `http://127.0.0.1:8765/`. Para encerrar, pressione Ctrl+C. Pode indicar o interpretador com `PURIFYLOG_PYTHON`.

Numa base vazia, o painel inicial oferece **Add yourself (ORCID iD)** e **Load demo data**: registos sintéticos que mostram todo o fluxo, incluindo um resultado negativo, uma expressão em células de mamífero, equipamento com manutenção agendada e dois constructos da mesma proteína para a pesquisa por sequência. Se ainda não houver pessoas, a demo usa o registo de teste público do ORCID (Josiah Carberry, um investigador fictício); substitua-o pelos membros do laboratório.

## Organização do ecrã

| Secção | Para quê |
| --- | --- |
| Dashboard | Registos EXPERT que precisam de atenção, trabalho recente, equipamento com manutenção próxima ou em reparação. |
| Constructs, Plates, Expression, Purification | Registo do trabalho. Cada registo abre numa página própria com **Edit**, **EXPERT details** e o painel **EXPERT readiness**. |
| Sample inventory | Tubos, pellets, placas e alíquotas com localização e histórico de movimentos. Filtro por texto e tipo. |
| EXPERT reporting | Estado de cada registo EXPERT, definições de resultado do laboratório, exportação para depósito e edição de metadados em Excel. |
| Sequence search | Proteínas iguais ou parecidas já registadas e o que lhes aconteceu (sistemas, resultados, rendimento), com alinhamento. |
| Data checks | Valores que se contradizem ou que são quase de certeza erros de digitação ou de unidades (v0.4.1). |
| People | Membros do laboratório com ORCID iD, perfil do laboratório (nome, instituição com ROR, licença das exportações). |
| Lab setup | Instrumentos, centrífugas e rotores, colunas, estirpes e linhas celulares (com NCBI Taxonomy e Cellosaurus), meios, antibióticos e listas — com importação/exportação Excel. |
| Backup & data | Backups, exportações (incluindo o conjunto de dados para ML) e localização da base de dados. |
| Help | Primeiros passos, como escolher nas decisões principais, referência de todos os campos e glossário, com pesquisa (v0.4.2). |

Atalhos: `/` procura qualquer ID (código interno ou ID persistente) ou alvo; `Esc` fecha um formulário (pede confirmação se houver alterações); `Ctrl+Enter` grava.

Os formulários já não perdem o que foi escrito: um erro de validação mantém o formulário aberto e preenchido, e as notificações não redesenham o formulário.

## Pessoas, ORCID e IDs persistentes

1. Em **People → Add person**, escreva o ORCID iD e use **Look up on ORCID** para preencher nome, afiliação e ROR a partir do registo público (precisa de internet; sem ela, o iD é verificado pelo dígito de controlo e pode ser gravado). Quem não tem ORCID iD pode ser registado com o perfil Google Scholar; o registo no ORCID é gratuito em orcid.org.
2. No canto superior direito escolha **quem está a trabalhar**. Os registos criados ou alterados a seguir mostram “Created … by” e “last change … by” com o ORCID iD, e o histórico de alterações guarda a pessoa. A escolha fica neste navegador; não há palavra-passe.
3. Para muitas pessoas de uma vez, use o separador **People** do livro Excel do inventário (Lab setup → Download workbook).
4. Cada registo tem um **Persistent ID** (UUID) na página de detalhe, com **Copy**. Use-o para citar o registo no ELN ou num depósito. Colado na pesquisa global, abre o registo ou diz quando foi apagado.

5. O painel **Change history** de cada constructo, expressão e purificação mostra quem alterou o quê e quando, com os valores antes e depois (v0.4.1).

**Named in exports** decide, por pessoa, se o nome e o ORCID iD podem aparecer nas exportações. Detalhes em `docs/IDENTIFIERS_AND_ML.md`.

## Registar uma experiência com EXPERT

1. Crie o constructo, a expressão e, quando existir, a purificação. No formulário da expressão escolha o **Expression system** (E. coli/bacteriano, inseto, mamífero, cell-free…) e a **Scale** (small-scale screen ou scale-up). O sistema escolhe o modelo EXPERT aplicável.
2. Em cada registo, **EXPERT details** mostra apenas os campos que se aplicam a esse sistema, agrupados, com o identificador S2 (T1, EB1, CFE11…), o nível de importância (Critical, Highly enabling, Optional) e a descrição “What to capture” do S2.
3. O painel **EXPERT readiness** lista o que falta; **Fill** abre o formulário certo no campo certo.
4. Registe também resultados negativos (sem expressão, insolúvel, agregado…). Uma expressão sem purificação continua a ser um registo EXPERT.
5. Marque o pool final (Reporting role = Final product) para calcular rendimento e preencher os campos de qualidade Q1–Q4.

Campos ausentes nunca impedem a gravação. A pontuação sugerida (O2) é uma heurística do PurifyLog — campos críticos ×3, altamente facilitadores ×2, opcionais ×1 — e só é exportada a pontuação que introduzir.

Identificadores (UniProt, PDB, NCBI Taxonomy, Addgene, acessos GenBank/ENA/RefSeq) são verificados ao gravar e mostrados como ligações; um nome de entrada UniProt como `CAH2_HUMAN` é recusado com a indicação do acesso a usar.

Valores calculados a partir do que já regista: P1/P8/P11 (método de cada passo de purificação, por ordem; pode fixar o passo de cada operação), P7/P10/P13 (massa de saída do passo ÷ volume de cultura, ou valor manual), E9 (soma dos pellets), E10/E11 (operação de lise), P4 (resultado), Q4 (identidade por MS). A sequência codificante (C1) é traduzida e comparada com a sequência proteica (C2); diferenças aparecem como nota.

### Definições de resultado

Em **EXPERT reporting → Outcome definitions** registe o que o laboratório considera sucesso ou falha em cada fase (small-scale screen, scale-up, purification, quality control). A base inclui exemplos tirados do artigo, que deve substituir pelos seus limiares. As definições são exportadas com o depósito e podem ser inseridas no limiar de cada registo.

### Exportar para depósito

**Export EXPERT workbook** cria um ficheiro com o formato do S2: um separador por sistema de expressão, com as seis linhas de cabeçalho do S2 (Group, ID, Description, Importance, What to capture, Format) e uma linha por expressão × purificação. Inclui ainda **Readiness**, **Outcome definitions** e **Buffer format**.

Construtos marcados **Confidential target** são anonimizados: nome, identificadores, sequências e notas são omitidos e os códigos internos substituídos por pseudónimos estáveis. **Fully anonymised** aplica isto a todos os registos.

### Propriedades calculadas e pesquisa por sequência

A página do constructo mostra a massa, o pI, o ε280 (Cys reduzidas e cistinas), a A280 de 1 mg/mL e o GRAVY calculados a partir da sequência, com as convenções do ExPASy ProtParam, e avisa se os valores gravados forem diferentes. **Use these values** grava-os. O painel **Similar constructs** e a página **Sequence search** comparam sequências (Smith–Waterman, BLOSUM62, E-value ≤ 0,001) com todos os constructos da base e mostram as tentativas anteriores, os resultados e o melhor rendimento de cada um. Nada sai do computador.

### Exportar para ML

**Backup & data → ML dataset** cria um ZIP com `records.csv` (uma linha por expressão × purificação, negativos incluídos), `constructs.csv`, passos de purificação, componentes de buffer, contribuidores com ORCID iD, FASTA, dicionário de dados, `manifest.json` com SHA-256 e `ro-crate-metadata.json`. As linhas usam os IDs persistentes, por isso exportações sucessivas ou de vários laboratórios combinam-se sem duplicados. Os alvos confidenciais são anonimizados por omissão. Formato descrito em `docs/IDENTIFIERS_AND_ML.md` e no `README.txt` dentro do ZIP.

### Buffers

```text
pH 7.5; BUFF HEPES, 50 mM; SALT NaCl, 150 mM; GLY, 5% (w/v); RED TCEP, 1 mM
```

Papéis: `BUFF`, `SALT`, `GLY`, `DET`, `RED`, `OTHER` (pode repetir-se); unidades `mM`, `% (w/v)`, `% (v/v)`. O glicerol escreve-se `GLY, 5% (w/v)` como no S2; a forma do artigo `GLY 5% (w/v)` também é aceite. **Build buffer…** monta a string. A aplicação valida a sintaxe, não a química.

## Equipamento em Excel

Em **Lab setup**, **Download workbook** exporta o inventário do laboratório para um `.xlsx` com separadores: People, Instruments, Equipment models, Rotors, Column models, Columns, Host strains, Chemicals, Media, Antibiotics, Manufacturers, Lists e Valid values, mais um separador **How to use**.

Para acrescentar uma centrífuga, um rotor, uma coluna ou uma estirpe, adicione uma linha no separador certo e use **Import from Excel**. Antes de gravar, a aplicação mostra cada registo novo, cada campo alterado (antes → depois) e cada erro, com o número da linha. Com erros, nada é gravado; sem erros, tudo é gravado numa só transação.

- As linhas são identificadas pelas colunas marcadas com `*` (por exemplo, Asset tag nos instrumentos e colunas). Pessoas são identificadas pelo ORCID iD ou, sem ele, pelo perfil Google Scholar.
- ORCID iD, ROR, NCBI Taxonomy, Cellosaurus, ChEBI e PubChem são verificados; um erro de digitação aparece na pré-visualização com o número da linha.
- A coluna **Persistent ID (read only)** é só informativa e é ignorada na importação.
- Uma célula vazia mantém o valor guardado. Nada é apagado a partir do Excel: use Status = Retired.
- Fabricantes, categorias e modelos novos são criados automaticamente.
- Datas Excel (calendários 1900 e 1904) ou texto `YYYY-MM-DD`. Fórmulas são aceites (usa-se o último valor calculado pelo Excel).
- Instrumentos com data **Next service due** aparecem no Dashboard 30 dias antes.
- Instrumentos antigos sem asset tag aparecem como `#id` e continuam a ser reconhecidos.

`templates/PurifyLog_Lab_Inventory_Template_v0.5.3.xlsx` é o mesmo ficheiro gerado a partir de uma base nova (com o catálogo de referência). `templates/EXPERT_Deposition_Layout_v0.4.1.xlsx` mostra o formato do depósito sem dados. `templates/ML_export_data_dictionary_v1.1.csv` descreve as colunas do conjunto de dados para ML.

## Editar metadados em Excel

Em **EXPERT reporting → Edit metadata in Excel**: **Metadata XLSX**, editar a folha `Reporting`, **Import XLSX** (ou `.ods`), rever e **Apply changes**. Use os identificadores e revisões do export da sua base. Aqui, ao contrário do inventário, uma célula vazia apaga o campo. A importação só atualiza metadados de registos existentes. CSV é apenas exportação.

## Excel, LibreOffice, OpenOffice e Google Sheets

Os livros que o PurifyLog cria (metadados, inventário do laboratório, depósito EXPERT) são `.xlsx`, o formato Office Open XML, uma norma aberta (ECMA-376 / ISO/IEC 29500). O PurifyLog escreve-os com o seu próprio código: não é preciso ter Excel nem licença da Microsoft para os criar, abrir ou editar.

Para devolver um livro editado ao PurifyLog (**Import from Excel**, **Import XLSX**) aceita-se `.xlsx` ou `.ods` (OpenDocument):

| Programa | Abrir | Gravar para importar |
| --- | --- | --- |
| Microsoft Excel | sim | `.xlsx` |
| LibreOffice Calc | sim (verificado) | `.xlsx` ou `.ods` (verificado) |
| Apache OpenOffice Calc | sim | `.ods` (o OpenOffice não grava `.xlsx`) |
| Google Sheets | importar o `.xlsx` | Ficheiro → Transferir → `.xlsx` ou `.ods` |

As fórmulas nunca são executadas: uma célula com fórmula é recusada na importação (cole como valores). Datas escritas como datas são aceites em qualquer dos formatos. Ao escrever num programa de folhas de cálculo, valores como `SEPT2`, `MARCH1` ou `1-2` podem ser convertidos em datas pelo próprio programa: escreva-os com `'` à frente ou formate a coluna como texto. O CSV de exportação é UTF-8 com BOM (abre com acentos e símbolos corretos no Excel) e protege texto que comece por `=`, `+`, `-` ou `@`.

## Dados, atualização e backups

A base SQLite é a fonte dos dados; as páginas, os formulários e as exportações (EXPERT, Excel, JSON) são formas de os ver ou transportar. A base SQLite fica em `data/purifylog.sqlite` e os ficheiros originais dos aparelhos (ÄKTA/UNICORN, Bio-Rad, AIA, CSV…) em `data/imports/` (ou na pasta indicada por `PURIFYLOG_DATA_DIR`). A aplicação só aceita ligações locais (localhost).

**Atualizar a partir da v0.3.0, v0.2.0 ou v0.1.1:** faça **Backup all data** na versão anterior, encerre-a, extraia este pacote numa pasta nova e restaure:

```bash
python restore_backup.py caminho_do_backup.zip --destination data
python launch.py
```

O arranque acrescenta as tabelas e colunas novas sem alterar os registos existentes: na v0.4.0, pessoas, perfil do laboratório, IDs persistentes (atribuídos aos registos existentes sem criar entradas no histórico), identificadores das estirpes e o autor de cada alteração no histórico; na v0.3.0, definições de resultado, datas de manutenção e genótipo de estirpes. Registos antigos aparecem sem autor. Metadados da v0.2.0 mantêm-se; buffers antigos `GLY 5%` são exportados na notação S2.

Desde a v0.4.1 o PurifyLog faz sozinho uma cópia da base antes de cada atualização e uma por dia de uso (`data/snapshots/`, últimas 10), e o Dashboard lembra quando o último backup completo tem mais de 14 dias. Essas cópias ficam no mesmo computador; o backup completo deve ser guardado noutro sítio.

**Backup all data** conserva SQLite, histórico e ficheiros brutos. JSON, XLSX e CSV são formatos de intercâmbio. Consulte `docs/DATA_AND_BACKUPS.md`.

## Funcionalidades preservadas

Stocks físicos, placas, starters, antibióticos, pellets, localizações e movimentos, equipamentos e rotores relacionais, colunas, operações FPLC (fases, gradientes, segmentos de execução) e importação opcional dos ficheiros do FPLC de qualquer marca (ZIP do UNICORN, CSV do ChromLab, texto do BioLogic, AIA `.cdf`, CSV/TXT/folha genéricos), histórico de alterações, backups com SHA-256, EXPERT S2 completo e inventário em Excel.

## Verificação

```bash
python -m unittest discover -s tests -v
```

Consulte `VALIDATION.md`. `BUILD_WINDOWS_APP.bat` é opcional (instala PyInstaller numa pasta de build) e não foi executado nesta entrega.
