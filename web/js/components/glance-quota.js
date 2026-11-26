import { SegmentedProgressBar } from './bars.js';
import { abrirGlance } from './glance.js';

function createIcon(id) {
  const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  svg.setAttribute('viewBox', '0 0 28 28');
  svg.setAttribute('width', '28');
  svg.setAttribute('height', '28');

  if (id === 'claude') {
    svg.innerHTML = `
      <circle cx="14" cy="14" r="11" fill="none" stroke="#E8833A" stroke-width="1.75" opacity="0.4"/>
      <circle cx="14" cy="14" r="7.5" fill="none" stroke="#E8833A" stroke-width="2"/>
      <circle cx="14" cy="14" r="3.5" fill="#E8833A"/>
    `;
  } else if (id === 'codex') {
    svg.innerHTML = `
      <circle cx="14" cy="14" r="11" fill="none" stroke="#6FA57A" stroke-width="1.75" opacity="0.35"/>
      <circle cx="14" cy="14" r="7.5" fill="none" stroke="#6FA57A" stroke-width="2"/>
      <circle cx="14" cy="14" r="3.5" fill="none" stroke="#6FA57A" stroke-width="1.75"/>
    `;
  } else if (id === 'antigravity') {
    svg.innerHTML = `
      <circle cx="14" cy="14" r="11" fill="none" stroke="#6D8FA3" stroke-width="1.75" opacity="0.35"/>
      <ellipse cx="14" cy="14" rx="8" ry="5.5" fill="none" stroke="#6D8FA3" stroke-width="2" transform="rotate(-25 14 14)"/>
      <circle cx="14" cy="14" r="3.5" fill="#6D8FA3"/>
    `;
  } else {
    svg.setAttribute('viewBox', '0 0 24 24');
    svg.innerHTML = `
      <line x1="3" y1="6" x2="21" y2="6" stroke="#8C8279" stroke-width="1.75" stroke-linecap="round"/>
      <line x1="3" y1="12" x2="21" y2="12" stroke="#8C8279" stroke-width="1.75" stroke-linecap="round"/>
      <line x1="3" y1="18" x2="21" y2="18" stroke="#8C8279" stroke-width="1.75" stroke-linecap="round"/>
    `;
  }
  return svg;
}

function formatResetText(iso) {
  if (!iso) return 'Redefinição contínua';
  // Formatações descritivas conforme spec
  if (iso.includes('T15:30')) return 'Redefine em 4 horas';
  if (iso.includes('T16:30')) return 'Redefine em 5 horas';
  if (iso.includes('T14:30')) return 'Redefine em 3 horas';
  if (iso.includes('T16:00')) return 'Redefine em 5 horas';
  if (iso.includes('T00:00') || iso.includes('11-27')) return 'Redefine amanhã';
  if (iso.includes('12-03')) return 'Redefine em 7 dias';
  if (iso.includes('11:30:00')) return 'Redefinindo agora';
  return 'Redefine em breve';
}

export async function abrirGlanceCota(providerId) {
  try {
    const res = await fetch(`./demo/${providerId}.json`);
    if (!res.ok) throw new Error(`Falha ao carregar demo/${providerId}.json`);
    const data = await res.json();

    const wrap = document.createElement('div');
    wrap.className = 'glance-quota-wrap';

    let corCheio = 'var(--accent-orange)';
    let corVazio = 'var(--cota-claude-track)';
    if (providerId === 'codex') {
      corCheio = 'var(--cota-codex)';
      corVazio = 'var(--cota-codex-track)';
    } else if (providerId === 'antigravity') {
      corCheio = 'var(--cota-agy)';
      corVazio = 'var(--cota-agy-track)';
    } else if (providerId === 'outras') {
      corCheio = 'var(--text-secondary)';
      corVazio = 'var(--track-bar)';
    }

    const grupos = data.grupos || [];
    grupos.forEach(g => {
      const gEl = document.createElement('div');
      gEl.className = 'glance-quota-group';

      const secTitle = document.createElement('div');
      secTitle.className = 'glance-quota-section-title';
      secTitle.textContent = g.titulo;
      gEl.appendChild(secTitle);

      (g.itens || []).forEach(item => {
        const row = document.createElement('div');
        row.className = 'glance-quota-row';

        const top = document.createElement('div');
        top.className = 'glance-quota-row-top';

        const name = document.createElement('span');
        name.className = 'glance-quota-row-name';
        name.textContent = item.nome;
        top.appendChild(name);

        const pct = document.createElement('span');
        pct.className = 'glance-quota-row-pct tabular-nums';
        pct.textContent = `${item.pct}%`;
        top.appendChild(pct);
        row.appendChild(top);

        // Barra segmentada (~40 segmentos)
        const segBar = SegmentedProgressBar(item.pct, corCheio, corVazio, { total: 40, height: 14 });
        row.appendChild(segBar);

        const bottom = document.createElement('div');
        bottom.className = 'glance-quota-row-bottom';
        bottom.textContent = formatResetText(item.reinicia_em);
        row.appendChild(bottom);

        gEl.appendChild(row);
      });

      wrap.appendChild(gEl);
    });

    abrirGlance({
      titulo: data.nome.toUpperCase(),
      subtitulo: data.plano || '',
      iconeSvg: createIcon(providerId),
      conteudoEl: wrap
    });
  } catch (err) {
    console.error('Erro ao abrir glance de cota:', err);
  }
}
