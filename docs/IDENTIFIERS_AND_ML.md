# Identificadores, pessoas e exportação para ML — v0.4.1

A v0.4.0 responde a dois objetivos: manter registos internos que possam ser pesquisados e usados para aprendizagem automática (ML), e ter os metadados-chave em formatos que outras bases de dados aceitam ou para os quais conseguem apontar. Para isso cada registo tem um ID persistente, cada pessoa é identificada pelo ORCID iD e os identificadores externos (UniProt, PDB, NCBI Taxonomy…) são validados e ligados.

## 1. IDs persistentes

Cada constructo, placa, expressão, purificação, operação, pool, amostra física, instrumento, coluna e pessoa recebe, ao ser criado, um **ID persistente**: um UUID (por exemplo `3f2a9c1e-5b7d-4c1a-9e0f-2d6b8a4c7e11`). Aparece nas páginas de detalhe (**Persistent ID**, com botão **Copy**) e em todas as exportações.

- **Não muda.** Editar o registo, mudar o código interno ou exportar não altera o ID; a base de dados recusa qualquer tentativa de o alterar.
- **Não é reutilizado.** Quando um registo é apagado, o ID fica em `retired_ids`. A pesquisa global (`/`) aceita um ID persistente, completo ou o início, e diz se o registo existe ou quando foi apagado.
- **Viaja com os dados.** Backup completo e restauro mantêm tudo. A exportação/importação JSON mantém os IDs dos registos, das amostras, das pessoas e o perfil do laboratório (não o histórico de alterações).
- **Também na forma URN.** `urn:uuid:3f2a…` é aceite onde se aceita o ID.

Os códigos internos (`DEMO001-E002-PUR01`) continuam a ser os do dia a dia. O ID persistente serve para ligar: citá-lo no ELN, num depósito ou num conjunto de dados de ML aponta para um registo sem ambiguidade, mesmo que o código mude ou os dados sejam combinados com os de outro laboratório. A base tem também um **Database ID** (página People → Lab profile) que identifica a origem nas exportações.

Porque não números de acesso como no PDB? Um número de acesso precisa de uma entidade central que o atribua. Um UUID é gerado localmente sem colisões. Se um dia existir um serviço central (ver secção 6), pode atribuir números de acesso e guardar a correspondência com os UUID.

## 2. Pessoas e ORCID

Página **People** (ou separador People do livro Excel do inventário).

- **ORCID iD** é o identificador preferido: é gratuito, permanente e usado por revistas, financiadores e bases de dados como o PDB e a BioStudies. O PurifyLog verifica o dígito de controlo (deteta erros de digitação) e normaliza a forma (`https://orcid.org/…` → `0000-0002-1825-0097`).
- **Google Scholar** é aceite para quem não tem ORCID iD, como ligação ao perfil. Não é um identificador persistente (os perfis podem ser apagados ou fundidos), não tem API pública e não pode ser verificado; por isso não substitui o ORCID nas exportações.
- **Look up on ORCID / Check on ORCID** lê o registo público no ORCID (API pública, sem conta, uso não comercial permitido pelos termos do ORCID): nome, afiliação atual com ROR e, se existir, a ligação ao Google Scholar. Só é feito quando carrega no botão e envia apenas o iD. O estado fica **format checked** (dígito de controlo) ou **found on ORCID** (registo público encontrado, com data). Sem internet, o iD pode ser gravado na mesma.

### Quem está a trabalhar

No canto superior direito escolhe-se a pessoa que está a trabalhar. A escolha fica guardada nesse navegador e é enviada com cada alteração. A partir daí:

- o histórico (`audit_events`) regista quem fez cada alteração;
- as páginas mostram **Created … by** e **last change … by**, com o ORCID iD;
- as exportações EXPERT e ML indicam os contribuidores pelo ORCID iD.

Registos criados antes da v0.4.0 aparecem sem autor.

### Atribuição e autenticação

Na edição Individual não há palavras-passe: quem usa o computador pode escolher qualquer nome. É atribuição declarada, útil para saber quem fez o quê e para dar crédito, mas não é prova de identidade nem assinatura (ver `DATABASE_VS_ELN.md`).

As edições partilhadas (Lab Manager e Organisation) têm contas e sessões: cada alteração fica com a pessoa que tinha a sessão iniciada. Podem também usar **Sign in with ORCID** (OAuth), que prova que a pessoa controla aquele ORCID iD. Exige um cliente da API pública do ORCID (gratuito), um endereço HTTPS público registado no ORCID e o PurifyLog a correr num servidor com esse endereço; o ORCID não aceita `localhost`. O login com ORCID só deixa entrar quem já tem uma conta ativa ligada a esse iD.

### Dados pessoais

Nome, email e ORCID iD são dados pessoais. A opção **Named in exports** (ativa por omissão, pode ser desligada por pessoa) decide se o nome e o iD aparecem nas exportações; mesmo ligada, só aparecem as pessoas que criaram ou alteraram os registos exportados. Pessoas que saem do laboratório marcam-se como **Left**: continuam no histórico, mas deixam de poder ser escolhidas.

## 3. Identificadores externos

Validados ao gravar (formato e, quando existe, dígito de controlo) e mostrados como ligações. Um valor mal escrito é recusado com uma mensagem que diz o que está errado; valores antigos inválidos são assinalados na página do constructo.

| Identificador | Onde | Exemplo | Ligação |
| --- | --- | --- | --- |
| UniProt (EXPERT T4) | Constructo → EXPERT details | `P00918` (não o nome `CAH2_HUMAN`) | uniprot.org |
| PDB (T6), vários | Constructo → EXPERT details | `3KS3, 1CA2` ou `pdb_00003ks3` | rcsb.org |
| NCBI Taxonomy (T3) | Constructo; estirpes e linhas celulares (Excel) | `9606`, `txid562` | ncbi.nlm.nih.gov/Taxonomy |
| Addgene | Constructo → EXPERT details | `26094` | addgene.org |
| GenBank / ENA / RefSeq | Constructo → EXPERT details | `MN908947.3`, `NM_000067.3` | ncbi.nlm.nih.gov (nucleotide ou protein) |
| Cellosaurus (RRID) | Linhas celulares (Excel, Host strains) | `CVCL_0045` (HEK293) | cellosaurus.org |
| ORCID iD | Pessoas | `0000-0002-1825-0097` | orcid.org |
| Google Scholar | Pessoas | ligação `…citations?user=…` | scholar.google.com |
| ROR | Pessoas; instituição (Lab profile) | `05gq02987` | ror.org |
| ChEBI | Químicos (Excel, Chemicals) | `CHEBI:15377` | ebi.ac.uk/chebi |
| PubChem CID | Químicos (Excel, Chemicals) | `962` | pubchem.ncbi.nlm.nih.gov |

A verificação é local: confirma que o identificador está bem formado, não que o registo existe nessa base de dados. Nas exportações os identificadores também podem ser escritos como CURIE (`uniprot:P00918`, `NCBITaxon:9606`), a forma usada por Bioregistry e identifiers.org.

## 4. Propriedades calculadas e pesquisa por sequência

**Calculated from the sequence** (página do constructo): massa média, pI, coeficiente de extinção a 280 nm (Cys reduzidas e cistinas), A280 de 1 mg/mL, GRAVY e carga a pH 7,4, com as convenções do ExPASy ProtParam (massas médias, pK de Bjellqvist, Pace et al. 1995). Conferido com valores do ProtParam para ubiquitina humana (8564,84 Da; pI 6,56) e lisozima de clara de ovo madura (14313,14 Da; pI 9,32). **Use these values** grava massa, pI e ε280 no constructo (cistinas para alvos secretados, de membrana ou periplasmáticos; Cys reduzidas nos restantes). Se os valores gravados diferirem dos calculados, a página avisa.

**Sequence search** (menu Reporting & analysis, ou **Similar constructs** na página do constructo) compara uma sequência com todos os constructos da base e mostra, para cada um, o que aconteceu: tentativas, sistemas de expressão, resultados (incluindo negativos) e melhor rendimento. Responde à pergunta “já tentámos esta proteína ou uma parecida, e como correu?”.

- Alinhamento local Smith–Waterman com BLOSUM62 e penalizações de lacuna 11/1 (as do BLASTP). Pré-seleção (como no FASTA): só são alinhados os constructos cujos 3-mers partilhados caem na mesma diagonal, mais os três melhores. Encontra variantes até cerca de 35% de identidade; homólogos mais distantes podem escapar.
- Identidade = posições idênticas ÷ colunas alinhadas (lacunas incluídas); cobertura da sequência de pesquisa e do constructo.
- Só se mostram correspondências com E-value ≤ 0,001 para o tamanho desta base (estatística de Karlin–Altschul, λ = 0,267, K = 0,041).
- Uma sequência de DNA é traduzida na grelha 1 até ao primeiro codão de paragem.
- Tudo é calculado no computador; nada é enviado. Em Python puro: numa base de teste com 400 constructos, menos de 1 segundo por pesquisa. Não substitui o BLAST contra bases públicas.

## 5. Exportação para ML

**Backup & data → ML dataset** cria um ZIP:

| Ficheiro | Conteúdo |
| --- | --- |
| `records.csv` | Uma linha por expressão × purificação (registo EXPERT), resultados negativos incluídos: sistema, hospedeiro (com NCBI Taxonomy / Cellosaurus), condições de cultura e indução, nível de expressão solúvel, passos de purificação, rendimentos por passo e final, pureza, agregação, Tm, rótulos derivados e completude EXPERT. |
| `constructs.csv` | Identificadores, propriedades calculadas e sequências de cada constructo. |
| `purification_steps.csv` | Passos EXPERT 1–3 de cada registo: técnica, coluna, buffer, pH, massa e rendimento. |
| `buffer_components.csv` | Cada componente de cada buffer: pH, papel (BUFF/SALT/GLY/DET/RED/OTHER), identidade, concentração, unidade e, se o químico estiver na lista Chemicals do laboratório, ChEBI ID e PubChem CID. |
| `contributors.csv` | Pessoas que criaram ou alteraram os registos exportados e aceitaram ser nomeadas, com ORCID iD. |
| `sequences_protein.fasta`, `sequences_cds.fasta` | Sequências; o cabeçalho começa pelo ID persistente do constructo. |
| `data_dictionary.csv` / `.json` | Tipo, unidade, campo EXPERT S2 e significado de cada coluna. |
| `manifest.json` | Versão do formato, opções, contagens e SHA-256 de cada ficheiro. |
| `ro-crate-metadata.json` | Descrição RO-Crate 1.1 (autores pelo ORCID iD, instituição pelo ROR, licença, citação do artigo EXPERT). |
| `README.txt` | Convenções e exemplos de leitura. |

Convenções: UTF-8, separador vírgula; unidades no nome da coluna (`_l`, `_c`, `_h`, `_mg_per_l`, `_percent`); célula vazia = não registado ou não aplicável, nunca zero; booleanos `true`/`false`; `total_expression` é ordinal (`none < low < medium < high`); rendimentos por litro de cultura (cell-free: por litro de reação). As colunas `*_pid` são os IDs persistentes, por isso exportações sucessivas ou de vários laboratórios (distinguidos por `source_database` no manifesto) podem ser combinadas sem duplicados.

Rótulos derivados: `label_expressed` (alvo detetado em qualquer nível, ou purificado), `label_soluble` (expressão solúvel low/medium/high = true; none ou resultado “insoluble” = false), `label_purified` (EXPERT P4). Dependem das definições de resultado do laboratório (EXPERT reporting → Outcome definitions): reveja-as antes de treinar modelos.

Anonimização: **Anonymise confidential targets** (por omissão) retira nome, identificadores, sequências e propriedades calculadas dos constructos marcados confidenciais e substitui os seus IDs persistentes por pseudónimos; **Anonymise all targets** faz o mesmo para todos; **Do not anonymise** só para uso dentro do laboratório. Os pseudónimos são estáveis entre exportações da mesma base (permitem juntar ficheiros) e usam um segredo guardado na base, que nunca é exportado, por isso não podem ser revertidos a partir da exportação.

Leitura em Python:

```python
import pandas as pd
records = pd.read_csv("records.csv")
constructs = pd.read_csv("constructs.csv")
data = records.merge(constructs, on="construct_pid", how="left", suffixes=("", "_construct"))
```

O ficheiro RO-Crate segue a especificação 1.1 e foi verificado pelos testes (entidades referidas existem, ficheiros listados existem); não foi validado com um validador oficial nesta entrega. Defina a licença em People → Lab profile antes de partilhar (por exemplo `CC-BY-4.0`); sem licença, o RO-Crate fica sem o campo recomendado.

## 6. Ligar a outras bases de dados e depositar

| Destino | O que usar |
| --- | --- |
| BioStudies (coleção EXPERT) | **EXPERT workbook**: formato S2; o README lista os contribuidores com ORCID iD e o separador Readiness inclui os IDs persistentes de cada expressão e purificação. |
| Zenodo, repositório institucional, WorkflowHub | **ML dataset**: o RO-Crate descreve autores, instituição, licença e ficheiros. |
| ELN da instituição | Citar o ID persistente (ou o código interno) e anexar a exportação; ver `DATABASE_VS_ELN.md`. |
| UniProt, PDB, NCBI, Addgene, Cellosaurus | Ligações diretas a partir dos identificadores validados. |

Um serviço partilhado, ao estilo do PDB, precisaria além disto de: servidor central com contas e “Sign in with ORCID”; números de acesso atribuídos pelo serviço; validação automática no depósito; publicação adiada até à publicação do artigo; e um dicionário de dados versionado e público. A v0.4.0 prepara esse caminho (IDs persistentes, autores com ORCID iD, referências cruzadas validadas, formato de exportação documentado), mas continua a ser uma aplicação local.
