import { abrirGlance } from './glance.js';

function createGitHubIcon() {
  const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  svg.setAttribute('viewBox', '0 0 24 24');
  svg.setAttribute('width', '24');
  svg.setAttribute('height', '24');
  svg.style.fill = 'currentColor';
  svg.innerHTML = `
    <path fill-rule="evenodd" clip-rule="evenodd" d="M12 2C6.477 2 2 6.484 2 12.017c0 4.425 2.865 8.18 6.839 9.504.5.092.682-.217.682-.483 0-.237-.008-.868-.013-1.703-2.782.605-3.369-1.343-3.369-1.343-.454-1.158-1.11-1.466-1.11-1.466-.908-.62.069-.608.069-.608 1.003.07 1.53 1.032 1.53 1.032.892 1.53 2.341 1.088 2.91.832.092-.647.35-1.088.636-1.338-2.22-.253-4.555-1.113-4.555-4.951 0-1.093.39-1.988 1.029-2.688-.103-.253-.446-1.272.098-2.65 0 0 .84-.27 2.75 1.026A9.564 9.564 0 0112 6.844c.85.004 1.705.115 2.504.337 1.909-1.296 2.747-1.027 2.747-1.027.546 1.379.202 2.398.1 2.651.64.7 1.028 1.595 1.028 2.688 0 3.848-2.339 4.695-4.566 4.943.359.309.678.92.678 1.855 0 1.338-.012 2.419-.012 2.747 0 .268.18.58.688.482A10.019 10.019 0 0022 12.017C22 6.484 17.522 2 12 2z"/>
  `;
  return svg;
}

export async function abrirGlanceGitHub() {
  try {
    const res = await fetch('./demo/github.json');
    if (!res.ok) throw new Error('Falha ao carregar demo/github.json');
    const data = await res.json();

    const grid = document.createElement('div');
    grid.className = 'glance-github-grid';

    // Coluna esquerda (2/3): Tabela de repositórios
    const tableWrap = document.createElement('div');
    tableWrap.className = 'glance-table-wrap';

    const table = document.createElement('table');
    table.className = 'glance-table';

    const thead = document.createElement('thead');
    thead.innerHTML = `
      <tr>
        <th>Repositório</th>
        <th>Branch</th>
        <th>Último push</th>
        <th>PRs</th>
        <th>CI</th>
      </tr>
    `;
    table.appendChild(thead);

    const tbody = document.createElement('tbody');
    (data.repos || []).forEach(r => {
      const tr = document.createElement('tr');

      let ciDotClass = 'status-dot';
      let ciText = r.ci;
      if (r.ci === 'falhou') {
        ciDotClass = 'status-dot error';
      } else if (r.ci === 'rodando') {
        ciDotClass = 'status-dot warn';
      }

      tr.innerHTML = `
        <td style="font-weight: 500;">${r.nome}</td>
        <td><span class="glance-badge-branch">${r.branch}</span></td>
        <td style="color: var(--text-secondary); font-size: 12px;">${r.ultimo_push_em}</td>
        <td class="tabular-nums" style="font-size: 12px;">${r.prs_abertos} PR${r.prs_abertos === 1 ? '' : 's'}</td>
        <td>
          <span style="display: inline-flex; align-items: center; gap: 6px; font-size: 12px;">
            <span class="${ciDotClass}"></span>
            <span>${ciText}</span>
          </span>
        </td>
      `;
      tbody.appendChild(tr);
    });
    table.appendChild(tbody);
    tableWrap.appendChild(table);
    grid.appendChild(tableWrap);

    // Coluna direita (1/3): PRs Abertos
    const prsCard = document.createElement('div');
    prsCard.className = 'glance-prs-card';

    const prsTitle = document.createElement('div');
    prsTitle.className = 'card-title';
    prsTitle.style.marginBottom = '4px';
    prsTitle.textContent = 'PRS ABERTOS';
    prsCard.appendChild(prsTitle);

    const prsList = document.createElement('div');
    prsList.className = 'glance-prs-list';

    (data.prs || []).forEach(p => {
      const item = document.createElement('div');
      item.className = 'glance-pr-item';

      let ciClass = 'status-dot';
      if (p.ci === 'falhou') ciClass = 'status-dot error';
      else if (p.ci === 'rodando') ciClass = 'status-dot warn';

      item.innerHTML = `
        <div class="glance-pr-title">${p.titulo}</div>
        <div class="glance-pr-meta">
          <span class="${ciClass}"></span>
          <span>${p.repo}</span>
          <span>·</span>
          <span>${p.aberto_em}</span>
        </div>
      `;
      prsList.appendChild(item);
    });

    prsCard.appendChild(prsList);
    grid.appendChild(prsCard);

    abrirGlance({
      titulo: 'GITHUB',
      subtitulo: 'Principais repositórios',
      iconeSvg: createGitHubIcon(),
      status: 'ok',
      conteudoEl: grid
    });
  } catch (err) {
    console.error('Erro ao abrir glance do GitHub:', err);
  }
}
