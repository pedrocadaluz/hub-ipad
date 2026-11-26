/**
 * FocusWidget: Renderiza versão compacta do cartão de Foco da Semana no dashboard
 * Mostra título FOCO DA SEMANA no topo, a semana em texto pequeno e a seta indicadora.
 * O toque abre o glance completo com as seções e subitens.
 * Sem cadeado, sem etiqueta e sem botão de ocultar (decisão de 26/11/2026).
 */

export function renderFocusWidget(container, focoData, onOpenGlance) {
  if (!container) return;
  container.innerHTML = '';

  container.setAttribute('role', 'button');
  container.setAttribute('tabindex', '0');
  container.setAttribute('aria-label', 'Abrir foco da semana');

  const valor = (focoData && focoData.valor) ? focoData.valor : {};
  const semana = valor.semana || '09/11 a 15/11';

  // Título padrão no topo do cartão
  const title = document.createElement('div');
  title.className = 'card-title';
  title.textContent = 'FOCO DA SEMANA';
  container.appendChild(title);

  // Corpo compacto com semana e seta
  const body = document.createElement('div');
  body.className = 'foco-compact-body';

  const semanaSpan = document.createElement('div');
  semanaSpan.className = 'foco-compact-semana';
  semanaSpan.textContent = semana;

  const arrow = document.createElement('div');
  arrow.className = 'foco-compact-arrow';
  arrow.textContent = '›';

  body.appendChild(semanaSpan);
  body.appendChild(arrow);
  container.appendChild(body);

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
