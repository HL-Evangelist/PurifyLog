# Gestão do laboratório — módulo da edição Lab Manager

Este módulo serve quem mantém o laboratório a funcionar: técnicos e gestores de laboratório. Ajuda a saber onde está cada tubo, a etiquetá-lo e a ter o equipamento em dia. Faz parte da edição **Lab Manager**. A edição **Organisation** pode incluí-lo, se a instituição quiser. A edição Individual não o tem.

Todas as edições usam o mesmo formato de base de dados. Uma base pode passar de uma edição para outra sem conversão, e o registo de manutenção vai junto nas exportações JSON.

## Etiquetas com código QR

**Onde:** Sample inventory → **Print labels** (os tubos filtrados), ou o botão **Labels** em cada caixa, constructo (stocks), expressão (pellets) e purificação (pools e alíquotas).

- O código QR guarda apenas o **ID persistente** do tubo, que nunca muda. O código do tubo, a proteína, a quantidade e a data vão impressos em texto, para que a etiqueta se leia sem leitor.
- As etiquetas abrem num separador novo, prontas a imprimir. Imprima a **100 % (tamanho real)**, sem “ajustar à página”.
- No máximo 1000 etiquetas de cada vez. Filtre o inventário antes de imprimir.

| Tamanho | Para quê |
| --- | --- |
| Folha A4, 65 etiquetas de 38,1 × 21,2 mm (Avery L7651 / J8651) | Qualquer impressora de escritório. **Skip labels already used** salta as etiquetas já usadas numa folha começada. |
| Impressora de etiquetas, 38 × 13 mm | Tubos de 1,5–2 mL e criotubos. Uma etiqueta por página. |
| Impressora de etiquetas, 50 × 25 mm | Caixas, sacos e tubos de 15–50 mL. |

**Que etiquetas comprar.** Para −80 °C e azoto líquido, use etiquetas próprias para congelação (*cryo* / *freezer-grade*), coladas antes de congelar. Etiquetas de papel comuns descolam-se.

**Leitores de códigos.** Funciona qualquer leitor 2D (QR) USB ou Bluetooth que se comporte como teclado, o modo habitual. O leitor “escreve” o ID e carrega em Enter. Leitores só de códigos de barras 1D não leem QR.

- Na pesquisa global (tecla `/`), ler uma etiqueta abre o tubo.
- Em **Scan into box**, cada leitura acrescenta o tubo à lista.

## Pôr tubos numa caixa (Scan into box)

**Onde:** Sample inventory → **Scan into box**, ou numa caixa aberta → **Scan into this box**. O botão também está no Dashboard.

1. Escreva o destino: local, unidade (congelador), compartimento, prateleira ou rack, caixa. A lista sugere os nomes já usados; use sempre a mesma grafia.
2. Escolha o formato da caixa: 9 × 9, 10 × 10, 8 × 12 ou sem posições (sacos, racks).
3. **First free position** é preenchida com o primeiro lugar livre dessa caixa. Mude-a para saltar lugares.
4. Leia as etiquetas, ou escreva o código de cada tubo e carregue em Enter. Cada tubo recebe a posição seguinte, linha a linha (A1, A2, …).
   - A lista avisa se uma posição já tem outro tubo e se a caixa ficou cheia.
   - Códigos desconhecidos ou repetidos são recusados logo.
5. **Save moves** grava tudo de uma vez: ou todos os tubos mudam de sítio, ou nenhum. Cada tubo guarda o lugar anterior no seu histórico.

## Caixas e mapa da caixa

**Onde:** Sample inventory → **Boxes**.

- A lista de caixas mostra quantos tubos tem cada uma e quantos lugares estão livres. Mostra também **clash** quando dois tubos estão registados no mesmo lugar.
- O mapa mostra a caixa como ela é. Carregue num tubo para o ver na lista.
- **Print map:** uma folha A4 horizontal com o código completo, a proteína e a quantidade em cada posição, para a porta do congelador.

## Lista de tubos (Excel)

**Download list** (Sample inventory) descarrega um livro com dois separadores:

- **Tubes:** um tubo por linha, ordenado por local, caixa e posição (B2 antes de B10), com a proteína, a quantidade, a data desde que está nesse sítio e o ID persistente.
- **Boxes:** o resumo de cada caixa, incluindo as posições com dois ou mais tubos.

Abre em Excel, LibreOffice, OpenOffice (via LibreOffice) e Google Sheets. Serve para inventários anuais e auditorias; a base continua a ser a fonte dos dados.

## Manutenção do equipamento

**Onde:** **Maintenance** (no menu). Os instrumentos e as colunas são os registados em Lab setup, à mão ou pelo livro Excel do inventário.

- O topo conta o equipamento em atraso, o que vence nos próximos 30 dias e o que está em reparação ou fora de serviço. O Dashboard mostra o mesmo número.
- **Log** numa linha, ou **Log maintenance** no topo, regista o que foi feito.

| O que foi feito | Quando usar | Efeito |
| --- | --- | --- |
| Service | Manutenção preventiva (visita anual do técnico do fabricante) | Atualiza **Last service** e, se indicar, **Next service** |
| Calibration | Verificado contra uma referência e ajustado (balanças, pipetas, medidores de pH, sondas) | Igual a Service |
| Performance check | Verificado sem ajustar (teste de eficiência de uma coluna, velocidade de uma centrífuga) | Igual a Service |
| Repair | Algo avariou e foi reparado | Igual a Service; use **Status after this = Active** quando voltar a funcionar |
| Cleaning | Limpeza ou desinfeção; numa coluna, CIP | Numa coluna atualiza **Last cleaned** |
| Safety inspection | Verificações obrigatórias (câmara de fluxo, autoclave) | Igual a Service |
| Other | Outra coisa | Só fica no registo |

- **Result** (Passed / Passed after adjustment / Failed) é para calibrações, verificações e inspeções.
- **Status after this** muda o estado do instrumento: Active, In repair, Out of service ou Retired.
- **Next due** é a data da próxima intervenção. Uma entrada mais antiga do que a última não faz recuar as datas do instrumento.
- Datas no futuro são recusadas: o registo é do que já foi feito. O que está planeado vai em **Next due**.
- Cada entrada guarda quem a registou. Uma entrada apagada por engano não desfaz as datas já copiadas para o instrumento; corrija-as em Lab setup, se for preciso.

## Verificação dos dados

Dois tubos registados na mesma posição da mesma caixa aparecem em **Data checks** como problema: um deles está noutro sítio. **Open** mostra os tubos no inventário, onde se podem mover. Nesta edição, Data checks mostra só estas verificações. A verificação científica dos registos (contradições, unidades trocadas) faz parte das edições Individual e Organisation.

## Num servidor partilhado

A edição Lab Manager corre como servidor partilhado com contas (ver `SHARED_SERVER.md`):

- Cada movimento, etiqueta impressa e entrada de manutenção fica com o nome de quem tinha a sessão iniciada.
- O papel **readonly** pode ver, procurar, imprimir etiquetas e descarregar a lista de tubos, mas não pode mover tubos nem registar manutenção.

## O que não faz (ainda)

- Não envia lembretes por email. Os prazos aparecem no Dashboard e na página Maintenance.
- Não gere stocks de consumíveis nem encomendas.
- Não lê códigos de barras 1D de fornecedores: as etiquetas são as do PurifyLog.

## Relatórios da experiência e revisão (v0.5.4)

Na página de cada purificação, **Conclude & write report** escreve e congela o relatório da experiência a partir dos registos (constructo, expressão, passos, cromatogramas, pools, tubos, rendimento). No servidor partilhado:

- O autor é a conta com sessão iniciada (aparece “signed in” no painel e “signed-in account” no relatório).
- Outra pessoa do laboratório, com papel member ou admin, pode **Review** o relatório: confirma que o leu e pode deixar uma nota. O autor não pode rever o próprio relatório, e a revisão não pode ser mudada depois.
- Contas read-only veem e abrem os relatórios, mas não os congelam nem os reveem.
- Os relatórios nunca são apagados: se a purificação for apagada, o relatório fica, e vai nos backups completos e na exportação JSON.

Limites e relação com um ELN: `docs/DATABASE_VS_ELN.md`.
