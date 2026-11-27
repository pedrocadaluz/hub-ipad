import { SegmentedProgressBar } from './bars.js';
import { abrirGlance } from './glance.js';
import { buscarDetalheCota } from '../api.js';
import { textoReinicio } from '../format.js';

function createIcon(id) {
  if (id === 'claude' || id === 'codex' || id === 'antigravity') {
    const img = document.createElement('img');
    img.src = `img/${id}.png`;
    img.srcset = `img/${id}.png 1x, img/${id}@2x.png 2x`;
    img.alt = id;
    img.style.width = '30px';
    img.style.height = '30px';
    img.style.objectFit = 'contain';
    img.style.display = 'block';
    return img;
  }

  const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  svg.setAttribute('viewBox', '0 0 24 24');
  svg.setAttribute('width', '24');
  svg.setAttribute('height', '24');
  svg.innerHTML = `
    <line x1="3" y1="6" x2="21" y2="6" stroke="#8C8279" stroke-width="1.75" stroke-linecap="round"/>
    <line x1="3" y1="12" x2="21" y2="12" stroke="#8C8279" stroke-width="1.75" stroke-linecap="round"/>
    <line x1="3" y1="18" x2="21" y2="18" stroke="#8C8279" stroke-width="1.75" stroke-linecap="round"/>
  `;
  return svg;
}

export async function abrirGlanceCota(providerId) {
  try {
    const data = await buscarDetalheCota(providerId);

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
    const temItens = grupos.some(g => Array.isArray(g.itens) && g.itens.length > 0);

    if (!temItens || data.estado === 'sem_dados') {
      const vazio = document.createElement('div');
      vazio.className = 'glance-quota-empty';
      vazio.textContent = providerId === 'outras' ? 'Sem outras cotas' : 'Cota indisponível';
      vazio.style.color = 'var(--text-secondary)';
      vazio.style.fontSize = '14px';
      vazio.style.padding = '32px 0';
      vazio.style.textAlign = 'center';
      wrap.appendChild(vazio);
    } else {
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
          const parsedPct = (item.pct === null || item.pct === undefined || item.pct === '' || typeof item.pct === 'boolean')
            ? NaN
            : Number(item.pct);
          const itemDisponivel = Number.isFinite(parsedPct);
          const pctVal = itemDisponivel ? Math.max(0, Math.min(100, Math.round(parsedPct))) : 0;
          pct.textContent = itemDisponivel ? `${pctVal}%` : 'indisponível';
          if (!itemDisponivel) {
            pct.style.fontSize = '12px';
            pct.style.color = 'var(--text-secondary)';
          }
          top.appendChild(pct);
          row.appendChild(top);

          // Barra segmentada (~40 segmentos)
          const segBar = SegmentedProgressBar(pctVal, corCheio, corVazio, { total: 40, height: 14 });
          row.appendChild(segBar);

          const bottom = document.createElement('div');
          bottom.className = 'glance-quota-row-bottom';
          bottom.textContent = textoReinicio(item.reinicia_em);
          row.appendChild(bottom);

          gEl.appendChild(row);
        });

        wrap.appendChild(gEl);
      });
    }

    abrirGlance({
      titulo: (data.nome || (providerId === 'outras' ? 'Outras cotas' : providerId)).toUpperCase(),
      subtitulo: data.plano || '',
      iconeSvg: createIcon(providerId),
      conteudoEl: wrap
    });
  } catch (err) {
    console.error('Erro ao abrir glance de cota:', err);
  }
}
