# Dados e backups — v0.4.1

`data/purifylog.sqlite` é a base de referência. `data/imports/` contém os ficheiros instrumentais originais, identificados por SHA-256. Preserve ambos. Se definir `PURIFYLOG_DATA_DIR`, ambos passam a ficar nessa pasta.

| Comando | Conteúdo e finalidade |
| --- | --- |
| Backup all data | ZIP com snapshot SQLite consistente, ficheiros brutos e manifesto com hashes. Conserva todo o histórico registado. |
| SQLite only | Snapshot consistente da base, sem ficheiros instrumentais. |
| Export JSON | Dados, metadados, definições de resultado, pessoas, perfil do laboratório e IDs persistentes para intercâmbio, incluindo os últimos 500 eventos de auditoria. Não contém ficheiros brutos nem garante reconstituição de todo o histórico. |
| Metadata XLSX | Metadados editáveis (folha Reporting) e folhas de referência; não substitui a base. |
| EXPERT workbook | Livro no formato S2 para depósito; alvos confidenciais anonimizados; contribuidores com ORCID iD e IDs persistentes. Não é reimportável. |
| ML dataset | ZIP com tabelas organizadas, FASTA, dicionário de dados, manifesto SHA-256 e RO-Crate; anonimização configurável. Não é reimportável. Ver `IDENTIFIERS_AND_ML.md`. |
| Lab inventory workbook | Pessoas, equipamento e listas de referência; editável e reimportável (célula vazia mantém o valor). |
| Export CSV | Metadados em UTF-8 com BOM; texto potencialmente interpretado como fórmula é neutralizado. |

O snapshot usa a API de backup SQLite, preservando transações confirmadas mesmo em modo WAL. Não copie apenas o ficheiro SQLite enquanto a aplicação estiver aberta: alterações recentes podem estar no WAL. Use os comandos da aplicação ou, com ela encerrada, preserve a pasta de dados completa.

Ficheiros instrumentais são tratados como imutáveis pela aplicação. Não os edite durante o backup. O manifesto verifica integridade dos bytes, não identidade, autoria ou validade científica.

## Cópias de segurança automáticas (v0.4.1)

O PurifyLog guarda cópias consistentes da base em `snapshots/`, dentro da pasta de dados:

- **Antes de qualquer atualização**: quando uma versão nova abre pela primeira vez uma base de uma versão anterior, copia-a antes de a alterar (`before-upgrade-from-v0.4.0_….sqlite`). Estas cópias não são apagadas. Se a cópia falhar (por exemplo, disco cheio), a atualização não é feita e nada é alterado.
- **Diárias**: ao iniciar, se a última cópia diária tiver mais de 20 horas e a base tiver registos (`auto_….sqlite`). Ficam as 10 mais recentes. `PURIFYLOG_AUTO_SNAPSHOTS=0` desliga-as.

As cópias protegem contra erros (um registo apagado por engano) e atualizações falhadas, não contra a perda do disco ou do computador: continue a descarregar o **backup completo** e a guardá-lo noutro sítio. O Dashboard avisa quando não há backup completo descarregado há mais de 14 dias; a página Backup & data mostra a data do último e a lista de cópias.

Para voltar a uma cópia, encerre a aplicação e restaure-a numa pasta nova (os ficheiros UNICORN são copiados da pasta `imports` ao lado de `snapshots`, ou da indicada com `--imports`):

```bash
python restore_backup.py data/snapshots/auto_20261012T091500000000Z.sqlite --destination data_restored
```

## Restaurar e migrar

Encerre a aplicação antes de mudar a pasta de dados. Restaure para uma pasta nova ou vazia:

```bash
python restore_backup.py PurifyLog_full_backup.zip --destination data_restored
```

O restaurador verifica integridade SQLite, relações, hashes presentes no manifesto e hashes dos ficheiros referidos pela base. Os caminhos de ficheiros instrumentais são adaptados à nova localização, incluindo backups com caminhos Windows. Backups v0.1.1, v0.2.0 e v0.3.0 são aceites; os v0.1.1 podem não ter os hashes adicionais do manifesto. Ao abrir uma base antiga, a v0.4.0 acrescenta as tabelas `people`, `app_settings`, `session_actor` e `retired_ids`, a coluna `uid` (ID persistente, atribuído aos registos existentes sem criar entradas no histórico), `ncbi_taxonomy_id` e `cellosaurus_id` nas estirpes e `actor_person_id` no histórico; a v0.3.0 acrescentou `outcome_definitions`, as datas de manutenção e `genotype`. Nenhum dado existente é alterado.

Escolha depois a pasta restaurada. Windows (Command Prompt):

```bat
set "PURIFYLOG_DATA_DIR=C:\Dados\PurifyLog\data_restored"
python launch.py
```

macOS / Linux:

```bash
PURIFYLOG_DATA_DIR=/caminho/data_restored python3 launch.py
```

Pode restaurar diretamente na pasta `data` de uma cópia nova do programa. O restauro não substitui uma pasta com conteúdo. O pacote não contém uma base experimental; a pasta de dados é criada quando iniciar a aplicação ou restaurar um backup.

## Histórico

Alterações depois da atualização são registadas para constructos, expressões, purificações, operações, pools, placas, amostras físicas, metadados de reporting, pessoas, instrumentos e colunas. São guardados momento, ação, pessoa atribuída (desde a v0.4.0) e estados anterior/posterior. A pessoa é a escolhida na interface como “quem está a trabalhar”: atribuição declarada, sem autenticação. O histórico não cobre automaticamente todas as tabelas auxiliares e não é uma auditoria regulamentar imutável: quem tem acesso ao ficheiro SQLite pode alterá-lo. Para registos com valor legal use o ELN da instituição; ver `DATABASE_VS_ELN.md`.

Importação JSON transfere dados científicos, metadados, pessoas, perfil do laboratório e registo de manutenção do equipamento, mantém os IDs persistentes e adapta os números internos; não reconstitui o histórico antigo (nem, por isso, quem criou cada registo). Para preservar história completa e ficheiros brutos, restaure um backup completo.
