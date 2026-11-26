/**
 * FocoWidget: Renderiza lista ordenada do foco da semana com modo de privacidade
 */

let focoRevelado = false;

export function renderFocusWidget(container, focoData, onTogglePrivacidade) {
  if (!container) return;
  container.innerHTML = '';

  const title = document.createElement('div');
  title.className = 'card-title';
  title.textContent = 'FOCO DA SEMANA';
  container.appendChild(title);

  let itens = (focoData && focoData.valor && focoData.valor.itens) || [];
  if (!itens || itens.length === 0) {
    itens = [
      'Fechar o merge do projeto principal',
      'Testar o fluxo de boleto em sandbox',
      'Entrega da faculdade',
      'Reunião de resultados'
    ];
  }

  // Lista ordenada
  const list = document.createElement('ol');
  list.className = 'foco-list';

  itens.forEach((texto, idx) => {
    const li = document.createElement('li');
    li.className = 'foco-item';

    const num = document.createElement('span');
    num.className = 'foco-number tabular-nums';
    num.textContent = `${idx + 1}.`;
    li.appendChild(num);

    const spanText = document.createElement('span');
    spanText.className = 'foco-text';
    spanText.textContent = texto;

    if (!focoRevelado) {
      spanText.style.filter = 'blur(4.5px)';
      spanText.style.opacity = '0.35';
      spanText.style.userSelect = 'none';
      spanText.style.webkitUserSelect = 'none';
    } else {
      spanText.style.filter = 'none';
      spanText.style.opacity = '1';
    }

    li.appendChild(spanText);
    list.appendChild(li);
  });

  container.appendChild(list);

  // Rodapé com cadeado e botão de alternância
  const footer = document.createElement('div');
  footer.className = 'foco-footer';

  const tagOculto = document.createElement('div');
  tagOculto.className = 'foco-tag-oculto';

  // Ícone de cadeado
  const lockSvg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  lockSvg.setAttribute('viewBox', '0 0 24 24');
  if (!focoRevelado) {
    lockSvg.innerHTML = `
      <rect x="5" y="11" width="14" height="10" rx="2" fill="none" stroke="currentColor" stroke-width="2"/>
      <path d="M8 11V7a4 4 0 0 1 8 0v4" fill="none" stroke="currentColor" stroke-width="2"/>
    `;
    tagOculto.appendChild(lockSvg);
    const tagText = document.createTextNode('OCULTO POR PADRÃO');
    tagOculto.appendChild(tagText);
  } else {
    lockSvg.innerHTML = `
      <rect x="5" y="11" width="14" height="10" rx="2" fill="none" stroke="currentColor" stroke-width="2"/>
      <path d="M8 11V7a4 4 0 0 1 8 0" fill="none" stroke="currentColor" stroke-width="2"/>
    `;
    tagOculto.appendChild(lockSvg);
    const tagText = document.createTextNode('REVELADO');
    tagOculto.appendChild(tagText);
    tagOculto.style.borderColor = 'var(--status-ok)';
    tagOculto.style.color = 'var(--status-ok)';
  }
  footer.appendChild(tagOculto);

  const btnToggle = document.createElement('button');
  btnToggle.className = 'btn-foco-toggle';
  btnToggle.type = 'button';
  btnToggle.textContent = focoRevelado ? 'OCULTAR' : 'REVELAR';

  btnToggle.addEventListener('click', () => {
    focoRevelado = !focoRevelado;
    renderFocusWidget(container, focoData, onTogglePrivacidade);
    if (typeof onTogglePrivacidade === 'function') {
      onTogglePrivacidade(focoRevelado);
    }
  });

  footer.appendChild(btnToggle);
  container.appendChild(footer);
}
