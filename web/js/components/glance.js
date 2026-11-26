/**
 * Glance Core Controller
 * Abre painel flutuante (~84% x 88%) sobre dashboard escurecido com um único botão X fora.
 * Inclui captura e contenção de foco (focus trap), acessibilidade com role="dialog" e aria-modal="true",
 * fechamento por tecla Esc e devolução de foco ao elemento chamador.
 */

let glanceAtivo = null;
let elementoAnterior = null;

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
    if (!glanceAtivo) return;

    if (e.key === 'Escape') {
      e.preventDefault();
      fecharGlance();
      return;
    }

    // Prender foco no diálogo (Tab trap)
    if (e.key === 'Tab') {
      const panel = document.getElementById('glance-panel');
      if (!panel || !overlay || !overlay.classList.contains('is-open')) return;

      const focusables = [
        closeBtn,
        ...Array.from(panel.querySelectorAll('button, [href], input, select, textarea, [tabindex]:not([tabindex="-1"])'))
      ].filter(el => el && !el.disabled && el.offsetParent !== null);

      if (focusables.length === 0) {
        e.preventDefault();
        return;
      }

      const firstEl = focusables[0];
      const lastEl = focusables[focusables.length - 1];

      if (e.shiftKey) {
        if (document.activeElement === firstEl) {
          e.preventDefault();
          lastEl.focus();
        }
      } else {
        if (document.activeElement === lastEl) {
          e.preventDefault();
          firstEl.focus();
        }
      }
    }
  });
}

export function abrirGlance({ titulo, subtitulo, iconeSvg, status, conteudoEl }) {
  const overlay = document.getElementById('glance-overlay');
  const panel = document.getElementById('glance-panel');
  const dashboard = document.getElementById('dashboard-root');

  if (!overlay || !panel) return;

  // Guarda elemento focado anteriormente para devolução de foco no fechamento
  elementoAnterior = document.activeElement;

  panel.innerHTML = '';
  panel.setAttribute('role', 'dialog');
  panel.setAttribute('aria-modal', 'true');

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
  titleEl.id = 'glance-dialog-title';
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
  panel.setAttribute('aria-labelledby', 'glance-dialog-title');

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

  // Move o foco para dentro do modal
  setTimeout(() => {
    const closeBtn = document.getElementById('glance-close-btn');
    if (closeBtn) closeBtn.focus();
  }, 40);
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

  // Devolve o foco ao elemento que acionou a abertura do modal
  if (elementoAnterior && typeof elementoAnterior.focus === 'function') {
    elementoAnterior.focus();
  }
  elementoAnterior = null;
}
