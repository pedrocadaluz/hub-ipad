import { abrirGlance } from './glance.js';
import { buscarDetalheServico } from '../api.js';
import { truncarTexto } from '../format.js';

function createSupabaseIcon() {
  const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  svg.setAttribute('viewBox', '0 0 24 24');
  svg.setAttribute('width', '24');
  svg.setAttribute('height', '24');
  svg.style.fill = 'currentColor';
  svg.innerHTML = `
    <path d="M12.9 2.1c-.5-.4-1.3-.1-1.4.6l-2.6 10c-.1.4.2.8.6.8h6.2c.6 0 .9.7.5 1.1l-7.7 8.1c-.6.6-1.5-.1-1.1-.9l3.3-8.8c.1-.4-.2-.8-.6-.8H4.6c-.6 0-.9-.7-.5-1.1l8.3-9z"/>
  `;
  return svg;
}

function renderSupabaseBody(container, data) {
  container.innerHTML = '';

  // 1. Faixa de 4 tiles de estatísticas
  const tilesRow = document.createElement('div');
  tilesRow.className = 'supabase-tiles-row';

  const migracaoFormatada = truncarTexto(data.ultima_migration || '137_integracoes...', 22);

  let statusText = 'Saudável';
  let statusClass = 'status-dot';
  if (data.status === 'aviso') {
    statusText = 'Aviso';
    statusClass = 'status-dot warn';
  } else if (data.status === 'erro') {
    statusText = 'Erro';
    statusClass = 'status-dot error';
  }

  let backupText = data.ultimo_backup || 'Nenhum';
  let backupClass = data.ultimo_backup ? 'status-dot' : 'status-dot warn';
  let backupColor = data.ultimo_backup ? 'var(--text-primary)' : 'var(--status-warn)';

  tilesRow.innerHTML = `
    <div class="supabase-tile">
      <span class="supabase-tile-label">STATUS</span>
      <div class="supabase-tile-val">
        <span class="${statusClass}"></span>
        <span>${statusText}</span>
      </div>
    </div>
    <div class="supabase-tile">
      <span class="supabase-tile-label">COMPUTE</span>
      <div class="supabase-tile-val">${data.compute || 'NANO'}</div>
    </div>
    <div class="supabase-tile">
      <span class="supabase-tile-label">ÚLTIMA MIGRATION</span>
      <div class="supabase-tile-val tabular-nums" style="font-size: 12px;">${migracaoFormatada}</div>
    </div>
    <div class="supabase-tile">
      <span class="supabase-tile-label">ÚLTIMO BACKUP</span>
      <div class="supabase-tile-val">
        <span class="${backupClass}"></span>
        <span style="color: ${backupColor};">${backupText}</span>
      </div>
    </div>
  `;
  container.appendChild(tilesRow);

  // Linha de recursos
  const rec = data.recursos || { cpu_pct: 2, disco_pct: 17, ram_pct: 49, conexoes: [6, 60] };
  const recLine = document.createElement('div');
  recLine.className = 'supabase-resources-line tabular-nums';
  recLine.textContent = `CPU ${rec.cpu_pct}% · DISCO ${rec.disco_pct}% · RAM ${rec.ram_pct}% · ${rec.conexoes[0]}/${rec.conexoes[1]} conexões`;
  container.appendChild(recLine);

  // 2. Grade de 5 serviços: Postgres, Edge Functions, Auth, Storage, Realtime
  const servicesGrid = document.createElement('div');
  servicesGrid.className = 'supabase-services-grid';

  const servicosChaves = [
    { key: 'postgres', label: 'POSTGRES' },
    { key: 'edge_functions', label: 'EDGE FUNCTIONS' },
    { key: 'auth', label: 'AUTH' },
    { key: 'storage', label: 'STORAGE' },
    { key: 'realtime', label: 'REALTIME' }
  ];

  servicosChaves.forEach(sc => {
    const sInfo = (data.servicos && data.servicos[sc.key]) || { avisos: 0, erros: 0, serie: [] };
    const tile = document.createElement('div');
    tile.className = 'supabase-service-tile';

    const sTitle = document.createElement('div');
    sTitle.className = 'supabase-service-title';
    sTitle.textContent = sc.label;
    tile.appendChild(sTitle);

    const counters = document.createElement('div');
    counters.className = 'supabase-counters';
    counters.innerHTML = `
      <div class="supabase-counter-row">
        <span style="display: flex; align-items: center; gap: 6px; color: var(--text-secondary);">
          <span class="status-dot warn" style="width: 6px; height: 6px;"></span>
          <span>AVISOS</span>
        </span>
        <span class="tabular-nums" style="font-weight: 500;">${sInfo.avisos || 0}</span>
      </div>
      <div class="supabase-counter-row">
        <span style="display: flex; align-items: center; gap: 6px; color: var(--text-secondary);">
          <span class="status-dot error" style="width: 6px; height: 6px;"></span>
          <span>ERROS</span>
        </span>
        <span class="tabular-nums" style="font-weight: 500;">${sInfo.erros || 0}</span>
      </div>
    `;
    tile.appendChild(counters);

    const subLabel = document.createElement('div');
    subLabel.style.fontSize = '9px';
    subLabel.style.color = 'var(--text-muted)';
    subLabel.style.letterSpacing = '0.08em';
    subLabel.style.textTransform = 'uppercase';
    subLabel.style.marginBottom = '4px';
    subLabel.textContent = 'ÚLTIMOS 60 MINUTOS';
    tile.appendChild(subLabel);

    if (sInfo.serie && sInfo.serie.length > 0) {
      const chart = document.createElement('div');
      chart.className = 'supabase-mini-chart';
      sInfo.serie.forEach(val => {
        const bar = document.createElement('div');
        bar.className = 'supabase-mini-bar';
        bar.style.height = `${Math.max(4, Math.min(22, val * 8))}px`;
        if (val === 0) {
          bar.style.backgroundColor = 'var(--track-bar)';
          bar.style.height = '2px';
        }
        chart.appendChild(bar);
      });
      tile.appendChild(chart);
    } else {
      const placeholder = document.createElement('div');
      placeholder.className = 'supabase-chart-placeholder';
      placeholder.textContent = 'Sem dados no período';
      tile.appendChild(placeholder);
    }

    servicesGrid.appendChild(tile);
  });

  container.appendChild(servicesGrid);

  // 3. Card inferior: Avisos de segurança
  const secCard = document.createElement('div');
  secCard.className = 'supabase-security-card';

  const avisosSeg = data.avisos_seguranca || [{ mensagem: 'Proteção contra senhas vazadas desativada' }];
  const priMsg = avisosSeg[0] ? avisosSeg[0].mensagem : 'Nenhum aviso de segurança';

  secCard.innerHTML = `
    <div class="supabase-security-text">
      <span class="status-dot ${data.status === 'aviso' ? 'warn' : ''}"></span>
      <span style="font-size: 11px; letter-spacing: 0.1em; color: var(--text-secondary); text-transform: uppercase;">AVISOS DE SEGURANÇA · ${avisosSeg.length}</span>
      <span style="color: var(--text-secondary);">·</span>
      <span style="font-size: 13px; color: var(--text-primary);">${priMsg}</span>
    </div>
    <div class="supabase-chip">Últimos 60 minutos ▾</div>
  `;
  container.appendChild(secCard);
}

export async function abrirGlanceSupabase() {
  try {
    let currentData = await buscarDetalheServico('supabase');

    const wrap = document.createElement('div');
    wrap.className = 'glance-supabase-wrap';

    const projetosDisponiveis = currentData.projetos_disponiveis || [];
    let currentRef = currentData.projeto_ref || (projetosDisponiveis[0] ? projetosDisponiveis[0].ref : null);

    // Se houver mais de um projeto, cria a barra de abas (chips)
    if (projetosDisponiveis.length > 1) {
      const tabsBar = document.createElement('div');
      tabsBar.className = 'supabase-tabs-bar';

      projetosDisponiveis.forEach(p => {
        const chip = document.createElement('button');
        chip.type = 'button';
        chip.className = 'supabase-tab-chip' + (p.ref === currentRef ? ' is-active' : '');
        chip.textContent = p.nome;

        chip.addEventListener('click', async () => {
          if (p.ref === currentRef) return;
          currentRef = p.ref;

          // Atualiza classes ativas nos chips
          tabsBar.querySelectorAll('.supabase-tab-chip').forEach(c => c.classList.remove('is-active'));
          chip.classList.add('is-active');

          // Busca dados do projeto selecionado
          try {
            currentData = await buscarDetalheServico('supabase', { projeto: p.ref });
            renderSupabaseBody(bodyWrap, currentData);

            // Atualiza subtítulo no cabeçalho do glance
            const subTitleEl = document.querySelector('.glance-subtitle');
            if (subTitleEl) {
              subTitleEl.textContent = currentData.projeto || p.nome;
            }

            // Atualiza ponto de status no cabeçalho
            const headerDot = document.querySelector('.glance-title .status-dot');
            if (headerDot) {
              headerDot.className = 'status-dot' + (currentData.status === 'aviso' ? ' warn' : (currentData.status === 'erro' ? ' error' : ''));
            }
          } catch (e) {
            console.error('Erro ao trocar de projeto no Supabase:', e);
          }
        });

        tabsBar.appendChild(chip);
      });

      wrap.appendChild(tabsBar);
    }

    // Container do conteúdo dinâmico do projeto
    const bodyWrap = document.createElement('div');
    bodyWrap.className = 'supabase-body-wrap';
    renderSupabaseBody(bodyWrap, currentData);
    wrap.appendChild(bodyWrap);

    abrirGlance({
      titulo: 'SUPABASE',
      subtitulo: currentData.projeto || 'projeto-principal',
      iconeSvg: createSupabaseIcon(),
      status: currentData.status || 'ok',
      conteudoEl: wrap
    });
  } catch (err) {
    console.error('Erro ao abrir glance do Supabase:', err);
  }
}
