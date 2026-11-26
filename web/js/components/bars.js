/**
 * Componentes de barras de progresso:
 * 1. ProgressBar: barra fina contínua
 * 2. SegmentedProgressBar: barra com ~40 segmentos verticais (usada nos glances de cota)
 */

export function ProgressBar(pct, cor = 'var(--status-ok)', options = {}) {
  const altura = options.height || 5;
  const validPct = Math.max(0, Math.min(100, Number(pct) || 0));

  const track = document.createElement('div');
  track.className = 'progress-bar-track';
  track.style.width = '100%';
  track.style.height = `${altura}px`;
  track.style.backgroundColor = 'var(--track-bar)';
  track.style.borderRadius = `${altura / 2}px`;
  track.style.overflow = 'hidden';

  const fill = document.createElement('div');
  fill.className = 'progress-bar-fill';
  fill.style.height = '100%';
  fill.style.width = `${validPct}%`;
  fill.style.backgroundColor = cor;
  fill.style.borderRadius = `${altura / 2}px`;
  fill.style.transition = 'width 200ms ease';

  track.appendChild(fill);
  return track;
}

export function SegmentedProgressBar(pct, corCheio = 'var(--accent-orange)', corVazio = 'var(--cota-claude-track)', options = {}) {
  const total = options.total || 40;
  const height = options.height || 14;
  const validPct = Math.max(0, Math.min(100, Number(pct) || 0));
  const cheios = Math.round((validPct / 100) * total);

  const container = document.createElement('div');
  container.className = 'segmented-bar';
  container.style.display = 'flex';
  container.style.alignItems = 'center';
  container.style.gap = '2px';
  container.style.width = '100%';
  container.style.height = `${height}px`;

  for (let i = 0; i < total; i++) {
    const seg = document.createElement('div');
    seg.className = 'segment';
    seg.style.flex = '1';
    seg.style.height = '100%';
    seg.style.borderRadius = '2px';
    seg.style.backgroundColor = i < cheios ? corCheio : corVazio;
    container.appendChild(seg);
  }

  return container;
}
