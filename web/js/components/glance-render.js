import { abrirGlance } from './glance.js';
import { buscarDetalheServico, buscarPrivacidade, salvarPrivacidade } from '../api.js';

function createRenderIcon() {
  const img = document.createElement('img');
  img.src = 'img/render.png';
  img.alt = 'Render';
  img.style.width = '24px';
  img.style.height = '24px';
  img.style.objectFit = 'contain';
  return img;
}

function createLockSvg() {
  const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  svg.setAttribute('viewBox', '0 0 24 24');
  svg.setAttribute('width', '24');
  svg.setAttribute('height', '24');
  svg.setAttribute('fill', 'none');
  svg.setAttribute('stroke', 'currentColor');
  svg.setAttribute('stroke-width', '2');
  svg.setAttribute('stroke-linecap', 'round');
  svg.setAttribute('stroke-linejoin', 'round');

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

export async function abrirGlanceRender() {
  try {
    let data = await buscarDetalheServico('render');
    const privacidade = await buscarPrivacidade();
    let logsRevelados = !!privacidade.logs;

    const grid = document.createElement('div');
    grid.className = 'glance-split-grid';

    // Coluna esquerda (1/3): Lista de serviços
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

      const left = document.createElement('div');
      left.style.display = 'flex';
      left.style.alignItems = 'center';
      left.style.gap = '8px';

      const dot = document.createElement('span');
      dot.className = 'status-dot';
      const name = document.createElement('span');
      name.style.fontWeight = '500';
      name.style.fontSize = '13px';
      name.textContent = s.nome || '';

      left.appendChild(dot);
      left.appendChild(name);

      const right = document.createElement('div');
      right.style.fontSize = '11px';
      right.style.color = 'var(--text-secondary)';
      right.style.textAlign = 'right';

      const statusText = document.createElement('div');
      statusText.textContent = 'No ar';

      const dateText = document.createElement('div');
      dateText.style.color = 'var(--text-muted)';
      dateText.textContent = s.ultimo_deploy_em || '';

      right.appendChild(statusText);
      right.appendChild(dateText);

      row.appendChild(left);
      row.appendChild(right);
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

      const dot = document.createElement('span');
      dot.className = 'status-dot';

      const desc = document.createElement('span');
      desc.style.color = 'var(--text-primary)';

      const prefix = document.createTextNode('Deploy concluído · ');
      const strong = document.createElement('strong');
      strong.textContent = d.servico || '';
      const sep = document.createTextNode(' · ');
      const dateSpan = document.createElement('span');
      dateSpan.style.color = 'var(--text-secondary)';
      dateSpan.textContent = d.em || '';

      desc.appendChild(prefix);
      desc.appendChild(strong);
      desc.appendChild(sep);
      desc.appendChild(dateSpan);

      depItem.appendChild(dot);
      depItem.appendChild(desc);
      depList.appendChild(depItem);
    });
    ativCard.appendChild(depList);

    // Cabeçalho dos Logs
    const logHeader = document.createElement('div');
    logHeader.style.display = 'flex';
    logHeader.style.justifyContent = 'space-between';
    logHeader.style.alignItems = 'center';
    logHeader.style.marginTop = '6px';

    const logTitle = document.createElement('div');
    logTitle.className = 'card-title';
    logTitle.textContent = 'LOGS';
    logHeader.appendChild(logTitle);

    ativCard.appendChild(logHeader);

    // Container visualizador de logs
    const logBox = document.createElement('div');
    logBox.className = 'glance-log-box';

    function renderLogSection() {
      logBox.innerHTML = '';

      // Se logs forem null/indisponíveis por privacidade
      if (data.logs === null || data.logs === undefined) {
        const privateWrap = document.createElement('div');
        privateWrap.style.display = 'flex';
        privateWrap.style.flexDirection = 'column';
        privateWrap.style.alignItems = 'center';
        privateWrap.style.justifyContent = 'center';
        privateWrap.style.gap = '10px';
        privateWrap.style.padding = '32px 16px';
        privateWrap.style.textAlign = 'center';

        const icon = createLockSvg();
        icon.style.color = 'var(--text-secondary)';

        const msg = document.createElement('div');
        msg.style.fontSize = '12px';
        msg.style.color = 'var(--text-secondary)';
        msg.textContent = 'Logs ocultos por privacidade nesta sessão.';

        const btnRevelar = document.createElement('button');
        btnRevelar.type = 'button';
        btnRevelar.className = 'glance-btn-primary';
        btnRevelar.textContent = 'Revelar logs';

        btnRevelar.addEventListener('click', async () => {
          btnRevelar.disabled = true;
          btnRevelar.textContent = 'Revelando...';
          await salvarPrivacidade({ logs: true });
          logsRevelados = true;
          try {
            data = await buscarDetalheServico('render');
          } catch (_) {}
          renderLogSection();
        });

        privateWrap.appendChild(icon);
        privateWrap.appendChild(msg);
        privateWrap.appendChild(btnRevelar);
        logBox.appendChild(privateWrap);
        return;
      }

      // Se logs forem uma lista vazia devolvida pela API
      if (Array.isArray(data.logs) && data.logs.length === 0) {
        const emptyMsg = document.createElement('div');
        emptyMsg.style.fontSize = '12px';
        emptyMsg.style.color = 'var(--text-secondary)';
        emptyMsg.style.textAlign = 'center';
        emptyMsg.style.padding = '32px 16px';
        emptyMsg.textContent = 'Nenhum registro de log disponível no período.';
        logBox.appendChild(emptyMsg);
        return;
      }

      // Renderiza logs que a API devolver (sem logs fictícios)
      (data.logs || []).forEach(l => {
        const line = document.createElement('div');
        line.className = 'log-line';

        const timeSpan = document.createElement('span');
        timeSpan.className = 'log-time tabular-nums';
        timeSpan.textContent = l.hora || '';

        const levelSpan = document.createElement('span');
        levelSpan.className = `log-level ${l.nivel || 'info'}`;
        levelSpan.textContent = l.nivel || 'info';

        const msgSpan = document.createElement('span');
        msgSpan.className = 'log-msg';
        msgSpan.textContent = l.mensagem || '';

        line.appendChild(timeSpan);
        line.appendChild(levelSpan);
        line.appendChild(msgSpan);
        logBox.appendChild(line);
      });
    }

    renderLogSection();
    ativCard.appendChild(logBox);
    grid.appendChild(ativCard);

    abrirGlance({
      titulo: 'RENDER',
      subtitulo: data.subtitulo || 'Serviços em nuvem',
      iconeSvg: createRenderIcon(),
      status: 'ok',
      conteudoEl: grid
    });
  } catch (err) {
    console.error('Erro ao abrir glance do Render:', err);
  }
}
