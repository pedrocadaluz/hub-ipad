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

  if (!data || data.estado === 'erro') {
    const errCard = document.createElement('div');
    errCard.className = 'supabase-error-card';
    const dot = document.createElement('span');
    dot.className = 'status-dot error';
    const msg = document.createElement('span');
    msg.className = 'supabase-error-message';
    msg.textContent = (data && data.mensagem) ? data.mensagem : 'Falha ao consultar o serviço.';
    errCard.appendChild(dot);
    errCard.appendChild(msg);
    container.appendChild(errCard);
    return;
  }

  // 1. Faixa de 4 tiles de estatísticas
  const tilesRow = document.createElement('div');
  tilesRow.className = 'supabase-tiles-row';

  // Tile 1: Status
  let statusText = 'n/d';
  let statusClass = 'status-dot';
  let statusDotColor = null;
  if (data.status === 'ok') {
    statusText = 'Saudável';
    statusClass = 'status-dot';
  } else if (data.status === 'aviso') {
    statusText = 'Aviso';
    statusClass = 'status-dot warn';
  } else if (data.status === 'erro') {
    statusText = 'Erro';
    statusClass = 'status-dot error';
  } else {
    statusDotColor = 'var(--text-muted)';
  }

  const tile1 = document.createElement('div');
  tile1.className = 'supabase-tile';
  const label1 = document.createElement('span');
  label1.className = 'supabase-tile-label';
  label1.textContent = 'STATUS';
  const val1 = document.createElement('div');
  val1.className = 'supabase-tile-val';
  const dot1 = document.createElement('span');
  dot1.className = statusClass;
  if (statusDotColor) dot1.style.backgroundColor = statusDotColor;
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
  val2.textContent = (data.compute != null && data.compute !== '') ? data.compute : 'n/d';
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
  val3.textContent = (data.ultima_migration != null && data.ultima_migration !== '')
    ? truncarTexto(data.ultima_migration, 22)
    : 'n/d';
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
  const txt4 = document.createElement('span');
  if (data.ultimo_backup != null && data.ultimo_backup !== '') {
    dot4.className = 'status-dot';
    txt4.style.color = 'var(--text-primary)';
    txt4.textContent = data.ultimo_backup;
  } else {
    dot4.className = 'status-dot';
    dot4.style.backgroundColor = 'var(--text-muted)';
    txt4.style.color = 'var(--text-secondary)';
    txt4.textContent = 'n/d';
  }
  val4.appendChild(dot4);
  val4.appendChild(txt4);
  tile4.appendChild(label4);
  tile4.appendChild(val4);

  tilesRow.appendChild(tile1);
  tilesRow.appendChild(tile2);
  tilesRow.appendChild(tile3);
  tilesRow.appendChild(tile4);
  container.appendChild(tilesRow);

  // 2. Linha de recursos
  const recLine = document.createElement('div');
  recLine.className = 'supabase-resources-line tabular-nums';
  if (!data.recursos) {
    recLine.textContent = 'RECURSOS · indisponível';
    recLine.style.color = 'var(--text-muted)';
  } else {
    const rec = data.recursos;
    const cpu = rec.cpu_pct != null ? `${rec.cpu_pct}%` : 'n/d';
    const disco = rec.disco_pct != null ? `${rec.disco_pct}%` : 'n/d';
    const ram = rec.ram_pct != null ? `${rec.ram_pct}%` : 'n/d';

    let conx = 'n/d conexões';
    if (Array.isArray(rec.conexoes)) {
      const ativas = rec.conexoes[0] != null ? rec.conexoes[0] : 'n/d';
      const total = rec.conexoes[1] != null ? rec.conexoes[1] : 'n/d';
      if (ativas !== 'n/d' || total !== 'n/d') {
        conx = `${ativas}/${total} conexões`;
      }
    }

    recLine.textContent = `CPU ${cpu} · DISCO ${disco} · RAM ${ram} · ${conx}`;
  }
  container.appendChild(recLine);

  // 3. Grade de 5 serviços: Postgres, Edge Functions, Auth, Storage, Realtime
  if (!data.servicos) {
    const unavailCard = document.createElement('div');
    unavailCard.className = 'supabase-unavailable-card';
    unavailCard.textContent = 'Serviços: indisponível';
    container.appendChild(unavailCard);
  } else {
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
      const sInfo = data.servicos[sc.key];
      const tile = document.createElement('div');
      tile.className = 'supabase-service-tile';

      const sTitle = document.createElement('div');
      sTitle.className = 'supabase-service-title';
      sTitle.textContent = sc.label;
      tile.appendChild(sTitle);

      if (!sInfo) {
        tile.classList.add('is-unavailable');
        const unavailMsg = document.createElement('div');
        unavailMsg.className = 'supabase-service-unavailable';
        unavailMsg.textContent = 'indisponível';
        tile.appendChild(unavailMsg);
        servicesGrid.appendChild(tile);
        return;
      }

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
      countAvisos.textContent = sInfo.avisos != null ? sInfo.avisos : 'n/d';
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
      countErros.textContent = sInfo.erros != null ? sInfo.erros : 'n/d';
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

      if (Array.isArray(sInfo.serie) && sInfo.serie.length > 0) {
        const chart = document.createElement('div');
        chart.className = 'supabase-mini-chart';
        sInfo.serie.forEach(val => {
          const bar = document.createElement('div');
          bar.className = 'supabase-mini-bar';
          bar.style.height = `${Math.max(4, Math.min(22, (val || 0) * 8))}px`;
          if (!val) {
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
  }

  // 4. Card inferior: Avisos de segurança
  const secCard = document.createElement('div');
  secCard.className = 'supabase-security-card';

  if (!data.avisos_seguranca) {
    secCard.classList.add('is-unavailable');
    const secTextWrap = document.createElement('div');
    secTextWrap.className = 'supabase-security-text';

    const secLabel = document.createElement('span');
    secLabel.style.fontSize = '11px';
    secLabel.style.letterSpacing = '0.1em';
    secLabel.style.color = 'var(--text-secondary)';
    secLabel.style.textTransform = 'uppercase';
    secLabel.textContent = 'AVISOS DE SEGURANÇA';

    const secSep = document.createElement('span');
    secSep.style.color = 'var(--text-secondary)';
    secSep.textContent = '·';

    const secMsg = document.createElement('span');
    secMsg.style.fontSize = '13px';
    secMsg.style.color = 'var(--text-muted)';
    secMsg.textContent = 'indisponível';

    secTextWrap.appendChild(secLabel);
    secTextWrap.appendChild(secSep);
    secTextWrap.appendChild(secMsg);
    secCard.appendChild(secTextWrap);
  } else {
    const avisosSeg = Array.isArray(data.avisos_seguranca) ? data.avisos_seguranca : [];
    const priMsg = avisosSeg[0] && avisosSeg[0].mensagem ? avisosSeg[0].mensagem : 'Nenhum aviso de segurança';

    const secTextWrap = document.createElement('div');
    secTextWrap.className = 'supabase-security-text';

    const secDot = document.createElement('span');
    secDot.className = `status-dot ${avisosSeg.length > 0 && data.status === 'aviso' ? 'warn' : ''}`;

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
  }

  container.appendChild(secCard);
}

export async function abrirGlanceSupabase() {
  try {
    let currentData;
    try {
      currentData = await buscarDetalheServico('supabase');
    } catch (_) {
      currentData = {
        estado: 'erro',
        mensagem: 'Falha ao consultar o serviço.',
        status: 'erro'
      };
    }

    if (!currentData || typeof currentData !== 'object') {
      currentData = {
        estado: 'erro',
        mensagem: 'Falha ao consultar o serviço.',
        status: 'erro'
      };
    }

    const wrap = document.createElement('div');
    wrap.className = 'glance-supabase-wrap';

    const projetosDisponiveis = Array.isArray(currentData.projetos_disponiveis)
      ? currentData.projetos_disponiveis
      : [];
    let currentRef = currentData.projeto_ref || (projetosDisponiveis[0] ? projetosDisponiveis[0].ref : null);

    let tabsBar = null;
    if (projetosDisponiveis.length > 1) {
      tabsBar = document.createElement('div');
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
          } catch (_) {
            currentData = {
              estado: 'erro',
              mensagem: 'Falha ao consultar o serviço.',
              status: 'erro'
            };
          }

          renderSupabaseBody(bodyWrap, currentData);

          const subTitleEl = document.querySelector('.glance-subtitle');
          if (subTitleEl) {
            subTitleEl.textContent = (currentData && currentData.projeto) || p.nome;
          }

          const headerDot = document.querySelector('.glance-title .status-dot');
          if (headerDot) {
            const st = currentData && (currentData.status || (currentData.estado === 'erro' ? 'erro' : 'ok'));
            headerDot.className = 'status-dot' + (st === 'aviso' ? ' warn' : (st === 'erro' ? ' error' : ''));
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

    const initialStatus = currentData.status || (currentData.estado === 'erro' ? 'erro' : 'ok');

    abrirGlance({
      titulo: 'SUPABASE',
      subtitulo: currentData.projeto || 'Supabase',
      iconeSvg: createSupabaseIcon(),
      status: initialStatus,
      conteudoEl: wrap
    });
  } catch (err) {
    console.error('Erro ao abrir glance do Supabase:', err);
  }
}
