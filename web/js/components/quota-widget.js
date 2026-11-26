import { ProgressBar } from './bars.js';

/**
 * Cria ícone SVG vetorial minimalista para cada provedor
 */
function createProviderIcon(id) {
  const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  svg.setAttribute('viewBox', '0 0 28 28');
  svg.setAttribute('width', '28');
  svg.setAttribute('height', '28');

  if (id === 'claude') {
    // Espiral / círculos concêntricos terracota
    svg.innerHTML = `
      <circle cx="14" cy="14" r="11" fill="none" stroke="#E8833A" stroke-width="1.75" opacity="0.4"/>
      <circle cx="14" cy="14" r="7.5" fill="none" stroke="#E8833A" stroke-width="2"/>
      <circle cx="14" cy="14" r="3.5" fill="#E8833A"/>
    `;
  } else if (id === 'codex') {
    // Círculos concêntricos verdes
    svg.innerHTML = `
      <circle cx="14" cy="14" r="11" fill="none" stroke="#6FA57A" stroke-width="1.75" opacity="0.35"/>
      <circle cx="14" cy="14" r="7.5" fill="none" stroke="#6FA57A" stroke-width="2"/>
      <circle cx="14" cy="14" r="3.5" fill="none" stroke="#6FA57A" stroke-width="1.75"/>
    `;
  } else if (id === 'antigravity') {
    // Órbita / anel azul-ardósia
    svg.innerHTML = `
      <circle cx="14" cy="14" r="11" fill="none" stroke="#6D8FA3" stroke-width="1.75" opacity="0.35"/>
      <ellipse cx="14" cy="14" rx="8" ry="5.5" fill="none" stroke="#6D8FA3" stroke-width="2" transform="rotate(-25 14 14)"/>
      <circle cx="14" cy="14" r="3.5" fill="#6D8FA3"/>
    `;
  } else {
    // Ícone de lista / menu para Outras Cotas
    svg.setAttribute('viewBox', '0 0 24 24');
    svg.setAttribute('width', '22');
    svg.setAttribute('height', '22');
    svg.innerHTML = `
      <line x1="3" y1="6" x2="21" y2="6" stroke="#8C8279" stroke-width="1.75" stroke-linecap="round"/>
      <line x1="3" y1="12" x2="21" y2="12" stroke="#8C8279" stroke-width="1.75" stroke-linecap="round"/>
      <line x1="3" y1="18" x2="21" y2="18" stroke="#8C8279" stroke-width="1.75" stroke-linecap="round"/>
    `;
  }
  return svg;
}

/**
 * Renderiza o painel "COTAS DE IA"
 */
export function renderQuotaWidget(container, cotasData, onSelect) {
  if (!container) return;
  container.innerHTML = '';

  const title = document.createElement('div');
  title.className = 'card-title';
  title.textContent = 'COTAS DE IA';
  container.appendChild(title);

  const list = document.createElement('div');
  list.className = 'cotas-list';

  const provedores = (cotasData && cotasData.valor && cotasData.valor.provedores) || [];
  const outras = (cotasData && cotasData.valor && cotasData.valor.outras) || { rotulo: 'GPT, Gemini, Fable e outras' };

  provedores.forEach(p => {
    const row = document.createElement('div');
    row.className = 'cota-row';
    row.dataset.id = p.id;

    // Ícone
    const iconWrap = document.createElement('div');
    iconWrap.className = 'cota-icon';
    iconWrap.appendChild(createProviderIcon(p.id));
    row.appendChild(iconWrap);

    // Título e subtítulo
    const info = document.createElement('div');
    info.className = 'cota-info';
    const name = document.createElement('div');
    name.className = 'cota-name';
    name.textContent = p.nome;
    const sub = document.createElement('div');
    sub.className = 'cota-sub';
    sub.textContent = p.rotulo || 'Janela de sessão';
    info.appendChild(name);
    info.appendChild(sub);
    row.appendChild(info);

    // Barra de progresso contínua
    const barTrack = document.createElement('div');
    barTrack.className = 'cota-bar-track';

    let barColor = 'var(--status-ok)';
    if (p.id === 'claude') barColor = 'var(--cota-claude)';
    else if (p.id === 'codex') barColor = 'var(--cota-codex)';
    else if (p.id === 'antigravity') barColor = 'var(--status-ok)';

    const isAvailable = p.estado === 'ok';
    const barFill = document.createElement('div');
    barFill.className = 'cota-bar-fill';
    barFill.style.backgroundColor = barColor;
    barFill.style.width = isAvailable ? `${Math.max(0, Math.min(100, p.pct))}%` : '0%';
    barTrack.appendChild(barFill);
    row.appendChild(barTrack);

    // Percentual ou Indisponível
    const val = document.createElement('div');
    val.className = 'cota-val tabular-nums';
    if (!isAvailable) {
      val.textContent = 'indisponível';
      val.style.fontSize = '11px';
      val.style.width = 'auto';
      val.style.color = 'var(--text-secondary)';
    } else {
      val.textContent = `${p.pct}%`;
    }
    row.appendChild(val);

    // Seta
    const arrow = document.createElement('div');
    arrow.className = 'cota-arrow';
    arrow.textContent = '›';
    row.appendChild(arrow);

    row.addEventListener('click', () => {
      if (typeof onSelect === 'function') onSelect(p.id);
    });

    list.appendChild(row);
  });

  // Linha "OUTRAS COTAS"
  const rowOutras = document.createElement('div');
  rowOutras.className = 'cota-outras';
  rowOutras.dataset.id = 'outras';

  const outrasIcon = document.createElement('div');
  outrasIcon.className = 'cota-outras-icon';
  outrasIcon.appendChild(createProviderIcon('outras'));
  rowOutras.appendChild(outrasIcon);

  const outrasInfo = document.createElement('div');
  outrasInfo.className = 'cota-outras-info';
  const outrasTitle = document.createElement('div');
  outrasTitle.className = 'cota-outras-title';
  outrasTitle.textContent = 'OUTRAS COTAS';
  const outrasDesc = document.createElement('div');
  outrasDesc.className = 'cota-outras-desc';
  outrasDesc.textContent = outras.rotulo || 'GPT, Gemini, Fable e outras';
  outrasInfo.appendChild(outrasTitle);
  outrasInfo.appendChild(outrasDesc);
  rowOutras.appendChild(outrasInfo);

  const outrasArrow = document.createElement('div');
  outrasArrow.className = 'cota-arrow';
  outrasArrow.textContent = '›';
  rowOutras.appendChild(outrasArrow);

  rowOutras.addEventListener('click', () => {
    if (typeof onSelect === 'function') onSelect('outras');
  });

  list.appendChild(rowOutras);
  container.appendChild(list);
}
