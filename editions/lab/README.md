# PurifyLog Lab Manager v0.6.1

Base de dados partilhada para quem mantém um laboratório de proteínas a funcionar: técnicos e gestores de laboratório. Diz onde está cada tubo, etiqueta-o com um código QR e mantém o equipamento em dia. Também regista o percurso de cada amostra: constructo, placa, expressão, purificação, pools e alíquotas.

Esta é a edição **Lab Manager**, a primeira versão. Há outras duas edições, em pacotes separados e com o mesmo formato de dados:

- **Individual:** para o investigador que regista as suas experiências com os metadados EXPERT.
- **Organisation:** para universidades e institutos com vários grupos.

> **Base de dados com relatórios congelados, não um caderno eletrónico (ELN) validado.** Os dados vivem em `data/purifylog.sqlite` (e os ficheiros de instrumentos em `data/imports/`). Cada alteração fica com o nome de quem tinha a sessão iniciada. Quando uma purificação termina, o relatório da experiência é escrito a partir dos registos e congelado pela conta do autor, e outra pessoa pode revê-lo (contra-assinatura); os relatórios não podem ser alterados nem apagados. Se contam como registo oficial é uma decisão da instituição. Ver `docs/DATABASE_VS_ELN.md` e `docs/LAB_MANAGEMENT.md`.

## O que tem esta edição

| Área | O que faz |
| --- | --- |
| Contas | Cada pessoa entra com a sua conta (ou com o ORCID). Papéis: admin, member e readonly. Ver `docs/SHARED_SERVER.md`. |
| Inventário de amostras | Tubos, pellets, placas e alíquotas com localização e histórico de movimentos. |
| Etiquetas QR | Etiquetas para folhas A4 ou impressoras de etiquetas. O código QR abre o tubo quando lido. |
| Scan into box | Lê as etiquetas com um leitor de códigos e põe os tubos numa caixa, posição a posição, de uma só vez. |
| Caixas | O mapa de cada caixa e a folha para a porta do congelador. Avisa quando dois tubos estão no mesmo lugar. |
| Lista de tubos | Livro Excel com cada tubo e o seu lugar, ordenado por caixa e posição. |
| Manutenção | Registo de serviços, calibrações, reparações e limpezas, com a próxima data. O equipamento em atraso aparece no Dashboard. |
| Lab setup | Instrumentos, centrífugas e rotores, colunas, estirpes, meios, químicos e listas, com importação e exportação em Excel. |
| Protocolos e planos | Biblioteca de protocolos (rascunho, estabelecido, retirado). **Plan a purification** mostra os passos, o que preparar, o equipamento com avisos de manutenção e os resultados a registar; o painel **Plan** mostra o que falta e o que mudou. Folha para a bancada. Versões fixas (com impressão digital): mudar um protocolo estabelecido ou já usado escreve a versão seguinte, com uma nota. |
| Registos | Constructos, expressões e purificações com linhagem completa. Úteis numa plataforma ou serviço de produção de proteínas. |
| Ajuda | Cada campo explica-se por baixo, cada lista tem **How to choose**, e a página **Help** reúne tudo. |

**Não inclui** a parte científica das outras edições: os detalhes e o depósito EXPERT, a pesquisa por sequência, a exportação para aprendizagem automática e a verificação científica dos registos. Uma base desta edição pode ser aberta pelas outras sem conversão.

## Instalar

Os downloads `_Windows` e `_macOS` trazem o Python dentro: não é preciso instalar nada. O download sem sufixo precisa de **Python 3.8 ou mais recente**. O programa usa só a biblioteca padrão do Python e não instala nada.

Há duas formas de o usar:

- **Num computador do laboratório.** Basta extrair o ZIP e arrancar. Só esse computador o abre (endereço `127.0.0.1`), mas cada pessoa entra com a sua conta.
- **Num servidor da rede do laboratório.** Copie `purifylog.conf.example` para `purifylog.conf`, defina `host = 0.0.0.0` e, de preferência, HTTPS. O guia completo está em `docs/SHARED_SERVER.md`.

| Sistema | Como iniciar |
| --- | --- |
| Windows | `START_PURIFYLOG_WINDOWS.bat` |
| macOS | Duplo clique em `START_PURIFYLOG_MAC.command` (da primeira vez, botão direito > Abrir) |
| Linux | `sh START_PURIFYLOG_MAC_LINUX.sh` |
| Qualquer sistema | `python launch.py --diagnose`, depois `python launch.py` |

## Primeiros passos

1. **Crie o administrador.** No próprio computador, abra o endereço mostrado no terminal (normalmente `http://127.0.0.1:8765/`). Em alternativa, use `python app.py --create-admin`.
2. **Crie as contas da equipa.** Acrescente cada pessoa em **People** (com o ORCID iD) e crie-lhe uma conta com uma palavra-passe temporária. Cada pessoa troca-a no primeiro acesso.
3. **Registe o equipamento e os congeladores.** Em **Lab setup → Download workbook**, preencha o livro em Excel, LibreOffice ou Google Sheets (instrumentos, colunas, datas de serviço) e importe-o.
4. **Etiquete e arrume.** Em **Sample inventory**, use **Print labels** e depois **Scan into box**.
5. **Registe a manutenção.** Em **Maintenance**, use **Log** em cada intervenção, com a data seguinte.
6. **Faça cópias.** Descarregue regularmente um backup completo em **Backup & data** e guarde-o fora do servidor.

Para experimentar, **Load demo data** (no Dashboard de uma base vazia; só para administradores) carrega registos sintéticos com caixas, tubos e equipamento com manutenção marcada.

## Organização do ecrã

| Secção | Para quê |
| --- | --- |
| Dashboard | Tubos e caixas, equipamento a precisar de atenção, trabalho recente. |
| Sample inventory | Vista **Tubes** (lista com filtro, etiquetas, lista Excel) e vista **Boxes** (mapas das caixas). |
| Constructs, Plates, Expression, Purification | O percurso de cada amostra, com botões **Labels** para os tubos de cada registo. |
| People | Pessoas (ORCID iD) e, para administradores, as contas. |
| Lab setup | Equipamento e listas, com Excel. |
| Maintenance | Prazos de manutenção e o registo de intervenções. |
| Data checks | Tubos registados na mesma posição de uma caixa. |
| Backup & data | Backups e exportações. |
| Help | Primeiros passos, como escolher, referência de todos os campos e glossário. |

Atalhos de teclado:

- `/` procura qualquer código, ID persistente ou proteína (um leitor de códigos também serve).
- `Esc` fecha um formulário.
- `Ctrl+Enter` grava.

## Folhas de cálculo

O livro do inventário e a lista de tubos abrem em Microsoft Excel, LibreOffice e Google Sheets.

- A importação aceita `.xlsx` e `.ods`. O `.ods` serve para Apache OpenOffice, que não grava `.xlsx`.
- Fórmulas e macros são recusadas: importa-se o valor, não a fórmula.

## Cópias de segurança

- **Automáticas:** uma cópia por dia, também enquanto o servidor corre semanas seguidas, e outra antes de cada atualização. Ficam em `data/snapshots/`. Opcionalmente, guarda-se uma segunda cópia noutra pasta (`backup_copy_dir`).
- **Completas:** em **Backup & data**, só para administradores. Contêm a base inteira, incluindo as contas; as palavras-passe ficam guardadas apenas como *hash*.
- **Restaurar:** `python restore_backup.py backup.zip --destination data`, numa pasta nova.

## Documentação

| Ficheiro | Assunto |
| --- | --- |
| `docs/LAB_MANAGEMENT.md` | Etiquetas, leitores de códigos, caixas, lista de tubos e manutenção, em detalhe |
| `docs/SHARED_SERVER.md` | Instalação num servidor, contas, papéis, ORCID, HTTPS |
| `docs/DATA_AND_BACKUPS.md` | Onde ficam os dados, cópias e restauro |
| `docs/DATABASE_VS_ELN.md` | O que o PurifyLog é e não é |
| `docs/ARCHITECTURE.md` | Como está construído, edições e módulos |
| `VALIDATION.md` | O que foi testado nesta versão |
| `CHANGELOG.md` | Alterações por versão |

## Limites

- Os prazos de manutenção aparecem no Dashboard e na página Maintenance; não há lembretes por email.
- Não gere consumíveis nem encomendas.
- A base é SQLite, que chega para um laboratório num servidor.
- Testado em Chromium; Firefox, Safari, Windows e macOS não foram testados nesta versão (ver `VALIDATION.md`).
