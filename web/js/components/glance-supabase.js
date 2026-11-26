import { abrirGlance } from './glance.js';
import { buscarDetalheServico } from '../api.js';
import { truncarTexto } from '../format.js';

function createSupabaseIcon() {
  const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  svg.setAttribute('viewBox', '0 0 24 24');
  svg.setAttribute('width', '24');
  svg.setAttribute('height', '24');
  svg.setAttribute('fill', 'currentColor');
  const path = document.createElementNS('http://www.w3.org/2000/svg', 'path');
  path.setAttribute('d', 'M12.9 2.1c-.5-.4-1.3-.1-1.4.6l-2.6 10c-.1.4.2.8.6.8h6.2c.6 0 .9.7.5 1.1l-7.7 8.1c-.6.6-1.5-.1-1.1-.9l3.3-8.8c.1-.4-.2-.8-.6-.8H4.6c-.6 0-.9-.7-.5-1.1l8.3-9z');
  svg.appendChild(path);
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

  // Tile 1: Status
  const tile1 = document.createElement('div');
  tile1.className = 'supabase-tile';
  const label1 = document.createElement('span');
  label1.className = 'supabase-tile-label';
  label1.textContent = 'STATUS';
  const val1 = document.createElement('div');
  val1.className = 'supabase-tile-val';
  const dot1 = document.createElement('span');
  dot1.className = statusClass;
  const txt1 = document.createElement('span');
  txt1.textContent = statusText;
  val1.appendChild(dot1);
  val1.appendChild(txt1);
  tile1.appendChild(label1);
  tile1.appendChild(val1);

  // Tile 2: Compute
  const tile2 = document.createElement('div');
  tile2.className = 'supabase-tile';
  const label2 = document.createElement('span');
  label2.className = 'supabase-tile-label';
  label2.textContent = 'COMPUTE';
  const val2 = document.createElement('div');
  val2.className = 'supabase-tile-val';
  val2.textContent = data.compute || 'NANO';
  tile2.appendChild(label2);
  tile2.appendChild(val2);

  // Tile 3: Última Migration
  const tile3 = document.createElement('div');
  tile3.className = 'supabase-tile';
  const label3 = document.createElement('span');
  label3.className = 'supabase-tile-label';
  label3.textContent = 'ÚLTIMA MIGRATION';
  const val3 = document.createElement('div');
  val3.className = 'supabase-tile-val tabular-nums';
  val3.style.fontSize = '12px';
  val3.textContent = migracaoFormatada;
  tile3.appendChild(label3);
  tile3.appendChild(val3);

  // Tile 4: Último Backup
  const tile4 = document.createElement('div');
  tile4.className = 'supabase-tile';
  const label4 = document.createElement('span');
  label4.className = 'supabase-tile-label';
  label4.textContent = 'ÚLTIMO BACKUP';
  const val4 = document.createElement('div');
  val4.className = 'supabase-tile-val';
  const dot4 = document.createElement('span');
  dot4.className = backupClass;
  const txt4 = document.createElement('span');
  txt4.style.color = backupColor;
  txt4.textContent = backupText;
  val4.appendChild(dot4);
  val4.appendChild(txt4);
  tile4.appendChild(label4);
  tile4.appendChild(val4);

  tilesRow.appendChild(tile1);
  tilesRow.appendChild(tile2);
  tilesRow.appendChild(tile3);
  tilesRow.appendChild(tile4);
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

    // Linha avisos
    const rowAvisos = document.createElement('div');
    rowAvisos.className = 'supabase-counter-row';
    const leftAvisos = document.createElement('span');
    leftAvisos.style.display = 'flex';
    leftAvisos.style.alignItems = 'center';
    leftAvisos.style.gap = '6px';
    leftAvisos.style.color = 'var(--text-secondary)';
    const dotAvisos = document.createElement('span');
    dotAvisos.className = 'status-dot warn';
    dotAvisos.style.width = '6px';
    dotAvisos.style.height = '6px';
    const txtAvisos = document.createElement('span');
    txtAvisos.textContent = 'AVISOS';
    leftAvisos.appendChild(dotAvisos);
    leftAvisos.appendChild(txtAvisos);
    const countAvisos = document.createElement('span');
    countAvisos.className = 'tabular-nums';
    countAvisos.style.fontWeight = '500';
    countAvisos.textContent = sInfo.avisos || 0;
    rowAvisos.appendChild(leftAvisos);
    rowAvisos.appendChild(countAvisos);

    // Linha erros
    const rowErros = document.createElement('div');
    rowErros.className = 'supabase-counter-row';
    const leftErros = document.createElement('span');
    leftErros.style.display = 'flex';
    leftErros.style.alignItems = 'center';
    leftErros.style.gap = '6px';
    leftErros.style.color = 'var(--text-secondary)';
    const dotErros = document.createElement('span');
    dotErros.className = 'status-dot error';
    dotErros.style.width = '6px';
    dotErros.style.height = '6px';
    const txtErros = document.createElement('span');
    txtErros.textContent = 'ERROS';
    leftErros.appendChild(dotErros);
    leftErros.appendChild(txtErros);
    const countErros = document.createElement('span');
    countErros.className = 'tabular-nums';
    countErros.style.fontWeight = '500';
    countErros.textContent = sInfo.erros || 0;
    rowErros.appendChild(leftErros);
    rowErros.appendChild(countErros);

    counters.appendChild(rowAvisos);
    counters.appendChild(rowErros);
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

  const secTextWrap = document.createElement('div');
  secTextWrap.className = 'supabase-security-text';

  const secDot = document.createElement('span');
  secDot.className = `status-dot ${data.status === 'aviso' ? 'warn' : ''}`;

  const secLabel = document.createElement('span');
  secLabel.style.fontSize = '11px';
  secLabel.style.letterSpacing = '0.1em';
  secLabel.style.color = 'var(--text-secondary)';
  secLabel.style.textTransform = 'uppercase';
  secLabel.textContent = `AVISOS DE SEGURANÇA · ${avisosSeg.length}`;

  const secSep = document.createElement('span');
  secSep.style.color = 'var(--text-secondary)';
  secSep.textContent = '·';

  const secMsg = document.createElement('span');
  secMsg.style.fontSize = '13px';
  secMsg.style.color = 'var(--text-primary)';
  secMsg.textContent = priMsg;

  secTextWrap.appendChild(secDot);
  secTextWrap.appendChild(secLabel);
  secTextWrap.appendChild(secSep);
  secTextWrap.appendChild(secMsg);

  const secChip = document.createElement('div');
  secChip.className = 'supabase-chip';
  secChip.textContent = 'Últimos 60 minutos ▾';

  secCard.appendChild(secTextWrap);
  secCard.appendChild(secChip);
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

          tabsBar.querySelectorAll('.supabase-tab-chip').forEach(c => c.classList.remove('is-active'));
          chip.classList.add('is-active');

          try {
            currentData = await buscarDetalheServico('supabase', { projeto: p.ref });
            renderSupabaseBody(bodyWrap, currentData);

            const subTitleEl = document.querySelector('.glance-subtitle');
            if (subTitleEl) {
              subTitleEl.textContent = currentData.projeto || p.nome;
            }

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
