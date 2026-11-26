/**
 * ServicesWidget: 4 cartões de serviços (GitHub, Render, Supabase, Vercel)
 * Logos monocromáticos em SVG puro sem arquivos de terceiros.
 */

function createServiceLogo(id) {
  const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  svg.setAttribute('viewBox', '0 0 24 24');
  svg.setAttribute('width', '22');
  svg.setAttribute('height', '22');
  svg.style.fill = 'currentColor';

  if (id === 'github') {
    // Silhueta GitHub
    svg.innerHTML = `
      <path fill-rule="evenodd" clip-rule="evenodd" d="M12 2C6.477 2 2 6.484 2 12.017c0 4.425 2.865 8.18 6.839 9.504.5.092.682-.217.682-.483 0-.237-.008-.868-.013-1.703-2.782.605-3.369-1.343-3.369-1.343-.454-1.158-1.11-1.466-1.11-1.466-.908-.62.069-.608.069-.608 1.003.07 1.53 1.032 1.53 1.032.892 1.53 2.341 1.088 2.91.832.092-.647.35-1.088.636-1.338-2.22-.253-4.555-1.113-4.555-4.951 0-1.093.39-1.988 1.029-2.688-.103-.253-.446-1.272.098-2.65 0 0 .84-.27 2.75 1.026A9.564 9.564 0 0112 6.844c.85.004 1.705.115 2.504.337 1.909-1.296 2.747-1.027 2.747-1.027.546 1.379.202 2.398.1 2.651.64.7 1.028 1.595 1.028 2.688 0 3.848-2.339 4.695-4.566 4.943.359.309.678.92.678 1.855 0 1.338-.012 2.419-.012 2.747 0 .268.18.58.688.482A10.019 10.019 0 0022 12.017C22 6.484 17.522 2 12 2z"/>
    `;
  } else if (id === 'render') {
    // Traço / laço duplo do Render
    svg.setAttribute('viewBox', '0 0 24 24');
    svg.innerHTML = `
      <path fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" d="M8 7c2.5 0 4.5 2 4.5 4.5v3c0 2.5 2 4.5 4.5 4.5s4.5-2 4.5-4.5-2-4.5-4.5-4.5h-9C5 10 3 12 3 14.5S5 19 7.5 19"/>
    `;
  } else if (id === 'supabase') {
    // Relâmpago / angular Supabase
    svg.innerHTML = `
      <path d="M12.9 2.1c-.5-.4-1.3-.1-1.4.6l-2.6 10c-.1.4.2.8.6.8h6.2c.6 0 .9.7.5 1.1l-7.7 8.1c-.6.6-1.5-.1-1.1-.9l3.3-8.8c.1-.4-.2-.8-.6-.8H4.6c-.6 0-.9-.7-.5-1.1l8.3-9z"/>
    `;
  } else if (id === 'vercel') {
    // Triângulo Vercel
    svg.innerHTML = `
      <path d="M12 4L21 20H3L12 4Z"/>
    `;
  }
  return svg;
}

export function renderServicesWidget(container, servicosData, onSelect) {
  if (!container) return;
  container.innerHTML = '';

  const servicos = (servicosData && servicosData.valor) || [
    { id: 'github', nome: 'GitHub', status: 'ok', resumo: '2 PRs abertos · CI verde' },
    { id: 'render', nome: 'Render', status: 'ok', resumo: '3 serviços no ar · deploy há 2 h' },
    { id: 'supabase', nome: 'Supabase', status: 'aviso', resumo: '1 aviso de segurança' },
    { id: 'vercel', nome: 'Vercel', status: 'ok', resumo: 'Último deploy há 1 dia' }
  ];

  servicos.forEach(s => {
    const card = document.createElement('div');
    card.className = 'card-panel service-card';
    card.dataset.service = s.id;

    // Linha superior: Logo + Nome + Ponto de Status
    const top = document.createElement('div');
    top.className = 'service-top';

    const logo = document.createElement('div');
    logo.className = 'service-logo';
    logo.appendChild(createServiceLogo(s.id));
    top.appendChild(logo);

    const name = document.createElement('span');
    name.className = 'service-name';
    name.textContent = s.nome;
    top.appendChild(name);

    const dot = document.createElement('span');
    dot.className = 'status-dot';
    if (s.status === 'aviso') dot.classList.add('warn');
    else if (s.status === 'erro') dot.classList.add('error');
    top.appendChild(dot);

    card.appendChild(top);

    // Linha inferior: Resumo em caixa alta pequena
    const summary = document.createElement('div');
    summary.className = 'service-summary';
    summary.textContent = s.resumo;
    card.appendChild(summary);

    card.addEventListener('click', () => {
      if (typeof onSelect === 'function') onSelect(s.id);
    });

    container.appendChild(card);
  });
}
