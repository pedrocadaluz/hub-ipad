import { abrirGlance } from './glance.js';
import { buscarDetalheServico, buscarTodosRepositoriosGitHub, salvarSelecaoRepositoriosGitHub } from '../api.js';

function createGitHubIcon() {
  const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  svg.setAttribute('viewBox', '0 0 24 24');
  svg.setAttribute('width', '24');
  svg.setAttribute('height', '24');
  svg.style.fill = 'currentColor';
  const path = document.createElementNS('http://www.w3.org/2000/svg', 'path');
  path.setAttribute('fill-rule', 'evenodd');
  path.setAttribute('clip-rule', 'evenodd');
  path.setAttribute('d', 'M12 2C6.477 2 2 6.484 2 12.017c0 4.425 2.865 8.18 6.839 9.504.5.092.682-.217.682-.483 0-.237-.008-.868-.013-1.703-2.782.605-3.369-1.343-3.369-1.343-.454-1.158-1.11-1.466-1.11-1.466-.908-.62.069-.608.069-.608 1.003.07 1.53 1.032 1.53 1.032.892 1.53 2.341 1.088 2.91.832.092-.647.35-1.088.636-1.338-2.22-.253-4.555-1.113-4.555-4.951 0-1.093.39-1.988 1.029-2.688-.103-.253-.446-1.272.098-2.65 0 0 .84-.27 2.75 1.026A9.564 9.564 0 0112 6.844c.85.004 1.705.115 2.504.337 1.909-1.296 2.747-1.027 2.747-1.027.546 1.379.202 2.398.1 2.651.64.7 1.028 1.595 1.028 2.688 0 3.848-2.339 4.695-4.566 4.943.359.309.678.92.678 1.855 0 1.338-.012 2.419-.012 2.747 0 .268.18.58.688.482A10.019 10.019 0 0022 12.017C22 6.484 17.522 2 12 2z');
  svg.appendChild(path);
  return svg;
}

function createLockIcon() {
  const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  svg.setAttribute('width', '12');
  svg.setAttribute('height', '12');
  svg.setAttribute('viewBox', '0 0 24 24');
  svg.setAttribute('fill', 'none');
  svg.setAttribute('stroke', 'currentColor');
  svg.setAttribute('stroke-width', '2');
  svg.setAttribute('stroke-linecap', 'round');
  svg.setAttribute('stroke-linejoin', 'round');
  svg.style.display = 'inline-block';
  svg.style.verticalAlign = 'middle';
  svg.style.color = 'var(--text-secondary)';
  svg.style.marginLeft = '6px';

  const rect = document.createElementNS('http://www.w3.org/2000/svg', 'rect');
  rect.setAttribute('x', '3');
  rect.setAttribute('y', '11');
  rect.setAttribute('width', '18');
  rect.setAttribute('height', '11');
  rect.setAttribute('rx', '2');
  rect.setAttribute('ry', '2');

  const path = document.createElementNS('http://www.w3.org/2000/svg', 'path');
  path.setAttribute('d', 'M7 11V7a5 5 0 0 1 10 0v4');

  svg.appendChild(rect);
  svg.appendChild(path);
  return svg;
}

export async function abrirGlanceGitHub() {
  try {
    let serviceData = await buscarDetalheServico('github');
    let allReposData = await buscarTodosRepositoriosGitHub();

    const grid = document.createElement('div');
    grid.className = 'glance-github-grid';

    // Coluna esquerda (2/3): Alterna entre Tabela de repositórios e Seletor
    const leftCard = document.createElement('div');
    leftCard.className = 'glance-table-wrap';

    // Painel 1: Tabela de repositórios
    const tableView = document.createElement('div');
    tableView.className = 'glance-repos-table-view';

    // Cabeçalho da tabela
    const tableHeader = document.createElement('div');
    tableHeader.className = 'glance-card-header';

    const tableTitle = document.createElement('div');
    tableTitle.className = 'card-title';
    tableTitle.textContent = 'REPOSITÓRIOS';
    tableHeader.appendChild(tableTitle);

    const btnAbrirSeletor = document.createElement('button');
    btnAbrirSeletor.type = 'button';
    btnAbrirSeletor.className = 'glance-outline-btn';
    btnAbrirSeletor.textContent = 'SELECIONAR REPOSITÓRIOS';
    tableHeader.appendChild(btnAbrirSeletor);

    tableView.appendChild(tableHeader);

    // Tabela e corpo
    const tableScrollWrap = document.createElement('div');
    tableScrollWrap.className = 'glance-table-scroll-wrap';

    const table = document.createElement('table');
    table.className = 'glance-table';

    const thead = document.createElement('thead');
    const theadTr = document.createElement('tr');
    ['Repositório', 'Branch', 'Último push', 'PRs', 'CI'].forEach(thText => {
      const th = document.createElement('th');
      th.textContent = thText;
      theadTr.appendChild(th);
    });
    thead.appendChild(theadTr);
    table.appendChild(thead);

    const tbody = document.createElement('tbody');
    table.appendChild(tbody);
    tableScrollWrap.appendChild(table);
    tableView.appendChild(tableScrollWrap);
    leftCard.appendChild(tableView);

    // Painel 2: Seletor de repositórios
    const selectorView = document.createElement('div');
    selectorView.className = 'glance-repos-selector-view';
    selectorView.style.display = 'none';

    // Cabeçalho do seletor
    const selectorHeader = document.createElement('div');
    selectorHeader.className = 'glance-selector-header';

    const selectorTitleWrap = document.createElement('div');
    selectorTitleWrap.style.display = 'flex';
    selectorTitleWrap.style.alignItems = 'center';
    selectorTitleWrap.style.justifyContent = 'space-between';
    selectorTitleWrap.style.width = '100%';

    const selectorTitle = document.createElement('div');
    selectorTitle.className = 'card-title';
    selectorTitle.textContent = 'SELECIONAR REPOSITÓRIOS';

    const counterSpan = document.createElement('span');
    counterSpan.className = 'glance-selector-counter';
    counterSpan.textContent = '0 selecionados';

    selectorTitleWrap.appendChild(selectorTitle);
    selectorTitleWrap.appendChild(counterSpan);
    selectorHeader.appendChild(selectorTitleWrap);

    // Aviso de limite de 30 repositórios
    const limitWarning = document.createElement('div');
    limitWarning.className = 'glance-selector-warning';
    limitWarning.textContent = 'Limite de 30 repositórios atingido.';
    limitWarning.style.display = 'none';
    selectorHeader.appendChild(limitWarning);

    // Barra de busca e ações rápidas
    const toolbar = document.createElement('div');
    toolbar.className = 'glance-selector-toolbar';

    const searchInput = document.createElement('input');
    searchInput.type = 'text';
    searchInput.className = 'glance-search-input';
    searchInput.placeholder = 'Buscar repositório por nome...';

    const toolbarActions = document.createElement('div');
    toolbarActions.className = 'glance-selector-actions';

    const btnSelectAll = document.createElement('button');
    btnSelectAll.type = 'button';
    btnSelectAll.className = 'glance-btn-xs';
    btnSelectAll.textContent = 'Selecionar todos';

    const btnClearAll = document.createElement('button');
    btnClearAll.type = 'button';
    btnClearAll.className = 'glance-btn-xs';
    btnClearAll.textContent = 'Limpar';

    toolbarActions.appendChild(btnSelectAll);
    toolbarActions.appendChild(btnClearAll);

    toolbar.appendChild(searchInput);
    toolbar.appendChild(toolbarActions);
    selectorHeader.appendChild(toolbar);

    selectorView.appendChild(selectorHeader);

    // Lista rolável de repositórios
    const repoListWrap = document.createElement('div');
    repoListWrap.className = 'glance-selector-list';
    selectorView.appendChild(repoListWrap);

    // Rodapé de ações (Cancelar / Concluir)
    const selectorFooter = document.createElement('div');
    selectorFooter.className = 'glance-selector-footer';

    const btnCancelar = document.createElement('button');
    btnCancelar.type = 'button';
    btnCancelar.className = 'glance-outline-btn';
    btnCancelar.textContent = 'Cancelar';

    const btnConcluir = document.createElement('button');
    btnConcluir.type = 'button';
    btnConcluir.className = 'glance-btn-primary';
    btnConcluir.textContent = 'Concluir';

    selectorFooter.appendChild(btnCancelar);
    selectorFooter.appendChild(btnConcluir);
    selectorView.appendChild(selectorFooter);

    leftCard.appendChild(selectorView);
    grid.appendChild(leftCard);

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
    prsCard.appendChild(prsList);
    grid.appendChild(prsCard);

    // Estado local da seleção
    const LIMITE_SELECAO = allReposData.limite_selecao || 30;
    let selectedSet = new Set();

    (allReposData.repos || []).forEach(r => {
      if (r.selecionado) {
        selectedSet.add(r.nome);
      }
    });

    if (selectedSet.size === 0 && (allReposData.repos || []).length > 0) {
      allReposData.repos.slice(0, 5).forEach(r => selectedSet.add(r.nome));
    }

    // Render seguro da tabela (sem innerHTML com dados de API)
    function renderTable(repos) {
      tbody.innerHTML = '';
      if (!repos || repos.length === 0) {
        const emptyTr = document.createElement('tr');
        const emptyTd = document.createElement('td');
        emptyTd.colSpan = 5;
        emptyTd.style.textAlign = 'center';
        emptyTd.style.color = 'var(--text-secondary)';
        emptyTd.style.padding = '32px 10px';
        emptyTd.textContent = 'Nenhum repositório selecionado. Toque em SELECIONAR REPOSITÓRIOS para escolher.';
        emptyTr.appendChild(emptyTd);
        tbody.appendChild(emptyTr);
        return;
      }

      repos.forEach(r => {
        const tr = document.createElement('tr');

        const tdNome = document.createElement('td');
        tdNome.style.fontWeight = '500';
        tdNome.textContent = r.nome || '';

        const tdBranch = document.createElement('td');
        const branchBadge = document.createElement('span');
        branchBadge.className = 'glance-badge-branch';
        branchBadge.textContent = r.branch || 'main';
        tdBranch.appendChild(branchBadge);

        const tdPush = document.createElement('td');
        tdPush.style.color = 'var(--text-secondary)';
        tdPush.style.fontSize = '12px';
        tdPush.textContent = r.ultimo_push_em || '';

        const prsQtd = r.prs_abertos !== undefined ? r.prs_abertos : 0;
        const tdPrs = document.createElement('td');
        tdPrs.className = 'tabular-nums';
        tdPrs.style.fontSize = '12px';
        tdPrs.textContent = `${prsQtd} PR${prsQtd === 1 ? '' : 's'}`;

        let ciDotClass = 'status-dot';
        let ciText = r.ci || 'verde';
        if (r.ci === 'falhou') {
          ciDotClass = 'status-dot error';
        } else if (r.ci === 'rodando') {
          ciDotClass = 'status-dot warn';
        }

        const tdCi = document.createElement('td');
        const ciWrap = document.createElement('span');
        ciWrap.style.display = 'inline-flex';
        ciWrap.style.alignItems = 'center';
        ciWrap.style.gap = '6px';
        ciWrap.style.fontSize = '12px';

        const ciDot = document.createElement('span');
        ciDot.className = ciDotClass;

        const ciSpan = document.createElement('span');
        ciSpan.textContent = ciText;

        ciWrap.appendChild(ciDot);
        ciWrap.appendChild(ciSpan);
        tdCi.appendChild(ciWrap);

        tr.appendChild(tdNome);
        tr.appendChild(tdBranch);
        tr.appendChild(tdPush);
        tr.appendChild(tdPrs);
        tr.appendChild(tdCi);

        tbody.appendChild(tr);
      });
    }

    // Render seguro da lista de PRs abertos
    function renderPrs(prs) {
      prsList.innerHTML = '';
      if (!prs || prs.length === 0) {
        const emptyDiv = document.createElement('div');
        emptyDiv.style.color = 'var(--text-secondary)';
        emptyDiv.style.fontSize = '12px';
        emptyDiv.style.padding = '16px 0';
        emptyDiv.textContent = 'Nenhum PR aberto nos repositórios selecionados.';
        prsList.appendChild(emptyDiv);
        return;
      }

      prs.forEach(p => {
        const item = document.createElement('div');
        item.className = 'glance-pr-item';

        const titleDiv = document.createElement('div');
        titleDiv.className = 'glance-pr-title';
        titleDiv.textContent = p.titulo || '';

        const metaDiv = document.createElement('div');
        metaDiv.className = 'glance-pr-meta';

        let ciClass = 'status-dot';
        if (p.ci === 'falhou') ciClass = 'status-dot error';
        else if (p.ci === 'rodando') ciClass = 'status-dot warn';

        const ciDot = document.createElement('span');
        ciDot.className = ciClass;

        const repoSpan = document.createElement('span');
        repoSpan.textContent = p.repo || '';

        const sepSpan = document.createElement('span');
        sepSpan.textContent = '·';

        const dateSpan = document.createElement('span');
        dateSpan.textContent = p.aberto_em || '';

        metaDiv.appendChild(ciDot);
        metaDiv.appendChild(repoSpan);
        metaDiv.appendChild(sepSpan);
        metaDiv.appendChild(dateSpan);

        item.appendChild(titleDiv);
        item.appendChild(metaDiv);
        prsList.appendChild(item);
      });
    }

    // Render inicial
    renderTable(serviceData.repos || []);
    renderPrs(serviceData.prs || []);

    function updateCounter() {
      const total = (allReposData.repos || []).length;
      counterSpan.textContent = `${selectedSet.size} de ${total} selecionados`;
      if (selectedSet.size >= LIMITE_SELECAO) {
        limitWarning.style.display = 'block';
        counterSpan.style.color = 'var(--status-warn)';
      } else {
        limitWarning.style.display = 'none';
        counterSpan.style.color = 'var(--text-secondary)';
      }
    }

    function renderSelectorItems() {
      repoListWrap.innerHTML = '';
      const filter = (searchInput.value || '').trim().toLowerCase();
      const repos = allReposData.repos || [];

      const filtered = repos.filter(r => {
        if (!filter) return true;
        return r.nome.toLowerCase().includes(filter);
      });

      if (filtered.length === 0) {
        const emptyNotice = document.createElement('div');
        emptyNotice.className = 'glance-selector-empty';
        emptyNotice.textContent = 'Nenhum repositório encontrado com esse termo.';
        repoListWrap.appendChild(emptyNotice);
        return;
      }

      filtered.forEach(r => {
        const isSelected = selectedSet.has(r.nome);
        const itemLabel = document.createElement('label');
        itemLabel.className = 'glance-repo-item' + (isSelected ? ' is-selected' : '');

        const checkbox = document.createElement('input');
        checkbox.type = 'checkbox';
        checkbox.className = 'glance-repo-checkbox';
        checkbox.checked = isSelected;

        if (!isSelected && selectedSet.size >= LIMITE_SELECAO) {
          checkbox.disabled = true;
          itemLabel.classList.add('is-disabled');
        }

        checkbox.addEventListener('change', () => {
          if (checkbox.checked) {
            if (selectedSet.size < LIMITE_SELECAO) {
              selectedSet.add(r.nome);
              itemLabel.classList.add('is-selected');
            } else {
              checkbox.checked = false;
            }
          } else {
            selectedSet.delete(r.nome);
            itemLabel.classList.remove('is-selected');
          }
          updateCounter();
          renderSelectorItems();
        });

        const infoDiv = document.createElement('div');
        infoDiv.className = 'glance-repo-info';

        const nameRow = document.createElement('div');
        nameRow.className = 'glance-repo-name-row';

        const nameSpan = document.createElement('span');
        nameSpan.className = 'glance-repo-name';
        nameSpan.textContent = r.nome;
        nameRow.appendChild(nameSpan);

        if (r.privado) {
          nameRow.appendChild(createLockIcon());

          const privBadge = document.createElement('span');
          privBadge.className = 'glance-repo-priv-badge';
          privBadge.textContent = 'privado';
          nameRow.appendChild(privBadge);
        }

        const metaRow = document.createElement('div');
        metaRow.className = 'glance-repo-meta-row';
        metaRow.textContent = `último push ${r.ultimo_push_em || 'recentemente'}`;

        infoDiv.appendChild(nameRow);
        infoDiv.appendChild(metaRow);

        itemLabel.appendChild(checkbox);
        itemLabel.appendChild(infoDiv);
        repoListWrap.appendChild(itemLabel);
      });
    }

    let initialSelectedState = new Set(selectedSet);

    btnAbrirSeletor.addEventListener('click', () => {
      initialSelectedState = new Set(selectedSet);
      tableView.style.display = 'none';
      selectorView.style.display = 'flex';
      searchInput.value = '';
      updateCounter();
      renderSelectorItems();
      setTimeout(() => searchInput.focus(), 50);
    });

    btnCancelar.addEventListener('click', () => {
      selectedSet = new Set(initialSelectedState);
      selectorView.style.display = 'none';
      tableView.style.display = 'block';
    });

    btnSelectAll.addEventListener('click', () => {
      const filter = (searchInput.value || '').trim().toLowerCase();
      const repos = allReposData.repos || [];
      const targets = repos.filter(r => !filter || r.nome.toLowerCase().includes(filter));

      for (let i = 0; i < targets.length; i++) {
        if (selectedSet.size >= LIMITE_SELECAO) break;
        selectedSet.add(targets[i].nome);
      }
      updateCounter();
      renderSelectorItems();
    });

    btnClearAll.addEventListener('click', () => {
      const filter = (searchInput.value || '').trim().toLowerCase();
      if (!filter) {
        selectedSet.clear();
      } else {
        const repos = allReposData.repos || [];
        repos.filter(r => r.nome.toLowerCase().includes(filter)).forEach(r => selectedSet.delete(r.nome));
      }
      updateCounter();
      renderSelectorItems();
    });

    searchInput.addEventListener('input', () => {
      renderSelectorItems();
    });

    btnConcluir.addEventListener('click', async () => {
      btnConcluir.disabled = true;
      btnConcluir.textContent = 'Salvando...';

      if (selectedSet.size === 0 && (allReposData.repos || []).length > 0) {
        allReposData.repos.slice(0, 5).forEach(r => selectedSet.add(r.nome));
      }

      const listaSelecionada = Array.from(selectedSet);
      await salvarSelecaoRepositoriosGitHub(listaSelecionada);

      (allReposData.repos || []).forEach(r => {
        r.selecionado = selectedSet.has(r.nome);
      });

      try {
        serviceData = await buscarDetalheServico('github');
        renderTable(serviceData.repos || []);
        renderPrs(serviceData.prs || []);
      } catch (e) {
        console.warn('Erro ao atualizar dados do GitHub após seleção:', e);
      }

      btnConcluir.disabled = false;
      btnConcluir.textContent = 'Concluir';
      selectorView.style.display = 'none';
      tableView.style.display = 'block';
    });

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
