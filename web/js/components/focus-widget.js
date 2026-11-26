/**
 * FocusWidget: Renderiza versão compacta do cartão de Foco da Semana no dashboard
 * Título no topo, semana embaixo do título e seta no canto, centralizado verticalmente.
 * O toque abre o glance completo com as seções e subitens.
 * Sem cadeado, sem etiqueta e sem botão de ocultar (decisão de 26/11/2026).
 */

export function renderFocusWidget(container, focoData, onOpenGlance) {
  if (!container) return;
  container.innerHTML = '';

  container.setAttribute('role', 'button');
  container.setAttribute('tabindex', '0');
  container.setAttribute('aria-label', 'Abrir foco da semana');

  let valor = (focoData && focoData.valor) ? focoData.valor : {};
  if (valor && valor.valor) valor = valor.valor;

  const isSemDados = focoData && focoData.estado === 'sem_dados';
  const semana = isSemDados ? 'indisponível' : (valor.semana || '09/11 a 15/11');

  const content = document.createElement('div');
  content.className = 'foco-compact-content';

  const textGroup = document.createElement('div');
  textGroup.className = 'foco-compact-text-group';

  const title = document.createElement('div');
  title.className = 'card-title';
  title.textContent = 'FOCO DA SEMANA';

  const semanaSpan = document.createElement('div');
  semanaSpan.className = 'foco-compact-semana';
  semanaSpan.textContent = semana;
  if (isSemDados) {
    semanaSpan.style.color = 'var(--text-secondary)';
  }

  textGroup.appendChild(title);
  textGroup.appendChild(semanaSpan);

  const arrow = document.createElement('div');
  arrow.className = 'foco-compact-arrow';
  arrow.textContent = '›';

  content.appendChild(textGroup);
  content.appendChild(arrow);
  container.appendChild(content);

  // Ação de toque / clique para abrir o glance
  container.onclick = (e) => {
    e.stopPropagation();
    if (typeof onOpenGlance === 'function') {
      onOpenGlance(focoData);
    }
  };

  container.onkeydown = (e) => {
    if (e.key === 'Enter' || e.key === ' ') {
      e.preventDefault();
      if (typeof onOpenGlance === 'function') {
        onOpenGlance(focoData);
      }
    }
  };
}
