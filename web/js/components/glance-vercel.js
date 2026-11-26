import { abrirGlance } from './glance.js';

function createVercelIcon() {
  const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  svg.setAttribute('viewBox', '0 0 24 24');
  svg.setAttribute('width', '24');
  svg.setAttribute('height', '24');
  svg.style.fill = 'currentColor';
  svg.innerHTML = `
    <path d="M12 4L21 20H3L12 4Z"/>
  `;
  return svg;
}

export async function abrirGlanceVercel() {
  try {
    const res = await fetch('./demo/vercel.json');
    if (!res.ok) throw new Error('Falha ao carregar demo/vercel.json');
    const data = await res.json();

    const grid = document.createElement('div');
    grid.className = 'glance-split-equal';

    // Coluna esquerda (1/2): Deploys Recentes
    const depCard = document.createElement('div');
    depCard.className = 'glance-card-inner';

    const depTitle = document.createElement('div');
    depTitle.className = 'card-title';
    depTitle.textContent = 'DEPLOYS RECENTES';
    depCard.appendChild(depTitle);

    const depList = document.createElement('div');
    depList.className = 'glance-list-items';

    (data.deploys || []).forEach(d => {
      const row = document.createElement('div');
      row.className = 'glance-service-row';
      row.style.flexDirection = 'column';
      row.style.alignItems = 'flex-start';
      row.style.gap = '4px';

      let stateTag = 'PRONTO';
      let stateColor = 'var(--status-ok)';
      let stateBg = 'rgba(111, 165, 122, 0.15)';
      if (d.estado === 'erro') {
        stateTag = 'ERRO';
        stateColor = 'var(--status-error)';
        stateBg = 'rgba(200, 80, 62, 0.2)';
      } else if (d.estado === 'construindo') {
        stateTag = 'CONSTRUINDO';
        stateColor = 'var(--status-warn)';
        stateBg = 'rgba(232, 163, 74, 0.15)';
      }

      row.innerHTML = `
        <div style="display: flex; align-items: center; justify-content: space-between; width: 100%;">
          <div style="display: flex; align-items: center; gap: 8px;">
            <span style="font-size: 10px; font-weight: 700; padding: 2px 5px; border-radius: 3px; background-color: ${stateBg}; color: ${stateColor}; text-transform: uppercase;">${stateTag}</span>
            <span class="glance-badge-branch">${d.branch}</span>
          </div>
          <span style="font-size: 11px; color: var(--text-secondary);">${d.em}</span>
        </div>
        <div style="font-size: 13px; font-weight: 500; color: var(--text-primary); margin-top: 2px;">${d.mensagem}</div>
        <div style="font-size: 11px; color: var(--text-muted); font-family: var(--font-mono);">Duração: ${Math.floor(d.duracao_s / 60)} min ${d.duracao_s % 60} s</div>
      `;
      depList.appendChild(row);
    });

    depCard.appendChild(depList);
    grid.appendChild(depCard);

    // Coluna direita (1/2): Log de Build
    const logCard = document.createElement('div');
    logCard.className = 'glance-card-inner';

    const logTitle = document.createElement('div');
    logTitle.className = 'card-title';
    logTitle.textContent = 'LOG DE BUILD';
    logCard.appendChild(logTitle);

    const logBox = document.createElement('div');
    logBox.className = 'glance-log-box';

    (data.log_build || []).forEach(l => {
      const line = document.createElement('div');
      line.className = 'log-line';
      line.innerHTML = `
        <span class="log-time tabular-nums">${l.hora}</span>
        <span class="log-msg" style="color: ${l.mensagem.includes('concluído') ? 'var(--status-ok)' : 'var(--text-primary)'};">${l.mensagem}</span>
      `;
      logBox.appendChild(line);
    });

    logCard.appendChild(logBox);
    grid.appendChild(logCard);

    abrirGlance({
      titulo: 'VERCEL',
      subtitulo: 'Deploys e logs de build',
      iconeSvg: createVercelIcon(),
      status: 'ok',
      conteudoEl: grid
    });
  } catch (err) {
    console.error('Erro ao abrir glance da Vercel:', err);
  }
}
