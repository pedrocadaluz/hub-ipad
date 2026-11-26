/**
 * FocoWidget: Renderiza lista ordenada do foco da semana
 * Sempre visível (sem rodapé, sem botão revelar/ocultar, decisão de 26/11/2026)
 */

export function renderFocusWidget(container, focoData) {
  if (!container) return;
  container.innerHTML = '';

  const title = document.createElement('div');
  title.className = 'card-title';
  title.textContent = 'FOCO DA SEMANA';
  container.appendChild(title);

  let itens = [];
  if (focoData && focoData.valor && Array.isArray(focoData.valor.itens)) {
    itens = focoData.valor.itens;
  }

  // Fallback para modo demo / inicial se itens estiver vazio
  if (itens.length === 0) {
    if (focoData && focoData.estado === 'sem_dados') {
      const emptyMsg = document.createElement('div');
      emptyMsg.style.fontSize = '13px';
      emptyMsg.style.color = 'var(--text-secondary)';
      emptyMsg.style.marginTop = '12px';
      emptyMsg.textContent = 'Sem itens';
      container.appendChild(emptyMsg);
      return;
    }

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

    li.appendChild(spanText);
    list.appendChild(li);
  });

  container.appendChild(list);
}
