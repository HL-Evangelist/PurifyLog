# Correspondência com EXPERT — v0.4.0

Fontes analisadas:

- Artigo: *“EXPERT” A Practical and Forward-Looking Guide to Capturing Protein Expression and Purification Metadata to develop Machine Learning Models*, Journal of Biological Chemistry, Journal Pre-proof aceite em 22 de setembro de 2026, DOI [10.1016/j.jbc.2026.113610](https://doi.org/10.1016/j.jbc.2026.113610).
- Supplementary Sheet S2 (`1-s2.0-S0021925826024828-mmc2.xlsx`), SHA-256 `d0e1ca39459286a3493d3fde7a51c4c1301e7c56fabf19b9e1d9bc92a9fd1c69`. Os quatro separadores (E. coli, Insect cells, Mammalian cells, Cell-free) e o separador Buffer format estão em `expert_s2.json`.
- Supplementary Table S1 (conjuntos de dados existentes): lida; não altera a aplicação.

A importância de cada campo é orientativa, como no artigo: nenhum campo em falta impede a gravação. A completude e a pontuação sugerida são heurísticas do PurifyLog e não certificam conformidade EXPERT.

## Recomendações do artigo

| Recomendação (secção “Actions to Improve Protein Production Data Capture” e “Discussion”) | No PurifyLog (v0.3.0, com acréscimos da v0.4.0) |
| --- | --- |
| Hierarquia Critical / Highly enabling / Optional | Importância de cada campo por modelo S2, mostrada nos formulários e usada na completude. |
| Conjuntos separados mas harmonizados para expressão e purificação; quatro sistemas de expressão | Os quatro modelos S2; o sistema da expressão escolhe o modelo e os campos visíveis. Levedura, planta e outros usam o modelo E. coli (assinalado). |
| Definir e padronizar dados negativos para screen, scale-up e purificação, com limiares | Resultados negativos em todos os registos; campo Scale; **Outcome definitions** por fase com exemplos do artigo; exportadas com o depósito. |
| Expressões sem sucesso também são dados | Uma expressão sem purificação é um registo EXPERT e entra na exportação. |
| Resina, condições de buffer e formato estruturado de buffers | Notação S2 com construtor; P1/P8/P11 a partir das operações (técnica e coluna); P2 do buffer do passo 1. |
| Caracterização a jusante (pureza, estado oligomérico, estabilidade, função) | Q1–Q4, estado oligomérico, agregação, Tm e método, e campos de função (extra ao S2). |
| Pontuação de completude (O2) | Pontuação sugerida e campo O2 introduzido pelo utilizador; só este é exportado. |
| Complexos: identificador comum; nova tentativa → novo ID, duplicando componentes | CX1–CX3 na expressão de cada componente; uma linha por componente. |
| Proteger informação confidencial | Alvo confidencial → anonimização na exportação; opção de anonimizar tudo. |
| Folhas de cálculo para intercâmbio; no futuro JSON/API | Exportação no formato S2 (.xlsx), JSON e API HTTP local. v0.4.0: conjunto de dados para ML com dicionário de dados, manifesto e RO-Crate. |
| Dados reutilizáveis para ML, combináveis entre laboratórios | v0.4.0: IDs persistentes em todos os registos; contribuidores identificados pelo ORCID iD; T3/T4/T6 validados (NCBI Taxonomy, UniProt, PDB) e ligados; estirpes e linhas celulares com NCBI Taxonomy e Cellosaurus. |
| Verificar materiais biológicos (vetor/inserto) | Campo Sequence verified; comparação automática da tradução de C1 com C2. |
| Dados históricos | Importação JSON e edição de metadados em Excel. |

Não implementado: identificadores químicos normalizados (p. ex. CAS ou ChEBI) para componentes de buffer, que o artigo prevê para versões futuras; envio direto para BioStudies (o ficheiro exportado é preparado para depósito manual); interpretação automática de ficheiros de plasmídeo (GenBank) — C6 guarda apenas a referência.

## Diferenças e ambiguidades no próprio S2

- Unidades de rendimento: no separador E. coli, P7 pede mg por litro de cultura, mas P10 e P13 dizem “mg/L protein purified per g of cells”. Mamífero: “per g of cells or L of media if secreted”. Cell-free: “mg/ml … from cell free lysate”. O PurifyLog calcula mg/L de cultura (ou mg/mL de reação em cell-free) e aceita valores manuais.
- Importância variável entre separadores: T4 (Optional/highly enabling em E. coli; Optional nos outros), E10 (Highly enabling em E. coli; Optional em inseto e mamífero), Q4 (Optional em mamífero). A aplicação usa a importância do separador do registo.
- “Optional/ highly enabling” (T4) é contado como highly enabling na pontuação sugerida.
- O artigo escreve `GLY 5% (w/v)`; o S2 escreve `GLY, 5% (w/v)`. Ambas são aceites; exporta-se a do S2.
- E8 (“Growth time”) é mapeado para o tempo de expressão após indução.

## Campos S2 e onde são registados

| ID | Campo S2 | E. coli | Inseto | Mamífero | Cell-free | Onde no PurifyLog |
| --- | --- | --- | --- | --- | --- | --- |
| T1 | Protein name  (designed construct) | Critical | Critical | Critical | Critical | Construct: target name, boundaries and tag |
| T2 | Gene name (HGNC) | Highly Enabling | Highly Enabling | Highly Enabling | Highly Enabling | Construct → EXPERT details → Gene name (HGNC) |
| T3 | Gene species (NCBI) | Optional | Optional | Optional | Optional | Construct: source organism |
| T4 | UniProt ID | Optional/ highly enabling | Optional | Optional | Optional/ highly enabling | Construct → EXPERT details → UniProt accession |
| T5 | Predicted protein localisation | Highly Enabling | Highly Enabling | Highly Enabling | Highly Enabling | Construct → EXPERT details → Predicted protein localisation |
| T6 | PDB iD | Highly Enabling | Highly Enabling | Highly Enabling | Highly Enabling | Construct → EXPERT details → PDB ID(s) |
| T7 | PTMs | Highly Enabling | Highly Enabling | Highly Enabling | Highly Enabling | Construct → EXPERT details → Post-translational modifications |
| CX1 | Complex ID | Mandatory for complexes | Mandatory for complexes | Mandatory for complexes | Mandatory for complexes | Expression → EXPERT details → Complex attempt ID |
| CX2 | Complex name | Mandatory for complexes | Mandatory for complexes | Mandatory for complexes | Mandatory for complexes | Expression → EXPERT details → Complex name |
| CX3 | Complex formation method | Highly Enabling for Complexes | Highly Enabling for Complexes | Highly Enabling for Complexes | Highly Enabling for Complexes | Expression → EXPERT details → Complex formation method |
| C1 | DNA sequence of coding region including Tag sequences and stop codon | Critical | Critical | Critical | Critical | Construct → EXPERT details → Coding DNA incl. tags and stop codon |
| C2 | Amino acid sequence including Tag sequences | Critical | Critical | Critical | Critical | Construct: expressed sequence + 'represents full expressed' |
| C3 | Nucleotide sequence transcript | Highly Enabling | Highly Enabling | Highly Enabling | Highly Enabling | Construct → EXPERT details → Transcript nucleotide sequence |
| C4 | Vector name | Highly Enabling | Highly Enabling | Highly Enabling | Highly Enabling | Construct: vector backbone |
| C5 | Vector sequence | Critical | Critical | Critical | – | Construct → EXPERT details → Full expression vector sequence |
| C6 | Annotated sequence | Optional | Optional | Optional | – | Construct → EXPERT details → Annotated sequence file (GenBank or equivalent) |
| E1 | Host strain or cell line | Critical | Critical | Critical | – | Expression: host |
| E2 | Culture medium name or source | Critical | Critical | Critical | – | Expression: medium and composition |
| E3 | Culture volume | Critical | Critical | Critical | – | Expression: culture volume |
| E4 | Culture conditions - temperature post-induction | Critical | Critical | Critical | – | Expression: temperature |
| E5 | Culture conditions-additives | Optional | Optional | Optional | – | Expression → EXPERT details → Additives, co-factors or chaperones |
| E6 | Culture conditions - rpm | Critical | Critical | Critical | – | Expression → EXPERT details → Shaking |
| E7 | Culture conditions - type of growth container | Highly Enabling | Highly Enabling | Highly Enabling | – | Expression → EXPERT details → Growth container (type and volume) |
| E8 | Growth time | Highly Enabling | Highly Enabling | Highly Enabling | – | Expression → EXPERT details → Expression / reaction time |
| E9 | Pellet weight | Highly Enabling | Highly Enabling | Highly Enabling | – | Expression: pellet tube masses |
| E10 | Lysis method | Highly Enabling | Optional | Optional | – | Expression → EXPERT details → Lysis method |
| E11 | Lysis buffer | Highly Enabling | Highly Enabling | Highly Enabling | – | Expression → EXPERT details → Lysis buffer |
| E12 | Total expression determination method | Highly Enabling | Highly Enabling | Highly Enabling | – | Expression → EXPERT details → Expression / solubility assay |
| E13 | Total expression - is the protein expressed and soluble? | Highly Enabling | Highly Enabling | Highly Enabling | – | Expression → EXPERT details → Soluble expression level |
| EB1 | Culture conditions - temperature pre-induction | Critical | – | – | – | Expression → EXPERT details → Temperature before induction |
| EB2 | OD600 at induction | Highly Enabling | – | – | – | Expression → EXPERT details → OD600 at induction |
| EB3 | Culture conditions -  induction method | Highly Enabling | – | – | – | Expression: induction / inducer |
| P1 | First-step purification method | Critical | Critical | Critical | Critical | Purification: add the first chromatography / separation operation |
| P2 | First-step purification buffer | Highly Enabling | Highly Enabling | Highly Enabling | Highly Enabling | Purification: buffer of the first purification step |
| P3 | First-step purification binary outcome determination method | Highly Enabling | Highly Enabling | Highly Enabling | Highly Enabling | Purification → EXPERT details → How 'purified' was decided |
| P4 | First-step binary purification outcome - purified or not? | Critical | Critical | Critical | Critical | Purification → EXPERT details → Purified? |
| P5 | First-step purification protein is at right size? | Highly Enabling | Highly Enabling | Highly Enabling | Highly Enabling | Purification → EXPERT details → Protein at the expected size? |
| P6 | First-step purification yield determination method | Highly Enabling | Highly Enabling | Highly Enabling | Highly Enabling | Purification → EXPERT details → Yield determination method (step 1) |
| P7 | First-step purification yield | Critical | Critical | Critical | Critical | Purification: step 1 yield (or output mass of step 1) |
| P8 | Second-step purification method | Highly Enabling | Highly Enabling | Highly Enabling | Highly Enabling | Purification: second purification operation |
| P9 | Second-step purification yield determination method | Highly Enabling | Highly Enabling | Highly Enabling | Highly Enabling | Purification → EXPERT details → Yield determination method (step 2) |
| P10 | Second-step purification yield | Highly Enabling | Highly Enabling | Highly Enabling | Highly Enabling | Purification: step 2 yield (or output mass of step 2) |
| P11 | Third-step purification method | Optional | Optional | Optional | Optional | Purification: third purification operation |
| P12 | Third-step purification yield determination method | Highly Enabling | Highly Enabling | Highly Enabling | Highly Enabling | Purification → EXPERT details → Yield determination method (step 3) |
| P13 | Third-step purification yield | Optional | Optional | Optional | Optional | Purification: step 3 yield (or output mass of step 3) |
| P14 | Tag removal step | Optional | Optional | Optional | Optional | Purification → EXPERT details → Tag removal step |
| P15 | Final protein buffer | Highly Enabling | Highly Enabling | Highly Enabling | Highly Enabling | Purification → EXPERT details → Final protein buffer |
| Q1 | Final batch - purity | Highly Enabling | Highly Enabling | Highly Enabling | Highly Enabling | Final pool: purity, method and step |
| Q2 | Final batch - aggregation status | Highly Enabling | Highly Enabling | Highly Enabling | Highly Enabling | Pool → EXPERT details → Aggregation status |
| Q3 | Final batch - stability / thermal unfolding | Optional | Optional | Optional | Optional | Pool → EXPERT details → Thermal unfolding Tm |
| Q4 | Final batch - identity and-or size verified by mass-spec | Highly Enabling | Highly Enabling | Optional | Highly Enabling | Pool → EXPERT details → Identity / size confirmed by mass spec? |
| O1 | Other comments | Optional | Optional | Optional | Optional | Notes on any record |
| O2 | Data record completeness score | Highly Enabling | Highly Enabling | Highly Enabling | Highly Enabling | Expression → EXPERT details → EXPERT completeness score (1–10) |
| EI1 | Culture conditions transfection method | – | Highly Enabling | – | – | Expression → EXPERT details → Transfection method |
| EI2 | Virus generation | – | Optional | – | – | Expression → EXPERT details → Virus generation |
| EI3 | Culture conditions - infection method | – | Optional | – | – | Expression → EXPERT details → Multiplicity of infection (MOI) |
| EI4 | Cell density at infection or transfection | – | Optional | – | – | Expression → EXPERT details → Cell density at transfection / infection |
| EM1 | Culture conditions - transfection method | – | – | Highly Enabling | – | Expression → EXPERT details → Transfection method |
| EM2 | Virus generation (if BacMam) | – | – | Optional | – | Expression → EXPERT details → Virus generation |
| EM3 | Culture conditions - BacMam transduction method | – | – | Optional | – | Expression → EXPERT details → Multiplicity of infection (MOI) |
| EM4 | Stable cell line generation | – | – | Highly Enabling | – | Expression → EXPERT details → Stable cell line generation |
| EM5 | Cell density at transfection or infection | – | – | Optional | – | Expression → EXPERT details → Cell density at transfection / infection |
| CFC1 | Construct template type | – | – | – | Highly enabling | Expression → EXPERT details → Template type and amount |
| CFL1 | Host strain/Cell line used for preparation of the cell-free lysate | – | – | – | Critical | Expression: host (lysate source) |
| CFL2 | Manufacturer of the cell-free lysate | – | – | – | Highly enabling | Expression → EXPERT details → Lysate source |
| CFL3 | Lysis method used in the preparation of the cell-free lysate | – | – | – | Highly enabling | Expression → EXPERT details → Lysate preparation method |
| CFL4 | Buffer composition | – | – | – | Critical | Expression → EXPERT details → Lysate buffer |
| CFE1 | Type of reaction used | – | – | – | Critical | Expression → EXPERT details → Reaction type |
| CFE2 | Energy substrates | – | – | – | Highly enabling | Expression → EXPERT details → Energy substrates |
| CFE3 | Nucleotides | – | – | – | Highly enabling | Expression → EXPERT details → Nucleotides |
| CFE4 | Magnesium | – | – | – | Highly enabling | Expression → EXPERT details → Magnesium (type, concentration) |
| CFE5 | Potassium | – | – | – | Highly enabling | Expression → EXPERT details → Potassium (type, concentration) |
| CFE6 | Amino acids | – | – | – | Highly enabling | Expression → EXPERT details → Amino acids |
| CFE7 | Isotope labeling | – | – | – | Highly enabling | Expression → EXPERT details → Isotope labelling |
| CFE8 | Chaperones | – | – | – | Highly enabling | Expression → EXPERT details → Chaperones |
| CFE9 | Disulfide isomerases | – | – | – | Highly enabling | Expression → EXPERT details → Disulfide isomerases |
| CFE10 | Additional supplements | – | – | – | Highly enabling | Expression → EXPERT details → Additional supplements |
| CFE11 | Reaction volume | – | – | – | Critical | Expression → EXPERT details → Reaction volume |
| CFE12 | Reaction temperature | – | – | – | Critical | Expression: temperature |
| CFE13 | Reaction time | – | – | – | Critical | Expression → EXPERT details → Expression / reaction time |
| CFE14 | Redox system | – | – | – | Critical | Expression → EXPERT details → Redox system |
| CFE15 | Stabilizer | – | – | – | Critical | Expression → EXPERT details → Stabiliser |
