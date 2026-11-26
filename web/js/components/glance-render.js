import { abrirGlance } from './glance.js';
import { buscarDetalheServico, salvarPrivacidade } from '../api.js';

function createRenderIcon() {
  const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  svg.setAttribute('viewBox', '0 0 24 24');
  svg.setAttribute('width', '24');
  svg.setAttribute('height', '24');
  svg.innerHTML = `
    <path fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" d="M8 7c2.5 0 4.5 2 4.5 4.5v3c0 2.5 2 4.5 4.5 4.5s4.5-2 4.5-4.5-2-4.5-4.5-4.5h-9C5 10 3 12 3 14.5S5 19 7.5 19"/>
  `;
  return svg;
}

let logsRevelados = false;

export async function abrirGlanceRender() {
  try {
    const data = await buscarDetalheServico('render');

    const grid = document.createElement('div');
    grid.className = 'glance-split-grid';

    // Coluna esquerda (1/3): Lista de Serviços
    const servicosCard = document.createElement('div');
    servicosCard.className = 'glance-card-inner';

    const sTitle = document.createElement('div');
    sTitle.className = 'card-title';
    sTitle.textContent = 'SERVIÇOS';
    servicosCard.appendChild(sTitle);

    const sList = document.createElement('div');
    sList.className = 'glance-list-items';

    (data.servicos || []).forEach(s => {
      const row = document.createElement('div');
      row.className = 'glance-service-row';
      row.innerHTML = `
        <div style="display: flex; align-items: center; gap: 8px;">
          <span class="status-dot"></span>
          <span style="font-weight: 500; font-size: 13px;">${s.nome}</span>
        </div>
        <div style="font-size: 11px; color: var(--text-secondary); text-align: right;">
          <div>No ar</div>
          <div style="color: var(--text-muted);">${s.ultimo_deploy_em || ''}</div>
        </div>
      `;
      sList.appendChild(row);
    });

    servicosCard.appendChild(sList);
    grid.appendChild(servicosCard);

    // Coluna direita (2/3): Atividade (Timeline de deploys + Logs)
    const ativCard = document.createElement('div');
    ativCard.className = 'glance-card-inner';

    const ativTitle = document.createElement('div');
    ativTitle.className = 'card-title';
    ativTitle.textContent = 'ATIVIDADE RECENTE';
    ativCard.appendChild(ativTitle);

    // Timeline curta de deploys
    const depList = document.createElement('div');
    depList.style.display = 'flex';
    depList.style.flexDirection = 'column';
    depList.style.gap = '6px';
    depList.style.marginBottom = '6px';

    (data.deploys || []).forEach(d => {
      const depItem = document.createElement('div');
      depItem.style.display = 'flex';
      depItem.style.alignItems = 'center';
      depItem.style.gap = '8px';
      depItem.style.fontSize = '12px';
      depItem.innerHTML = `
        <span class="status-dot"></span>
        <span style="color: var(--text-primary);">Deploy concluído · <strong>${d.servico}</strong> · <span style="color: var(--text-secondary);">${d.em}</span></span>
      `;
      depList.appendChild(depItem);
    });
    ativCard.appendChild(depList);

    // Cabeçalho dos Logs com tag e botão de privacidade
    const logHeader = document.createElement('div');
    logHeader.style.display = 'flex';
    logHeader.style.justifyContent = 'space-between';
    logHeader.style.alignItems = 'center';
    logHeader.style.marginTop = '6px';

    const logChip = document.createElement('div');
    logChip.className = 'foco-tag-oculto';
    logChip.innerHTML = `
      <svg viewBox="0 0 24 24" width="12" height="12">
        <rect x="5" y="11" width="14" height="10" rx="2" fill="none" stroke="currentColor" stroke-width="2"/>
        <path d="M8 11V7a4 4 0 0 1 8 0v4" fill="none" stroke="currentColor" stroke-width="2"/>
      </svg>
      <span>${logsRevelados ? 'LOGS REVELADOS' : 'LOGS MASCARADOS'}</span>
    `;
    logHeader.appendChild(logChip);

    const btnLogToggle = document.createElement('button');
    btnLogToggle.className = 'btn-foco-toggle';
    btnLogToggle.type = 'button';
    btnLogToggle.textContent = logsRevelados ? 'MASCARAR' : 'REVELAR DADOS';
    logHeader.appendChild(btnLogToggle);
    ativCard.appendChild(logHeader);

    // Visualizador de logs
    const logBox = document.createElement('div');
    logBox.className = 'glance-log-box';

    function renderLogLines() {
      logBox.innerHTML = '';
      const logs = data.logs || [
        { hora: '11:28:14', nivel: 'info', mensagem: 'Serviço escutando na porta 8080' },
        { hora: '11:28:20', nivel: 'info', mensagem: 'Conexão com banco estabelecida (pool: 10)' },
        { hora: '11:28:45', nivel: 'info', mensagem: 'Health check OK 200 (12ms)' },
        { hora: '11:29:02', nivel: 'aviso', mensagem: 'cliente ***.***.***-34 tentou login sem MFA' },
        { hora: '11:29:15', nivel: 'info', mensagem: 'Webhook recebido de gateway de pagamento' },
        { hora: '11:29:33', nivel: 'info', mensagem: 'Job de limpeza executado (0 registros órfãos)' },
        { hora: '11:29:50', nivel: 'info', mensagem: 'Rota /api/estado consultada' },
        { hora: '11:30:00', nivel: 'info', mensagem: 'Métricas consolidadas com sucesso' }
      ];

      logs.forEach(l => {
        const line = document.createElement('div');
        line.className = 'log-line';

        let msg = l.mensagem;
        let isMasked = false;
        if (msg.includes('***')) {
          isMasked = true;
          if (logsRevelados) {
            msg = msg.replace('***.***.***-34', '543.892.108-34');
          }
        }

        line.innerHTML = `
          <span class="log-time tabular-nums">${l.hora}</span>
          <span class="log-level ${l.nivel}">${l.nivel}</span>
          <span class="log-msg">${msg}</span>
          ${isMasked && !logsRevelados ? '<span class="log-tag-mascarado">mascarado</span>' : ''}
        `;
        logBox.appendChild(line);
      });
    }

    renderLogLines();

    btnLogToggle.addEventListener('click', async () => {
      logsRevelados = !logsRevelados;
      btnLogToggle.textContent = logsRevelados ? 'MASCARAR' : 'REVELAR DADOS';
      logChip.querySelector('span').textContent = logsRevelados ? 'LOGS REVELADOS' : 'LOGS MASCARADOS';
      await salvarPrivacidade({ logs: logsRevelados });
      renderLogLines();
    });

    ativCard.appendChild(logBox);
    grid.appendChild(ativCard);

    abrirGlance({
      titulo: 'RENDER',
      subtitulo: data.subtitulo || '3 serviços no ar',
      iconeSvg: createRenderIcon(),
      status: 'ok',
      conteudoEl: grid
    });
  } catch (err) {
    console.error('Erro ao abrir glance do Render:', err);
  }
}
