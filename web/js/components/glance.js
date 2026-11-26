/**
 * Glance Core Controller
 * Abre painel flutuante (~84% x 88%) sobre dashboard escurecido com um único botão X fora.
 */

let glanceAtivo = null;

export function initGlance() {
  const overlay = document.getElementById('glance-overlay');
  const backdrop = document.getElementById('glance-backdrop');
  const closeBtn = document.getElementById('glance-close-btn');

  if (backdrop) {
    backdrop.addEventListener('click', fecharGlance);
  }
  if (closeBtn) {
    closeBtn.addEventListener('click', fecharGlance);
  }

  window.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && glanceAtivo) {
      fecharGlance();
    }
  });
}

export function abrirGlance({ titulo, subtitulo, iconeSvg, status, conteudoEl }) {
  const overlay = document.getElementById('glance-overlay');
  const panel = document.getElementById('glance-panel');
  const dashboard = document.getElementById('dashboard-root');

  if (!overlay || !panel) return;

  panel.innerHTML = '';

  // Cabeçalho do glance
  const header = document.createElement('header');
  header.className = 'glance-header';

  const left = document.createElement('div');
  left.className = 'glance-header-left';

  if (iconeSvg) {
    const iconWrap = document.createElement('div');
    iconWrap.className = 'glance-header-icon';
    iconWrap.appendChild(iconeSvg);
    left.appendChild(iconWrap);
  }

  const titles = document.createElement('div');
  titles.className = 'glance-header-titles';

  const titleEl = document.createElement('div');
  titleEl.className = 'glance-title';
  titleEl.textContent = titulo;

  if (status) {
    const dot = document.createElement('span');
    dot.className = 'status-dot';
    if (status === 'aviso') dot.classList.add('warn');
    else if (status === 'erro') dot.classList.add('error');
    titleEl.appendChild(dot);
  }
  titles.appendChild(titleEl);

  if (subtitulo) {
    const subEl = document.createElement('div');
    subEl.className = 'glance-subtitle';
    subEl.textContent = subtitulo;
    titles.appendChild(subEl);
  }

  left.appendChild(titles);
  header.appendChild(left);
  panel.appendChild(header);

  // Conteúdo específico
  const contentWrap = document.createElement('div');
  contentWrap.className = 'glance-content';
  if (conteudoEl) {
    contentWrap.appendChild(conteudoEl);
  }
  panel.appendChild(contentWrap);

  // Ativa overlay e esmaece o dashboard
  overlay.classList.add('is-open');
  overlay.setAttribute('aria-hidden', 'false');
  if (dashboard) {
    dashboard.classList.add('is-dimmed');
  }

  glanceAtivo = titulo;
}

export function fecharGlance() {
  const overlay = document.getElementById('glance-overlay');
  const dashboard = document.getElementById('dashboard-root');

  if (overlay) {
    overlay.classList.remove('is-open');
    overlay.setAttribute('aria-hidden', 'true');
  }
  if (dashboard) {
    dashboard.classList.remove('is-dimmed');
  }

  // Remove seleções ativas nos cartões
  document.querySelectorAll('.cota-row.is-active, .service-card.is-active').forEach(el => {
    el.classList.remove('is-active');
  });

  glanceAtivo = null;
}
