# Manual do investigador

Para a edição **PurifyLog Individual**. Este manual explica como registar uma proteína do constructo ao tubo no congelador, e como tirar os dados para um depósito, para análise ou para outra base de dados. Os nomes dos botões e páginas aparecem como no programa, em inglês.

Dentro do programa, cada campo tem uma linha de ajuda e cada lista tem **How to choose**. A página **Help** tem os primeiros passos, as decisões principais, a referência de todos os campos e o glossário, tudo pesquisável.

## 1. O que é o PurifyLog, e o que não é

O PurifyLog é uma base de dados local. Guarda num ficheiro do seu computador (`data/purifylog.sqlite`) os constructos, expressões, purificações, tubos e equipamento do laboratório, e os ficheiros originais dos aparelhos (`data/imports/`).

Não é um caderno eletrónico (ELN) validado. Quando uma purificação termina, o PurifyLog escreve um **relatório da experiência** a partir dos registos e congela-o (secção 4, “Concluir”); o PDF pode ir para o ELN ou caderno da instituição, ou ficar como o seu registo se não tiver ELN. Nesta edição o autor é a pessoa escolhida no canto superior direito (atribuição, não login). Mais em `docs/DATABASE_VS_ELN.md`.

## 2. Primeiros passos

1. Abra o programa (Windows: `START_PURIFYLOG_WINDOWS.bat`; macOS e Linux: `sh START_PURIFYLOG_MAC_LINUX.sh`). Mantenha a janela do terminal aberta; o endereço aparece lá, normalmente `http://127.0.0.1:8765/`.
2. Em **Help** tem os primeiros passos, cada um com um botão que leva ao sítio certo. Numa base vazia, o Dashboard mostra-os também.
3. Diga quem é: **Add yourself (ORCID iD)**, ou escolha o seu nome no canto superior direito. Tudo o que criar ou alterar fica com o seu nome.
4. Se quiser ver um exemplo completo, use **Load demo data**. Os registos da demonstração começam por `DEMO` e podem ser apagados depois.

## 3. Pessoas e autoria

- Cada pessoa é identificada pelo **ORCID iD** (gratuito em orcid.org) ou, sem ele, pelo perfil Google Scholar.
- Em **People → Add person**, **Look up on ORCID** preenche o nome, a afiliação e o ROR a partir do registo público (precisa de internet).
- A pessoa escolhida no canto superior direito assina as alterações. Não é um login: qualquer pessoa no computador pode escolher qualquer nome.
- **Named in exports** decide se o nome e o ORCID iD de alguém podem aparecer em exportações partilhadas fora do laboratório.

## 4. Registar o trabalho, passo a passo

A cadeia é sempre a mesma, e cada registo aponta para o anterior:

| Registo | O que guarda | Onde |
|---|---|---|
| Construct | alvo, tags, vetor, sequência expressa, stocks de plasmídeo | **Constructs → New construct** |
| Plate (opcional) | transformação ou estria, meio, antibiótico, localização | **Plates** |
| Expression | hospedeiro, meio, indução, temperatura, culturas iniciais, pellets | **Expression** ou a página do constructo |
| Purification | material de partida e os passos (operações) por ordem | **Purification** ou a página da expressão |
| Pool | frações juntas, volume, concentração, tampão, papel (final, intermédio…) | página da purificação |
| Aliquot | cada tubo do pool, com etiqueta, volume e localização | formulário do pool |

### Constructo

- Escreva a **sequência expressa** (a proteína como é feita, com tags). A massa, o pI e o coeficiente de extinção são calculados a partir dela.
- **Exact N-terminal sequence** e **Exact C-terminal sequence** ajudam a confirmar que a sequência é a certa.
- Os IDs externos (UniProt, NCBI Taxonomy, Addgene, PDB…) entram em **EXPERT details** e são verificados ao gravar.

### Expressão

- Escolha o **Expression system** e a **Scale**. O sistema decide que campos EXPERT se aplicam (E. coli, inseto, mamífero ou cell-free).
- Registe também as expressões que falharam: “no expression”, “insoluble”… São tão úteis como as que correram bem, para planear e para aprendizagem automática.
- Os pellets ficam como tubos no inventário, cada um com massa e localização.

### Planear a purificação: protocolos e planos

Antes de começar, pode planear a purificação. O plano diz que passos vai fazer, o que preparar e que resultados registar em cada passo; depois, o PurifyLog mostra o que já está registado e o que falta.

**Protocolos.** A página **Protocols** guarda os protocolos do laboratório. Cada protocolo tem:

- os passos pela ordem, cada um com os valores de que parte (o mesmo formulário das operações: coluna, tampões, fluxo, g, tempo…);
- os resultados a registar em cada passo: o PurifyLog sugere-os pelo tipo de passo (por exemplo, na cromatografia: coluna, tampão, frações juntas, ficheiro do aparelho, proteína depois do passo) e pode acrescentar resultados seus, como “SDS-PAGE das frações (referência do gel)”;
- o que preparar (tampões e materiais) e o que o produto final tem de ter (pool marcado **Final product**, volume, concentração, tampão, pureza);
- um estado: **Draft** enquanto o está a afinar, **Established** quando o laboratório confia nele, **Retired** quando já não se usa.

A forma mais rápida de escrever um protocolo é a partir de uma purificação que correu bem: abra-a e use **Save as protocol**. Reveja os passos e os resultados a registar, e grave.

**Versões.** Quando o protocolo passa a **Established**, ou quando um plano o usa pela primeira vez, a versão atual fica **fixa**: não muda mais, e cada plano guarda a versão que seguiu (com a impressão digital SHA-256). Se mudar os passos, os valores, os resultados a registar, o objetivo ou a referência de um protocolo com a versão fixa, ao gravar o PurifyLog escreve a versão seguinte e pede uma nota sobre o que mudou e porquê. Mudar só o nome ou o estado não cria versão. **Versions** mostra as versões, quem as fixou, a nota e o que mudou em relação à anterior; **Open** abre cada uma para imprimir. Um protocolo usado por um plano não se apaga: passe-o a **Retired**.

**Planear.** **Plan a purification** (na página Protocols ou na lista de purificações):

1. Escolha a expressão de onde parte e o protocolo, ou **Exploratory** se ainda não há protocolo e vai decidindo os passos à medida.
2. Veja a visão geral: os passos, o que preparar, o equipamento (com aviso se estiver avariado ou com manutenção em atraso ou nos próximos 14 dias) e quantos resultados vai registar.
3. **Commit plan** cria a purificação com o plano. Até aqui nada foi gravado.

**Durante a purificação.** O painel **Plan** da purificação mostra cada passo:

- **Record this step** abre o formulário do passo já preenchido com os valores do plano; altere o que fez de forma diferente e grave;
- cada resultado tem ✓ quando está registado e ○ quando falta; os resultados próprios (como a referência do gel) escrevem-se ali e gravam-se com **Save notes**;
- se um valor ficou diferente do plano, aparece em **Changes from the plan** (por exemplo, RCF 40000 → 30000). Escreva porquê;
- **Add step** acrescenta um passo que não estava previsto;
- **Bench sheet** abre a folha para a bancada: o que preparar, o equipamento, os valores planeados e espaços para os resultados. Imprima-a ou guarde-a como PDF.

**Depois da purificação.** **Save as protocol** (no topo da página da purificação) escreve um protocolo a partir do que foi feito. Se a purificação seguiu um protocolo, pode escolher a **versão seguinte desse protocolo**: o PurifyLog mostra o que mudaria (por exemplo, RCF 40000 → 30000) e preenche a nota da versão. Os passos do protocolo que esta purificação não fez ficam no lugar, a menos que desligue essa opção. Nada é gravado até gravar o protocolo no editor.

O relatório da experiência (abaixo) diz que protocolo e versão a purificação seguiu, ou que foi exploratória, e o que mudou em relação ao plano, com o motivo.

### Purificação e operações

Acrescente os passos pela ordem em que os fez: lise, centrifugação, filtração, cromatografia, troca de tampão, controlo de qualidade, armazenamento. O tipo de operação muda os campos do formulário.

Na cromatografia (FPLC):

1. Escolha o **FPLC system**, a **Technique** e a coluna. O volume da coluna, o fluxo e o limite de pressão são preenchidos a partir do catálogo e continuam editáveis.
2. Escreva os tampões em notação EXPERT (ver secção 6).
3. Em **2 · Method phases** registe as fases (equilíbrio, aplicação da amostra, lavagem, eluição…) em volumes de coluna (CV), mL ou minutos.
4. Em **Upload result file(s)** junte os ficheiros do aparelho, de qualquer marca:

| Aparelho (software) | O que exportar |
|---|---|
| Cytiva ÄKTA (UNICORN 7) | o ZIP de resultado; para as curvas, também o cromatograma em ASCII (.asc) ou AIA (.cdf) |
| Bio-Rad NGC (ChromLab) | **Export as .csv** no run |
| Bio-Rad BioLogic DuoFlow / QuadTec | a exportação de texto (.TXT) |
| Outros | as curvas em CSV/TXT, AIA (.cdf), ou uma folha `.xlsx`/`.ods` com uma coluna de volume ou tempo |

O ficheiro original fica guardado sem alterações. Cada run mostra o traçado de UV, os picos, o pico de eluição com a %B, o máximo de UV e as frações. Os picos são aproximados: servem para pesquisar e comparar runs; para quantificar, use a integração do software do aparelho.

### Pools e tubos

- Marque o **Reporting role**: **Final product** é o que conta para o rendimento e para os campos de qualidade EXPERT.
- Cada tubo tem uma localização (local, congelador, prateleira, caixa, posição). Mudanças de sítio ficam no histórico do tubo, em **Sample inventory**.

### Concluir: o relatório da experiência

Quando a purificação estiver terminada, abra-a e use **Conclude & write report** (painel **Experiment report**).

1. O PurifyLog escreve o relatório a partir do que está registado: constructo, expressão, cada passo pela ordem com os cromatogramas, pools e tubos, rendimento, qualidade e campos EXPERT, com um resumo em texto corrido. Se houve um plano, diz o protocolo e a versão seguidos, as alterações ao plano e o que ficou por registar. Veja a pré-visualização.
2. Marque a confirmação e carregue em **Freeze version 1**. O relatório fica congelado, com o seu nome e a data.
3. **Open** abre o relatório: **Print / Save as PDF** para o guardar ou imprimir, **Download HTML** para uma cópia.
4. Se depois mudar algum registo, o painel avisa que os registos mudaram. A versão 1 não muda; **Write version 2** escreve a seguinte, e pede o motivo.

No fim de cada relatório está a impressão digital (SHA-256). Se uma cópia guardada noutro sítio tiver a mesma impressão digital que o PurifyLog mostra, é o mesmo relatório. Se alguém alterar um relatório fora do PurifyLog, ele aparece como **Altered**.

## 5. EXPERT: o que é e como completar

O EXPERT (Journal of Biological Chemistry, 2026) define que informação registar numa expressão e purificação para que possa ser repetida e reutilizada. Cada campo tem uma importância: **Critical**, **Highly enabling** ou **Optional**.

1. Em cada registo, **EXPERT details** mostra os campos do sistema de expressão escolhido, com o identificador do S2 (T1, EB3, P7…) e a importância.
2. O painel **EXPERT readiness** lista o que falta; **Fill** abre o formulário no campo certo.
3. Campos em falta nunca impedem a gravação.
4. Em **EXPERT reporting → Outcome definitions**, escreva o que o seu laboratório considera sucesso ou falha em cada fase (por exemplo, “low yield = abaixo de 1 mg/L em scale-up”), para todos julgarem da mesma forma.

Muitos valores são calculados a partir do que já registou (rendimento por passo, massa de pellets, método de lise, identidade por MS). Detalhes em `docs/EXPERT_ALIGNMENT.md`.

## 6. Tampões

Os tampões escrevem-se em notação EXPERT: primeiro o pH, depois cada componente com o seu papel, nome e concentração, separados por ponto e vírgula.

```text
pH 7.5; BUFF HEPES, 50 mM; SALT NaCl, 150 mM; GLY, 5% (w/v); RED TCEP, 1 mM
```

Papéis: `BUFF` (tampão), `SALT`, `GLY` (glicerol), `DET` (detergente), `RED` (redutor), `OTHER` (por exemplo, imidazol). Unidades: `mM`, `% (w/v)`, `% (v/v)`. **Build buffer…** monta a frase por si. O programa verifica a escrita, não a química.

## 7. Encontrar o que já foi feito

- **`/`** em qualquer página abre a pesquisa: código interno, ID persistente ou nome do alvo.
- **Sequence search** procura proteínas iguais ou parecidas já registadas e mostra o que lhes aconteceu: sistema, resultado e melhor rendimento, com o alinhamento.
- **Data checks** lista valores que se contradizem (purificado mas sem expressão) ou que não podem estar certos (mais proteína do que células, unidades trocadas).
- Cada registo tem **Change history**: quem mudou o quê e quando, com o valor antes e depois.

## 8. Equipamento e listas do laboratório

**Lab setup** guarda instrumentos (com asset tag e manutenção), centrífugas e rotores, sistemas FPLC, colunas, estirpes e linhas celulares, químicos, meios, antibióticos e listas.

A forma mais rápida de os introduzir é o livro Excel: **Download workbook**, preencher, **Import from Excel**. Antes de gravar, o programa mostra cada linha nova, cada alteração e cada erro. Funciona com Excel, LibreOffice, OpenOffice (`.ods`) e Google Sheets. O separador **How to use** explica cada coluna.

## 9. Tirar os dados

| Para… | Use | Onde |
|---|---|---|
| depositar ou publicar com o EXPERT | **Export EXPERT workbook** (formato S2, um separador por sistema) | **EXPERT reporting** |
| análise ou aprendizagem automática | **ML dataset** (tabelas, FASTA, dicionário de dados, RO-Crate) | **Backup & data** |
| passar para outro PurifyLog | **JSON export** | **Backup & data** |
| editar metadados em massa | **Metadata XLSX** e **Import XLSX** | **EXPERT reporting** |

Alvos marcados **Confidential target** são anonimizados nas exportações: nome, sequência e IDs saem em branco e os códigos são trocados por pseudónimos estáveis. **Fully anonymised** faz o mesmo a todos os registos. Formatos em `docs/IDENTIFIERS_AND_ML.md`.

## 10. Cópias de segurança e atualizações

- O programa faz uma cópia automática por dia e outra antes de cada atualização (mantém as 10 mais recentes).
- **Download full backup** (em **Backup & data**) junta a base e todos os ficheiros dos aparelhos num ZIP com verificação. Guarde-o fora deste computador; o Dashboard lembra quando já passou muito tempo.
- Para atualizar: faça o backup completo, feche a versão antiga, abra a nova numa pasta nova e restaure. Detalhes em `docs/DATA_AND_BACKUPS.md`.

## 11. Perguntas frequentes

**Posso apagar os dados da demonstração?** Sim. Os registos começam por `DEMO`; apague o constructo e o programa diz antes o que mais será apagado.

**O meu aparelho não está na lista.** Acrescente-o em **Lab setup** ou no livro Excel. O nome escrito no ficheiro do aparelho também é aceite.

**Um campo não se aplica ao meu trabalho.** Deixe-o vazio. Nada obriga a preencher; o painel EXPERT readiness só mostra o que falta.

**Enganei-me num registo.** Use **Edit**. A alteração fica no histórico com o seu nome; o valor antigo continua visível em **Change history**.

**Enganei-me num registo e o relatório já estava congelado.** Corrija o registo e escreva a versão seguinte do relatório, com o motivo. A versão anterior fica guardada tal como estava; os relatórios nunca são apagados.

**Os dados saem do meu computador?** Não, exceto quando usa **Look up on ORCID** (consulta o registo público do ORCID) ou quando exporta e envia um ficheiro.
