# Hub iPad

Painel local de monitoramento para abrir no Safari do iPad. O servidor Python coleta dados do computador e, quando configuradas, cotas e resumos de serviços. O iPad conversa somente com o computador na rede local.

## Requisitos

- Windows com Python 3.9 ou superior. Python 3.13 foi usado no desenvolvimento.
- Rede local compartilhada pelo computador e iPad.
- Para as integrações, tokens pessoais com permissões apenas de leitura.

## Ligar e desligar sem terminal

1. Instale o [Python para Windows](https://www.python.org/downloads/windows/) 3.9 ou superior.
2. Execute **Criar atalhos.bat** uma vez. Ele cria **Hub iPad** e **Hub iPad - Desligar** na Área de Trabalho.
3. Abra **Hub iPad** e clique em **Ligar**. Se faltarem componentes, aceite a instalação com um clique e acompanhe o progresso na janela aberta.
4. No iPad, abra a Câmera, aponte para o QR e abra o endereço no Safari. Os dois aparelhos precisam estar na mesma rede local.
5. Use **Desligar** no painel ou o atalho **Hub iPad - Desligar**, que mostra uma confirmação ao terminar.

Fechar o painel mantém o serviço em segundo plano. Reabrir mostra seu estado atual. Dois painéis podem controlar o mesmo serviço; a trava impede serviços duplicados. **Gerar novo QR** pede confirmação e invalida os acessos anteriores.

Para fixar o Hub na barra de tarefas: clique com o botão direito no atalho **Hub iPad** da Área de Trabalho, escolha **Mostrar mais opções** e **Fixar na barra de tarefas**. Também pode arrastar o atalho até a barra, se essa opção estiver disponível no seu Windows. O atalho abre diretamente `pythonw.exe`, sem terminal, com o ícone **h** do Hub. O painel e os atalhos compartilham a identidade `Hub.iPad.Painel` para agrupar a janela no ícone fixado.

Se já tinha atalhos antigos, execute **Criar atalhos.bat** novamente: ele substitui os dois atalhos pelos novos. Desafixe o antigo ícone antes de fixar o novo. Se o Windows não permitir gravar a identidade do atalho, o script avisa e ainda cria os atalhos; nesse caso, o agrupamento pode ficar separado.

Marque **Ligar junto com o Windows** para iniciar o serviço ao entrar na sua conta, sem abrir o painel. Desmarque para remover a inicialização automática. Se mover ou apagar a pasta do programa, remova essa opção antes e recrie os atalhos na nova pasta.

O serviço fica ligado sem limite de inatividade por padrão. Opcionalmente, defina a variável de ambiente `HUB_OCIOSO_MIN` antes de iniciá-lo: `0` desativa o desligamento automático, `30` desliga após 30 minutos sem cliente. Essa opção vale para o novo serviço; o launcher antigo mantém seu comportamento.

O link **Abrir pasta de dados** leva a `%APPDATA%\hub-ipad`. Ali ficam `hub.pid` (identidade do processo), `hub.porta`, a trava e `hub.log`. O log contém eventos curtos, sem tokens nem respostas das integrações; gira ao atingir 1 MB e mantém dois arquivos anteriores. Se o serviço falhar ao iniciar, consulte esse log. Se a porta estiver ocupada, o Hub procura a próxima livre.

Também é possível abrir diretamente os BATs nesta pasta, sem criar atalhos. Eles usam Windows Script Host (`wscript`) para abrir o Python oculto, sem PowerShell no caminho de ligar ou desligar. O Windows pode mostrar brevemente o console do próprio BAT; use os atalhos para abrir sem console desde o primeiro processo. A criação de atalhos e a inicialização automática não exigem administrador.

## Modo antigo com janela

Abra um terminal nesta pasta e rode:

```powershell
python -m pip install -r requirements.txt
python -m hub.launcher
```

Também é possível iniciar pelo `ligar-hub.bat`. Uma janela mostra o QR code e o endereço local. Escaneie o QR com a câmera do iPad e abra no Safari. Fechar a janela ou usar **Desligar** encerra o servidor. Sem atividade do iPad por 30 minutos, o launcher encerra sozinho. Se a porta padrão estiver ocupada, escolhe outra porta livre.

O launcher inicia sem consultar a classificação de rede do Windows nem exibir avisos sobre ela. O acesso pelo iPad depende de o computador ter um endereço IP local e de a rede permitir comunicação entre os dispositivos. Se o Firewall do Windows perguntar, permita o acesso conforme a política da rede usada.

## Modo de demonstração

```powershell
python -m hub.launcher --demo
```

O modo demonstração preenche o contrato da API com dados inventados e não consulta tokens nem serviços externos.

## Tokens e projetos

Os segredos ficam fora do repositório, em `%APPDATA%\hub-ipad\segredos.env`. Crie a pasta e o arquivo localmente, em UTF-8, e restrinja a leitura e escrita ao seu usuário do Windows. Nunca cole tokens em issues, commits ou exemplos públicos.

Exemplo com valores fictícios:

```dotenv
HUB_GITHUB_TOKEN=COLOQUE_SEU_TOKEN_LOCAL
HUB_RENDER_TOKEN=COLOQUE_SEU_TOKEN_LOCAL
HUB_RENDER_OWNER_ID=ID_DO_WORKSPACE
HUB_VERCEL_TOKEN=COLOQUE_SEU_TOKEN_LOCAL
HUB_VERCEL_TEAM_ID=ID_DA_EQUIPE_SE_O_PROJETO_FOR_DE_EQUIPE
HUB_SUPABASE_TOKEN=COLOQUE_SEU_TOKEN_LOCAL
HUB_SUPABASE_PROJECTS=REF_DO_PROJETO_1,REF_DO_PROJETO_2
HUB_FOCO_ARQUIVO=CAMINHO_LOCAL_DO_ARQUIVO_MARKDOWN
```

As variáveis de ambiente com esses mesmos nomes substituem os valores do arquivo. Sem token, cada integração mostra `sem_dados`. Uma credencial inválida ou sem permissão retorna erro curto, sem incluir token.

Permissões mínimas sugeridas:

- GitHub: token fine-grained somente leitura, com Metadata read, Pull requests read, Actions read e Commit statuses read nos repositórios que deseja acompanhar. O Hub lista repositórios próprios com `affiliation=owner`, pagina e mantém a lista em cache por cinco minutos. A seleção de até 30 repositórios é salva fora do repositório, em `%APPDATA%\hub-ipad\preferencias.json`; sem seleção explícita, os cinco com push mais recente aparecem. PRs abertos dos selecionados são consultados em um lote GraphQL. O CI vem da execução mais recente de workflow do Actions na branch padrão e do status combinado do commit, sem consultar check-runs.
- Render: leitura de serviços e deploys. Para abrir logs, habilite leitura de logs e informe `HUB_RENDER_OWNER_ID`.
- Vercel: acesso de leitura a deployments. Para recursos de equipe, informe `HUB_VERCEL_TEAM_ID`.
- Supabase: Project read, Advisors read, Migrations read, Backups read e Analytics logs read para métricas. Os endpoints usados são somente GET.

Os adaptadores consultam APIs remotas apenas enquanto uma sessão QR está ativa. Resumos atualizam a cada 60 segundos; detalhes são consultados ao abrir e mantidos em cache por 30 segundos. Chamadas 429 recebem tentativas com recuo. GitHub usa ETag quando a API fornece o cabeçalho.

A API de gestão do Supabase pode não oferecer CPU, memória e conexões no mesmo formato para todos os planos. O Hub preenche esses valores apenas quando as métricas correspondentes existem; caso contrário, devolve `null`. O endpoint de métricas é `/v1/projects/{ref}/analytics/endpoints/metrics` da Management API ([referência oficial](https://supabase.com/docs/reference/api/v1-scrape-project-metrics)). A saúde usa `/health?services=auth,db,realtime,rest,storage` ([referência](https://supabase.com/docs/reference/api/v1-get-services-health)); avisos usam `/advisors/security` ([referência](https://supabase.com/docs/reference/api/v1-get-security-advisors)); migrations e backups usam os respectivos endpoints documentados. Não usamos o endpoint Prometheus do domínio do projeto, que exige `service_role`. O antigo `/analytics/endpoints/logs.all` foi removido; a rota atual para consultas de logs é `/analytics/endpoints/logs` ([referência](https://supabase.com/docs/reference/api/v1-get-project-logs)), com SQL/LQL e intervalo de tempo. O adaptador não consulta logs nesta versão. O endpoint `/config/disk/util` não consta no [OpenAPI atual](https://api.supabase.com/api/v1-json), então o disco retorna `null`.

Com `HUB_DIAGNOSTICO=1`, o Hub acrescenta uma linha por chamada de adaptador em `%APPDATA%\hub-ipad\diagnostico.log`. O arquivo registra horário, adaptador, endpoint em formato de template, status HTTP ou classe de exceção e duração. Não registra corpo, cabeçalhos, tokens, nomes de projetos, serviços ou repositórios. O diagnóstico fica desligado por padrão.

Se uma subchamada falhar, o detalhe mantém as outras seções; a seção afetada retorna `null` e um campo `<secao>_erro: true`. O estado geral do detalhe só é `erro` quando todas as seções falham. Os resumos de Render e Vercel mostram tempo relativo desde o deploy mais recente.

`HUB_SUPABASE_PROJECTS` aceita várias refs separadas por vírgula. O cartão resume todos os projetos configurados e adota o status mais grave. O detalhe aceita `GET /api/detalhe/servico/supabase?projeto=<ref>`; sem `projeto`, abre o primeiro da lista. A resposta inclui `projeto_ref` e `projetos_disponiveis`, com nomes obtidos da API do Supabase.

## Cotas e privacidade

Claude Code pode gravar os percentuais e horários de reset enviados à statusline no arquivo `~/.claude/hub-rate-limits.json`. Para instalar o script, configure o comando da statusline do Claude Code para executar `python` com `hub/statusline/hub_statusline.py`, usando o caminho local da cópia do Hub. Se houver uma statusline anterior, passe o caminho de um arquivo existente com `--anterior`; o script lê somente esse arquivo e não executa comandos nem consulta variáveis de ambiente. O Hub persiste somente os limites, não o JSON de sessão.

O comando oficial do Codex fornece as cotas; eventos locais em `~/.codex/sessions` são usados como alternativa e o Hub não grava nem exibe prompts ou conteúdo de sessão.

O foco semanal é entregue sempre que `HUB_FOCO_ARQUIVO` aponta para um arquivo legível; sem arquivo configurado ou legível, o estado é `sem_dados`. Logs de Render e Vercel começam ocultos e só são entregues quando a privacidade de logs é habilitada. As mensagens são mascaradas antes de sair do computador. O servidor mantém a sessão e a preferência de logs apenas em memória.

O bloco `foco.valor` contém `titulo`, `semana` e `secoes`. Cada seção tem `titulo` e `itens`; cada item tem `texto` e `subitens`. O leitor do Markdown ignora citações, remove a formatação e links do Obsidian, limita a resposta a 40 textos de até 300 caracteres e devolve `sem_dados` quando o arquivo não pode ser lido.

## API local

- `GET /api/estado`: métricas, cotas, foco e resumo dos serviços.
- `GET /api/detalhe/cota/{claude|codex|antigravity|outras}` e `GET /api/detalhe/servico/{github|render|vercel|supabase}`: detalhes sob demanda; para Supabase, use `?projeto=<ref>` para escolher o projeto.
- `GET/PUT /api/layout`: lê ou salva a ordem e visibilidade dos blocos em `%APPDATA%\hub-ipad\layout.json`.
- `GET/PUT /api/privacidade`: controla somente a revelação de logs na sessão atual.
- `GET /api/github/repositorios` e `PUT /api/github/selecao`: lista todos os repositórios próprios visíveis ao token e salva a seleção de acompanhamento.

A primeira visita precisa do token temporário do QR, que vira um cookie de sessão. As rotas recusam clientes que não estejam em endereços locais. O servidor não executa ações nos serviços conectados.

## Testes

```powershell
python -m pytest -q
```

As respostas de serviços nos testes são fixtures inventadas. Os testes não fazem chamadas externas.

## Sessão do QR e rede local

O token permanece na URL do QR para permitir abrir o Hub pela Tela de Início do iPad. O risco aceito é que ele fique visível no QR e no histórico do navegador do iPad do dono; use o Hub em uma rede que permita comunicação local entre o computador e o iPad. Gerar um novo QR invalida o token anterior e todas as sessões ativas. Cada sessão expira em 30 dias e o servidor mantém no máximo 50 sessões simultâneas.

## Consulta local de cotas

Claude Code, Codex e Antigravity são consultados pelos comandos oficiais em subprocessos locais, sem shell, com tempo limite e atualização em segundo plano. Claude Code e Codex atualizam no máximo a cada 5 minutos; Antigravity, a cada 10 minutos. Se o comando não estiver disponível ou falhar, a cota aparece como `sem_dados`; statusline do Claude e eventos locais do Codex continuam como alternativa quando existem dados recentes. A saída dos comandos nunca fica em log.

- Claude Code: consulta `get_usage` via stream JSON e mantém statusline local como alternativa.
- Codex: consulta `account/rateLimits/read` pelo `codex app-server --stdio`; eventos de sessão são somente alternativa local.
- Antigravity: executa `agy -p /usage --output-format json`.

`GET /api/estado` devolve `cotas.valor.provedores` e `cotas.valor.outras.total`. Os detalhes seguem os grupos de limites dos provedores; `/api/detalhe/cota/outras` lista os grupos adicionais, prefixados pelo provedor.
