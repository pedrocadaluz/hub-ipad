# Relatório de QA Visual e Compatibilidade - Hub iPad

Data: 26/11/2026
Autor: Prisma (Front-end e Design)
Ambiente de teste: Resolução nativa de viewport CSS 1024 x 768 px (iPad mini 4 / iPadOS 15.8)

---

## 1. Resumo Executivo

A interface do Hub iPad foi construída com fidelidade visual à imagem-alvo (`referencia/interface-alvo.png`), respeitando a paleta de cores escura quente (`#14110F` fundo, `#1E1A17` painéis, `#2C2622` bordas, `#E8833A` acento), medidas e proporções sem gerar rolagem vertical em 1024x768.

Todos os 8 glances interativos (3 provedores de IA + Outras Cotas + 4 serviços) foram implementados conforme o padrão unificado de overlay flutuante centralizado (~84% x 88%), escurecendo o dashboard de fundo e aplicando leve redução de escala (efeito Zen Browser), com um único botão circular (X) externo no canto superior direito e fechamento por toque/clique no fundo ou pela tecla Esc.

---

## 2. Checklist de Compatibilidade - Safari 15.6 (iPadOS 15.8)

| Requisito | Status | Verificação |
|---|---|---|
| Sem seletores `:has()` | Conforme | Validação em todos os arquivos CSS |
| Sem Container Queries (`@container`) | Conforme | Layout baseado em CSS Grid e Flexbox com unidades fixas e relativas suportadas |
| Sem unidades `dvh`, `lvh`, `svh` | Conforme | Utilizado `100vh` e limites explícitos de 1024x768 px |
| Sem método `Array.at()` | Conforme | Utilizada indexação clássica `[i]` ou `[length - 1]` |
| Sem top-level `await` | Conforme | Todo código assíncrono envelopado em funções `async` |
| Fontes locais OFL | Conforme | Inter e IBM Plex Mono em formato WOFF2 carregadas de `web/fonts/` |
| Algarismos tabulares | Conforme | `font-feature-settings: "tnum"` e `font-variant-numeric: tabular-nums` aplicados |
| SVG puro sem dependências | Conforme | Todos os anéis, sparklines e logos desenhados em SVG puro inline |
| PWA e WebApp iOS | Conforme | Meta tags `apple-mobile-web-app-*`, `viewport-fit=cover` e `theme-color #14110F` |
| Ícone da Tela de Início | Conforme | `apple-touch-icon` 180x180 em PNG com o "h" em branco quente sobre `#14110F` |
| Bloqueio de zoom e arrasto | Conforme | `user-select: none`, `touch-action: manipulation` e `overscroll-behavior: none` |
| Tratamento 401 (Sessão expirada) | Conforme | Overlay escuro discreto orientando a reescanear o QR code no PC |

---

## 3. Verificação por Componente e Telas

### Tela Principal (Dashboard)
- **Cabeçalho:** Marca `hub` em minúsculo negrito, ponto verde com rótulo `PC LIGADO` (muda discretamente para `RECONECTANDO` em falha de rede), e botão `EDITAR LAYOUT` com ícone de lápis.
- **Faixa do Computador (PC):**
  - CPU: anel fino com percentual central, valor numérico mono de 26px e sparkline com histórico dos últimos 60 segundos.
  - Memória: anel com percentual e fração tabular `9,8 / 16 GB`.
  - Internet: taxas de download `↓ 18,4 Mb/s` e upload `↑ 2,1 Mb/s` com barras finas proporcionais e sparkline de atividade.
  - Disco e Bateria: cartão dividido por linha fina; disco com barra e percentual; bateria com ícone de raio (*bolt*) para recarga e percentual grande (suporta valor nulo exibindo "sem bateria").
- **Faixa do Meio:**
  - Cotas de IA: linhas de Claude Code, Codex e Antigravity com logos reais recortados com fundo transparente (96x96 e 192x192), barras de progresso contínuas na cor do provedor, percentuais e setas `›`. Linha discreta `OUTRAS COTAS`.
  - Foco da Semana: cartão compacto exibindo o título `FOCO DA SEMANA`, o texto da semana atual (ex: `09/11 a 15/11`) e seta `›`. Sem cadeado, sem etiqueta e sem botão de ocultar. Tocar no cartão abre o glance completo. As proporções da faixa do meio foram harmonizadas na grade de 4 colunas (Cotas ocupando 3 colunas e Foco ocupando 1 coluna).
- **Faixa de Serviços:**
  - 4 cartões com proporções idênticas: GitHub, Render, Supabase e Vercel, com logos reais e SVG, pontos de status e resumo em caixa alta pequena.

### Modo Edição de Layout (F7)
- Ao clicar em `EDITAR LAYOUT`, o botão se transforma em `CONCLUIR` e exibe o botão auxiliar `RESTAURAR PADRÃO`.
- Os blocos recebem borda tracejada em laranja acento e barra superior com alças de reordenação (`‹` e `›`) e botão de visibilidade (`VISÍVEL` / `OCULTO`).
- Blocos marcados como ocultos ficam esmaecidos no modo de edição e somem na visualização normal.
- As preferências são salvas via `PUT /api/layout` e guardadas em `localStorage`.

### Glances Interativos (F5 e Ajustes)
1. **Claude Code (Max):** seções "Limites do plano" e "Fable" com barras segmentadas de 40 divisões arredondadas (2% sessão, 47% semanal, 5% Fable) e prazos de reinício formatados.
2. **Codex (Plus):** limites com barras segmentadas verdes (0% sessão em 5 horas, 0% semanal em 7 dias).
3. **Antigravity:** grupos "Modelos Gemini" e "Modelos Claude e GPT" com barras em tom azul-ardósia.
4. **Outras Cotas:** lista com GPT, Gemini, Fable e Outras com barras e percentuais.
5. **GitHub (com seletor de repositórios):**
   - Modo padrão: tabela com repositórios selecionados, branch, último push, PRs e status de CI, além do card lateral de PRs abertos.
   - Cabeçalho da tabela com botão `SELECIONAR REPOSITÓRIOS`.
   - Ao tocar, o cartão da esquerda troca instantaneamente para o seletor:
     - Campo de busca em tempo real com placeholder `Buscar repositório por nome...`.
     - Botões rápidos `Selecionar todos` e `Limpar`.
     - Contador tabular `N de M selecionados`.
     - Alerta discreto em âmbar ao atingir o limite de 30 repositórios.
     - Lista com rolagem vertical suave contendo checkboxes grandes (alvo de toque touch-friendly), nome completo, ícone de cadeado e tag `PRIVADO` para repositórios privados, e data relativa do último push.
     - Botão `Concluir` com fundo contrastante para salvar a escolha via `PUT /api/github/selecao` (com persistência em preferências/localStorage) e atualizar a tabela e a lista de PRs.
     - Botão `Cancelar` para descartar edições não confirmadas.
6. **Render:** lista de serviços no ar à esquerda com logo real; atividade recente à direita com timeline de deploys e terminal de logs com máscara de dados sensíveis e botão para revelar.
7. **Vercel:** histórico de deploys recentes à esquerda com tags de status (`PRONTO`, `CONSTRUINDO`, `ERRO`) e terminal de log de build em fonte mono à direita.
8. **Supabase (com suporte a múltiplos projetos):** faixa de abas pequenas (chips) abaixo do cabeçalho quando houver mais de um projeto (ex: `projeto-principal` e `projeto-dev`), permitindo alternância instantânea de projeto via `GET /api/detalhe/servico/supabase?projeto=<ref>`; faixa de 4 tiles de status (saudável/aviso, computação NANO/MICRO, migração truncada, backup), linha de métricas de recursos, grade de 5 serviços (Postgres, Edge Functions, Auth, Storage, Realtime) com contadores e mini-gráficos, e card inferior de avisos de segurança. Sem abas quando houver apenas um projeto.
9. **Foco da Semana:** cabeçalho com ícone de alvo/bullseye, título `FOCO DA SEMANA` e semana atual como subtítulo; seções em caixas individuais com títulos em caixa alta pequena (`secoes[].titulo`), itens numerados destacados e subitens recuados em tom secundário com borda vertical; suporte a rolagem interna suave e deep link direto por `?glance=foco`.

---

## 4. Apontamentos sobre o Backend da Forja (Modo Demo)

Durante a integração em F6 com o servidor local (`python -m hub.launcher --demo`), foram catalogadas as seguintes pendências para acompanhamento da Forja:

1. **Rota raiz com 401 mesmo autenticado:** Em `hub/server.py`, a verificação de `parsed.path == '/' and not query` retorna `401 Unauthorized` de forma estática antes de checar se o cookie `hub_sessao` já estava presente nos cabeçalhos.
2. **Caracteres de acentuação corrompidos:** Em `hub/server.py`, strings estáticas como `'Janela de sess?o'` e `'Falha ao consultar o servi?o.'` contêm pontos de interrogação no lugar de caracteres acentuados.
3. **Resumo de serviços no `demo_estado()`:** O arquivo `hub/demo.py` retorna os quatro serviços com status `sem_dados` e resumo `'SEM DADOS'` por padrão. O front-end exibiu o estado corretamente, e possui fallback enriquecido em `web/demo/estado.json` para demonstração visual completa.
4. **Logs privados e listas vazias em Vercel e Render no demo do backend:** Em `hub/demo.py`, `deploys` de Vercel e `logs` de Render retornam vazios/nulos por padrão. O front-end possui dados complementares em `web/demo/`.

---

## 5. Correções de Revisão de Código e Segurança (Revisão 2 - Prumo)

Em 26/11/2026, foram aplicadas as correções de front-end apontadas pela revisão de código do Prumo:

1. **[CRÍTICO] Eliminação de XSS com interpolação via `innerHTML`:**
   - Todos os arquivos de visualização de dados (`glance-github.js`, `glance-render.js`, `glance-vercel.js`, `glance-supabase.js` e `main.js`) foram refatorados para construir nós via `document.createElement` e atribuir dados textuais estritamente via `.textContent`.
   - Nomes de repositórios, mensagens de commit, títulos de pull requests, mensagens de build/deploy e logs são tratados exclusivamente como strings puras, eliminando qualquer superfície de injeção de HTML.
2. **[IMPORTANTE] Modo Demo estrito via `?demo=1`:**
   - O front-end em `api.js` agora só recorre aos fixtures de `web/demo/` se a URL contiver explicitamente o parâmetro `?demo=1`.
   - Em chamadas à API real sem o parâmetro demo, qualquer falha de rede/servidor altera o status do cabeçalho para `RECONECTANDO` e status 401 exibe a tela de `Sessão expirada`, sem fallback silencioso para dados demo.
3. **[IMPORTANTE] Remoção de `localStorage` com nomes de repositórios:**
   - Em `api.js`, foi removida toda gravação ou leitura de nomes de repositórios (públicos ou privados) em `localStorage`. A seleção de repositórios persiste exclusivamente via API do backend (`/api/github/selecao`).
4. **[IMPORTANTE] Logs privados e botão de revelação em Render e Vercel:**
   - Em `glance-render.js` e `glance-vercel.js`, quando a propriedade `logs` for nula ou privada, é exibido o card de segurança com ícone de cadeado e botão `Revelar logs` chamando `PUT /api/privacidade {"logs":true}`. Logs fictícios foram completamente removidos; apenas logs reais retornados pela API são renderizados.
5. **[IMPORTANTE] Acessibilidade e Focus Trap nos Glances:**
   - Em `glance.js`, foram adicionados os atributos `role="dialog"`, `aria-modal="true"` e `aria-labelledby="glance-dialog-title"`.
   - Implementado aprisionamento de foco (*focus trap*) cíclico para navegação via Tab e Shift+Tab dentro do diálogo ativo. Ao fechar com Esc ou pelo botão (X), o foco é devolvido ao elemento acionador do dashboard.
6. **[MENOR] Ajuste do token de trilha de barras:**
   - Em `tokens.css`, o valor de `--track-bar` foi ajustado de `#38322D` para `#403934` conforme a especificação.
7. **Ajustes de UI / Feedback do Pedro:**
   - Cartão `FOCO DA SEMANA`: anel de foco padrão do navegador removido com `outline: none`, adicionado feedback sutil de toque ao pressionar, e harmonizada a hierarquia visual com título no topo, semana abaixo do título e seta no canto alinhada verticalmente.
   - Proporção da faixa do meio: grade de `.row-middle` ajustada de `3fr 1fr` para `1.35fr 1fr`, tornando o bloco de cotas mais compacto e o foco mais equilibrado, eliminando espaços vazios.

---

## 6. Correções de Integração Real 3 - Supabase Resiliente

Em 26/11/2026, foram aplicadas as correções da seção PRISMA do brief de integração real 3:

1. **Tolerância a `null` em qualquer seção e métricas:**
   - No glance do Supabase (`glance-supabase.js`), métricas numéricas ausentes em recursos (CPU, RAM, disco e conexões) e nos tiles de status exibem discretamente `n/d`.
   - Quando uma seção inteira vier `null` (como `recursos: null`, `servicos: null`, um serviço específico `edge_functions: null` ou `avisos_seguranca: null`), o cartão é renderizado com indicação discreta de `indisponível`, mantendo a integridade visual sem quebras ou telas em branco.
2. **Tratamento de `estado: "erro"` com mensagem curta:**
   - Quando a API devolver `estado: "erro"` com `mensagem`, o glance é aberto exibindo a mensagem curta de forma amigável e limpa (`supabase-error-card`), sem expor detalhes técnicos ou pilha de execução.
   - `api.js` foi aprimorado para capturar erros estruturados da API mesmo em respostas com código HTTP de erro.
3. **Caso parcial e testes em demo:**
   - O arquivo `web/demo/supabase.json` foi atualizado com o projeto `projeto-dev` contendo dados parciais (`avisos_seguranca: null`, `edge_functions: null` e métricas nulas em recursos).
   - Testes automatizados com Selenium headless validaram a alternância de projetos, o caso parcial, a mensagem de erro estruturada e o caso com todas as seções nulas, com screenshots anexadas em `docs/screenshots/`.

---

## 7. Correções 4 - iPad Real (F-A a F-G)

Em 26/11/2026, foram implementadas as correções de front-end das seções F-A a F-G com base nos dados reais do iPad:

1. **F-A. Barra de status do iPad:**
   - Troca de `apple-mobile-web-app-status-bar-style` de `black-translucent` para `black` em `web/index.html`, garantindo que o conteúdo da página comece abaixo da barra de status nativa do iPadOS.
   - Aplicação de `padding: env(safe-area-inset-top, 0px) 4px 0 4px` e `min-height: calc(30px + env(safe-area-inset-top, 0px))` na `.dashboard-header` em `web/css/base.css`, evitando qualquer sobreposição com o relógio e a bateria do iPad.

2. **F-B. Ocupação de 100% da altura e grade de linhas sem rolagem:**
   - Definição de `height: 100%`, `min-height: 100%` e `min-height: -webkit-fill-available` em `html`, `body` e `#app`.
   - Conversão do `#dashboard-root` para CSS Grid com template `grid-template-rows: auto auto 1fr auto`, permitindo que a faixa do meio (`.row-middle`) absorva o espaço vertical excedente (`1fr`) tanto em 1024x768 quanto em 1024x704 (com barra de status).
   - Validação com Selenium CDP comprovando altura visível exata sem nenhuma rolagem vertical (`scrollH == innerH`).

3. **F-C. Cotas de IA com o novo contrato e glances segmentados:**
   - Linhas do dashboard exibindo Claude Code (Sessão), Codex (Sessão) e Antigravity (Sessão, Gemini) com percentual real de consumo.
   - Tratamento para `estado: "sem_dados"` ou `pct: null`, exibindo discretamente "indisponível" com barra vazia (0%).
   - Linha `OUTRAS COTAS` abrindo glance via `GET /api/detalhe/cota/outras`, com mensagem "Sem outras cotas" quando não houver itens.
   - Glances por provedor com barras segmentadas (~40 segmentos), paleta de cores específicas (Claude terracota, Codex verde, Antigravity azul-ardósia e Outras em tom neutro) e textos de reinício em pt-BR ("Redefine em 4 horas", "Redefine amanhã" e `null` formatado como "Redefinindo agora").
   - Fixtures em `web/demo/` (`claude.json`, `codex.json`, `antigravity.json`, `outras.json` e `estado.json`) alinhadas ao contrato real.

4. **F-D. Foco da semana com nova estrutura e resiliência:**
   - Suporte ao formato `foco.valor = {titulo, semana, secoes:[{titulo, itens:[{texto, subitens[]}]}]}` e tolerância à dupla embalagem.
   - No glance, renderização com seções individuais, itens numerados, subitens recuados e rolagem vertical suave.
   - Caso `estado: "sem_dados"` ou sem itens exibe mensagem curta "Sem dados de foco para esta semana." tanto no cartão quanto no glance.

5. **F-E. Internet com escala dinâmica e sparklines duplos:**
   - Escala das barras calculada dinamicamente com base no maior valor observado nos últimos 60 pontos (`hist_down`, `hist_up`, taxa atual), com piso mínimo de segurança de 10 Mb/s.
   - O sparkline renderiza duas séries simultâneas: download em verde (`var(--status-ok)`) e upload em tom secundário (`var(--text-secondary)`).
   - Tolerância robusta a tráfego zero e arrays vazios, exibindo "↓ 0,0 Mb/s" e "↑ 0,0 Mb/s" com barras em 0% sem quebras.

6. **F-F. Resumo de serviços em duas linhas sem truncamento:**
   - Atualização de `.service-summary` com `white-space: normal`, `line-height: 1.25`, `display: -webkit-box`, `-webkit-line-clamp: 2` e `letter-spacing: 0.03em`.
   - Textos longos como "2 SERVIÇOS NO AR · DEPLOY HÁ 35 MINUTOS" agora ocupam duas linhas de forma harmoniosa, sem estouro nem reticências cortadas.

7. **F-G. Verificação visual em 1024x768 e 1024x704:**
   - Testes automatizados executados via Edge headless nos viewports exatos 1024x768 e 1024x704.
   - Capturas geradas e arquivadas em `docs/screenshots/`:
     - `dashboard-1024x768-correcoes4.png`
     - `dashboard-1024x704-status-bar.png`
     - `glance-claude-novo-contrato.png`
     - `glance-codex-novo-contrato.png`
     - `glance-antigravity-novo-contrato.png`
     - `glance-outras-novo-contrato.png`
     - `glance-foco-secoes-rolagem.png`
     - `edge-case-internet-zero.png`
     - `edge-case-cotas-sem-dados.png`
     - `edge-case-foco-sem-dados.png`

