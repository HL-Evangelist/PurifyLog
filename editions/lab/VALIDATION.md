# Validação da entrega v0.6.1 (edição Lab Manager)

Data: 18 de outubro de 2026 (linhas marcadas com versões anteriores: verificadas nessas versões). Ambiente: Linux; Python 3.13 e 3.8; SQLite do sistema; Chromium (Playwright) para a interface.

| Verificação | Resultado |
| --- | --- |
| `python -m unittest discover -s tests -v` | 198 testes dentro do pacote montado: 191 passam, 7 são ignorados porque precisam do módulo de ciência (EXPERT), que esta edição não tem. Os testes dos módulos ausentes não vão no pacote. |
| Versões dos protocolos (v0.6.1) | Os mesmos testes da edição Individual (`tests/test_protocols.py`, incluindo a atualização de uma base da v0.6.0). No browser, com sessão iniciada, todas as páginas abrem sem erros. Nesta edição qualquer conta member pode escrever uma versão nova; a aprovação por um responsável ainda não existe. |
| Protocolos e planos (v0.6.0) | Os mesmos testes da edição Individual (`tests/test_protocols.py`), mais os do servidor partilhado: plano e protocolo com o nome da conta, conta read-only só vê e pré-visualiza (403 ao gravar), sem sessão 401. Nesta edição os resultados EXPERT não são sugeridos (a demo pede 19 resultados em vez de 24). No browser: a página Protocols abre sem erros com sessão iniciada, junto com as outras páginas. |
| Downloads com Python incluído (v0.5.6) | Como na edição Individual; os testes do pacote passam com o Python incluído (montado com o Python de Linux). Não testado em Windows nem Mac reais. |
| Computadores e browsers (v0.5.5) | Testes do pacote montado passam com Python 3.8 e 3.13; ver a mesma linha na validação da edição Individual. Não testado em Windows e macOS reais. |
| Relatórios e revisão (v0.5.4) | `tests/test_report_server.py`: o autor é a conta com sessão iniciada (um nome enviado noutro cabeçalho é ignorado); o autor não pode rever o próprio relatório; uma conta read-only pode pré-visualizar mas não congelar nem rever; a revisão é guardada uma vez e recusada à segunda; sem sessão, 401. No browser (Chromium), com o pacote montado: administrador criado, demo, relatório congelado no browser (painel com “signed in”, sem botão de revisão para o próprio autor); conta member criada, primeira entrada com troca de palavra-passe, revisão com nota; a página do relatório mostra autor, revisor, nota e impressão digital; sem erros JavaScript. |
| FPLC de qualquer marca (v0.5.3) | No browser (Chromium), com o pacote montado: primeiro administrador criado, demo carregada, todas as páginas abertas; um ficheiro CSV do ChromLab (NGC) e um TXT do BioLogic carregados num passo FPLC, traçados desenhados, gravado com o pico principal no resumo; sem erros JavaScript. Os testes de leitura dos ficheiros (`tests/test_chromatogram.py`) vão no pacote e passam. |
| Rotas de outras edições | O teste HTTP confirma que as rotas da ciência respondem 404 nesta edição (EXPERT, Excel de reporting, exportação para ML, pesquisa por sequência) e que a página não carrega o código da ciência. |
| Código QR | Estrutura verificada nos padrões de localização, informação de formato (nível M, BCH) e módulo escuro. Os códigos de correção de erros conferem com o exemplo do anexo I da norma ISO/IEC 18004. Códigos das versões 1 a 10 e das 8 máscaras lidos pelo OpenCV, incluindo IDs persistentes e texto com acentos. |
| Etiquetas | Folha A4 com etiquetas já usadas saltadas (contas por página certas); uma etiqueta por página nas impressoras de etiquetas, com a concentração das alíquotas. Nomes com `<` e `&` aparecem escapados. Formato desconhecido, tubos inexistentes e mais de 1000 etiquetas são recusados. Os formatos da interface são os do servidor, e todos têm ajuda. |
| Pôr tubos numa caixa | Vários tubos movidos numa só transação, com o lugar anterior no histórico e um só lugar atual por tubo. Um tubo inexistente, repetido ou sem destino faz falhar tudo, sem mover nenhum. |
| Lista de tubos | Ordenada por lugar (B2 antes de B10), com ID persistente em cada tubo e resumo das caixas. |
| Manutenção | Testado o efeito de cada intervenção no instrumento ou na coluna (ver as linhas seguintes). |
| Manutenção: datas e estado | Um serviço atualiza a última e a próxima data de serviço. Uma entrada mais antiga não faz recuar as datas. Uma limpeza não conta como serviço num instrumento, mas atualiza a última limpeza de uma coluna. **Status after** muda o estado. |
| Manutenção: o que é recusado | Intervenções sem instrumento ou coluna, de tipo desconhecido, com data no futuro ou mal escrita, ou com próxima data anterior. Também resultados e estados desconhecidos e instrumentos inexistentes. Nada fica gravado. |
| Manutenção: autoria e outras edições | Quem registou e quem alterou o instrumento ficam no histórico, com a pessoa da sessão. A exportação JSON e a importação numa base nova mantêm o registo, ligado a cada instrumento e coluna pelo ID persistente. As listas da interface coincidem com as do servidor, e todas as opções têm explicação. |
| Posições ocupadas | Dois tubos no mesmo lugar aparecem como problema em Data checks, um para cada tubo, com o nome do outro. |
| Contas e papéis | Os 12 testes do servidor partilhado passam: sessões, papéis, bloqueio, sessões expiradas, verificação de `Host` e `Origin`, ORCID com um servidor de teste, HTTPS e cópia diária também na segunda pasta. O papel readonly pode imprimir etiquetas e descarregar a lista de tubos, mas não pode mover tubos nem registar manutenção. |
| Atualização e folhas de cálculo | Uma base da v0.4.0 abre sem perder nem mudar nada. Os livros escritos e lidos pelo LibreOffice (`.xlsx` e `.ods`) importam sem diferenças. São os mesmos testes da edição Individual. |
| Interface no navegador | Percurso completo em modo servidor, sem erros JavaScript (ver as linhas seguintes). |
| Navegador: arranque e caixas | Criar o administrador. Primeiros passos próprios da edição. Menu sem EXPERT, com Maintenance e Data checks. Demo e os cinco indicadores do Dashboard. Vista Boxes, mapa da caixa e folha para imprimir. |
| Navegador: Scan into box | Três tubos lidos e postos em A1–A3; código desconhecido recusado com mensagem; o botão diz quantos movimentos vão ser gravados. Ajuda visível em todos os campos. |
| Navegador: etiquetas e lista | Etiquetas com 3 códigos QR num separador novo; lista de tubos em Excel. |
| Navegador: manutenção | Calibração registada, datas do instrumento atualizadas, entrada no registo com quem a fez. Apagar a entrada. Data no futuro recusada com explicação. |
| Navegador: verificações, ajuda e telemóvel | O conflito de posição aparece em Data checks e abre o inventário filtrado. A página Help tem as secções da edição e nenhuma de EXPERT. A 390 px de largura não há deslocamento horizontal. |
| Teclado e leitores de ecrã | Dashboard, Maintenance, inventário, Boxes e os três formulários novos sem controlos sem nome, sem elementos clicáveis fora do teclado e sem IDs repetidos. As linhas das caixas abrem com Enter. |

## Limites

- Não foram usados leitores de códigos nem impressoras de etiquetas reais. O leitor foi simulado escrevendo o código e carregando em Enter, que é o que um leitor em modo teclado faz. As medidas das etiquetas impressas não foram conferidas em papel.
- Os códigos QR foram lidos pelo OpenCV, não por telemóveis nem por leitores comerciais.
- Os lançadores Windows e macOS não foram executados nesses sistemas. A interface foi testada em Chromium; Firefox e Safari não.
- O ORCID real não foi testado, só um servidor que o imita: este ambiente não chega ao orcid.org.
- Sem lembretes por email: os prazos de manutenção só aparecem no PurifyLog.
- Os dados de teste são sintéticos.
