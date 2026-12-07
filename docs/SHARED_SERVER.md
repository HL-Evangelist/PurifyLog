# Servidor partilhado — edições Lab Manager e Organisation

Nestas edições várias pessoas usam a mesma base ao mesmo tempo, cada uma com a sua conta. Cada alteração fica com o nome de quem tinha a sessão iniciada (no histórico e nas exportações). A edição Individual não tem este módulo: corre só no computador da pessoa.

## Em resumo

1. Instale num computador ou servidor que fique ligado (Python 3.8 ou mais recente).
2. Copie `purifylog.conf.example` para `purifylog.conf` e ajuste (ver abaixo).
3. Arranque: `python app.py` (ou os lançadores `START_…`).
4. No próprio servidor, abra o endereço mostrado e crie o primeiro administrador. Em alternativa, use `python app.py --create-admin`.
5. O administrador acrescenta as pessoas (People) e cria-lhes contas, com uma palavra-passe temporária que cada pessoa troca no primeiro acesso.

## Configuração (`purifylog.conf`)

| Opção | Para quê |
| --- | --- |
| `mode` | `server`: todos iniciam sessão (por omissão nestas edições). `local`: um só computador, sem sessões, como a edição Individual. |
| `host` | `127.0.0.1` só aceita este computador. `0.0.0.0` aceita os outros computadores da rede. |
| `port` | Porta (8765 por omissão). |
| `public_url` | Endereço exato que as pessoas escrevem no browser, por exemplo `https://purifylog.lab.exemplo.pt`. É necessário para o login com ORCID e institucional, e recomendado sempre que o servidor é partilhado. |
| `allowed_hosts` | Outros nomes pelos quais o servidor é acedido. Os restantes são recusados, o que protege contra *DNS rebinding*. |
| `tls_cert`, `tls_key` | HTTPS feito pelo próprio PurifyLog (ficheiros PEM). Deixe vazio se houver um proxy HTTPS à frente (nginx, Caddy, IIS). |
| `session_hours` | Duração de uma sessão sem atividade (12 h por omissão). |
| `min_password_length`, `max_failed_logins`, `lockout_minutes` | Regras das palavras-passe e bloqueio temporário após tentativas erradas. |
| `backup_copy_dir` | Segunda pasta para a cópia diária, por exemplo uma partilha de rede. |

Os segredos (`client_secret`) também podem ser dados por variáveis de ambiente (`PURIFYLOG_ORCID_CLIENT_SECRET`, `PURIFYLOG_OIDC_CLIENT_SECRET`) em vez de ficarem no ficheiro.

## Contas e papéis

| Papel | Pode |
| --- | --- |
| admin | Tudo, incluindo contas, perfil do laboratório, importações JSON, dados de demonstração e backups completos. Mantenha dois administradores. |
| member | Criar, editar e apagar registos. É o papel habitual. |
| readonly | Ver e exportar, sem alterar nada (colaboradores, estudantes em formação). |

- Cada conta pertence a uma pessoa da página People, identificada pelo ORCID iD (ou pelo perfil Google Scholar).
- As contas criadas pelo administrador têm uma palavra-passe temporária: até a pessoa escolher a sua, só pode consultar.
- Desativar uma conta termina todas as sessões dessa pessoa. Os registos que criou continuam com o nome dela.
- Após várias palavras-passe erradas a conta fica bloqueada durante algum tempo. Um administrador pode desbloqueá-la mais cedo.
- Entradas, falhas e saídas ficam registadas (`auth_events`).

## Iniciar sessão com ORCID

1. Registe um cliente da API pública do ORCID (gratuito) em <https://orcid.org/developer-tools>, com o *redirect URI* `<public_url>/auth/orcid/callback`.
2. Preencha `[orcid] client_id` e `client_secret` e defina `public_url`. Use HTTPS: o ORCID só aceita endereços HTTPS em produção.
3. A pessoa só entra se o seu ORCID iD pertencer a alguém com uma conta ativa. O login com ORCID não cria contas sozinho.

Para testar, use `base_url = https://sandbox.orcid.org` com um cliente da sandbox.

## HTTPS

Num servidor partilhado pela rede, use HTTPS. As palavras-passe e as sessões não devem circular sem cifra. Há duas formas:

- **Certificado no PurifyLog:** `tls_cert` e `tls_key` com o certificado emitido pela instituição.
- **Proxy à frente:** nginx, Caddy ou IIS tratam do HTTPS e passam os pedidos ao PurifyLog em `127.0.0.1:8765`. Neste caso, `public_url` deve ter o endereço HTTPS.

Ao arrancar partilhado pela rede sem HTTPS, o PurifyLog mostra um aviso.

## Cópias de segurança

- Uma cópia automática por dia, também enquanto o servidor corre semanas seguidas (`data/snapshots/`, as últimas 10). Opcionalmente, uma segunda cópia em `backup_copy_dir`.
- Cópia antes de cada atualização.
- Backups completos em **Backup & data**, só para administradores. Contêm a base inteira, incluindo as contas: as palavras-passe ficam guardadas apenas como *hash* scrypt, nunca em claro.

## O que não faz (ainda)

- Não tem assinaturas eletrónicas nem registos imutáveis. Continua a ser uma base de dados, não um ELN com valor legal (ver `DATABASE_VS_ELN.md`).
- Não envia emails: palavras-passe esquecidas são repostas pelo administrador.
- A base é SQLite, que chega para um laboratório ou departamento num servidor. Instalações muito grandes deverão passar a PostgreSQL numa versão futura.
