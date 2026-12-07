# Base de dados e caderno eletrónico (ELN): onde vivem os dados

O PurifyLog é uma **base de dados estruturada** com uma interface de introdução e consulta. Desde a v0.5.4 escreve também **relatórios da experiência** congelados (ver abaixo), que podem servir de registo do trabalho. **Não é um caderno eletrónico de laboratório (ELN) validado**: se um relatório conta como registo oficial é uma decisão da sua instituição.

## As duas camadas

| | Base de dados (PurifyLog) | Caderno eletrónico (ELN) |
| --- | --- | --- |
| Função | Guardar os dados uma vez, com estrutura e relações: constructo → expressão → purificação → pool → tubo; equipamento; metadados EXPERT. | Apresentar e fixar um registo do trabalho: o que foi feito, por quem, quando e porquê, numa forma legível e assinável. |
| Onde vivem os dados | `data/purifylog.sqlite` e `data/imports/` (ficheiros UNICORN originais), no seu computador ou na pasta indicada por `PURIFYLOG_DATA_DIR`. | No sistema ELN (servidor institucional ou serviço do fornecedor), segundo as regras desse sistema. |
| Os dados mudam? | Sim. Os registos são editáveis; as edições ficam no histórico de alterações, mas o valor atual é o que conta. | Uma entrada assinada fica fixa. As correções são novas entradas ligadas à original. |
| Para que serve | Pesquisar, calcular rendimentos, comparar condições, exportar para EXPERT/ML, gerir inventário. | Prova do trabalho: propriedade intelectual, integridade científica, auditorias, requisitos regulamentares. |

O ELN é uma forma de **visualizar e fixar** dados. Os mesmos dados podem aparecer num ELN, numa exportação EXPERT ou num relatório, mas a fonte é uma só: a base de dados. Por isso, o PurifyLog deve ser a fonte dos valores e o ELN deve **referir** os registos do PurifyLog (pelo ID, por exemplo `DEMO001-E002-PUR01`) ou incluir uma exportação, em vez de os copiar à mão.

## Considerações legais de um ELN

Um ELN usado como registo oficial precisa normalmente de cumprir requisitos que **não dependem do formato dos dados**, mas do processo e do sistema:

- **Autoria atribuível:** cada entrada pertence a uma pessoa autenticada (login individual), não a um nome escrito num campo.
- **Data e hora fiáveis:** carimbos temporais que o utilizador não pode alterar.
- **Assinatura e testemunho:** assinatura eletrónica do autor e, quando exigido, de uma testemunha ou revisor (relevante para provas de invenção).
- **Imutabilidade e trilho de auditoria:** depois de assinada, a entrada não pode ser alterada sem deixar rasto; o trilho de auditoria não pode ser editado nem desligado.
- **Retenção e legibilidade:** conservação durante o período exigido (por instituição, financiador ou regulador) num formato que continue legível.
- **Controlo de acessos e cópias de segurança validadas.**

Referências frequentes, consoante o contexto: princípios ALCOA+ de integridade de dados; FDA 21 CFR Part 11 (registos e assinaturas eletrónicos, EUA); EU GMP Anexo 11 (sistemas informatizados); princípios OCDE de Boas Práticas de Laboratório e o respetivo documento sobre sistemas informatizados; regras de propriedade intelectual e de integridade científica da sua instituição. Os requisitos aplicáveis dependem do seu trabalho: confirme com o gabinete de qualidade, de propriedade intelectual ou jurídico da instituição. Este documento não é aconselhamento jurídico.

## Relatório da experiência (v0.5.4)

Quando uma purificação termina, **Conclude & write report** (na página da purificação) escreve o relatório a partir dos registos, sem escrever nada outra vez: constructo, expressão, cada passo pela ordem (com os cromatogramas e os ficheiros dos aparelhos), pools e tubos, rendimento, qualidade e campos EXPERT, com um resumo em texto corrido no estilo de uma secção de métodos.

- **Pré-visualização** antes de congelar; nada fica gravado sem a confirmação.
- **Congelado:** o texto do relatório e os dados de onde foi escrito ficam guardados com impressões digitais SHA-256. A base de dados recusa alterar ou apagar uma versão congelada, mesmo que o registo de purificação seja apagado depois.
- **Versões:** alterar os registos não muda o relatório; a página da purificação mostra que os registos mudaram e permite escrever a versão seguinte, com o motivo. Cada versão aponta para a impressão digital da anterior. Mudar tubos de sítio ou o estado de um pool não conta como alteração da experiência.
- **Verificação:** em cada abertura, o PurifyLog recalcula as impressões digitais; uma alteração feita fora do PurifyLog aparece como **Altered**.
- **Imprimir / guardar como PDF** a partir da página do relatório, e **Download HTML**. A impressão digital aparece no fim: uma cópia com a mesma impressão digital é o mesmo relatório.
- **Autor:** num só computador, a pessoa escolhida no canto superior direito (atribuição, não autenticação). No servidor partilhado, a conta com sessão iniciada; uma segunda pessoa pode **rever** o relatório (contra-assinatura), e a revisão também não pode ser mudada.
- Os relatórios vão nos backups completos e na exportação/importação JSON, e continuam válidos depois de importados noutra base.

**Limites, ditos com clareza.** As impressões digitais detetam alterações; não provam quem as fez. Quem tem acesso ao ficheiro da base e conhece o formato pode reescrever um relatório e recalcular tudo. A verificação independente é uma cópia guardada fora do PurifyLog (o PDF no ELN, num e-mail, num repositório) cuja impressão digital tem de coincidir. O PurifyLog não foi validado para 21 CFR Part 11, Anexo 11 ou BPL, e não usa uma autoridade de carimbo temporal.

## Plano e execução (v0.6.0)

Um ELN costuma ter o plano da experiência antes do trabalho e o registo do que foi feito depois. No PurifyLog, **Plan a purification** grava o plano (a partir de um protocolo do laboratório ou exploratório) e o painel **Plan** compara-o com o que foi registado: resultados em falta, valores diferentes do planeado e o motivo escrito por quem fez. O plano é editável como os outros registos (com histórico). Desde a v0.6.1, a versão do protocolo que um plano segue fica fixa (não muda, impressão digital SHA-256), e o relatório congelado diz que protocolo e versão foram seguidos e o que mudou em relação ao plano, com o motivo.

## O que o PurifyLog oferece e o que não oferece

| Requisito | Edição Individual (um computador) | Servidor partilhado (Lab Manager, Organisation) |
| --- | --- | --- |
| Autoria autenticada | **Não.** Cada alteração e cada relatório ficam atribuídos à pessoa escolhida como “quem está a trabalhar” (ORCID iD). Qualquer pessoa ao computador pode escolher qualquer nome. | **Sim.** Conta individual com palavra-passe (guardada como *hash* scrypt) ou “Sign in with ORCID”. |
| Carimbos temporais fiáveis | **Não.** Relógio do computador. | Relógio do servidor, que os utilizadores não controlam; não é uma autoridade de carimbo temporal. |
| Assinatura / testemunho | **Parcial.** Relatório congelado com o nome do autor (atribuição). | Relatório congelado pela conta do autor e revisão por uma segunda pessoa, que não pode ser o autor. |
| Registos fixos após assinatura | **Os relatórios, sim:** a base recusa alterar ou apagar uma versão; as correções são versões novas com motivo. Os registos de trabalho continuam editáveis (com histórico). | Igual. |
| Deteção de alterações | Impressões digitais SHA-256 encadeadas, verificadas em cada abertura. | Igual. |
| Trilho de auditoria | **Parcial.** Gatilhos SQLite guardam momento, ação, pessoa e estado anterior/posterior das tabelas principais, mas quem tem acesso ao ficheiro pode alterá-lo. | Igual, com as entradas e saídas das contas registadas; o ficheiro fica no servidor, só ao alcance de quem o administra. |
| Integridade de backups | **Parcial.** O backup completo inclui SHA-256 de cada ficheiro; prova que os bytes não mudaram, não quem os criou. | Igual; cópia diária também para uma segunda pasta (`backup_copy_dir`). |
| Controlo de acessos | Só aceita ligações do próprio computador (localhost); o acesso ao ficheiro depende das permissões do sistema operativo. | Papéis admin, member e read-only; HTTPS. |
| Validação regulamentar | **Não.** | **Não.** |
| Retenção | Responsabilidade do utilizador (backups). | Responsabilidade de quem administra o servidor. |

Conclusão: use o PurifyLog como base de dados de trabalho e de análise e, quando a experiência terminar, congele o relatório. Guarde o PDF no ELN ou caderno da sua instituição, ou mantenha-o como o seu registo se não tiver ELN, conforme as regras que se aplicam ao seu trabalho.

## Como usar os dois juntos

1. Registe os dados no PurifyLog (a fonte). Quando a purificação terminar, use **Conclude & write report** e guarde o PDF do relatório.
2. No ELN, crie a entrada da experiência e indique os IDs do PurifyLog (constructo, expressão, purificação, pools). O **Persistent ID** de cada registo (botão Copy na página de detalhe) não muda nem é reutilizado, por isso é a referência mais segura.
3. Anexe à entrada do ELN o PDF do relatório (com a impressão digital) e, quando precisar de um registo fixo de tudo, o backup completo do dia (`Backup & data → Download full backup`) ou a exportação relevante (EXPERT workbook, JSON). O SHA-256 do manifesto permite verificar mais tarde que o ficheiro anexado não mudou.
4. Se um valor mudar depois, corrija-o no PurifyLog (fica no histórico), escreva a versão seguinte do relatório com o motivo e junte-a ao ELN como nova entrada.

## Se quiser que o PurifyLog cumpra requisitos de ELN

Já existem: contas individuais e papéis no servidor partilhado, relatórios congelados com versões e revisão por uma segunda pessoa, deteção de alterações por impressões digitais. Faltaria ainda, no mínimo: carimbo temporal de uma autoridade externa (por exemplo RFC 3161) ou depósito das impressões digitais fora do servidor; trilho de auditoria só de acréscimo e protegido contra quem administra o ficheiro; assinatura eletrónica com o significado da assinatura (autor, revisor, aprovação) quando o regulamento o exige; validação do sistema segundo o regulamento aplicável. Antes disso, verifique se o ELN da sua instituição pode simplesmente receber o PDF do relatório.
