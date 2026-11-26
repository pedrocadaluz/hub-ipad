import { abrirGlance } from './glance.js';
import { buscarDetalheServico, buscarPrivacidade, salvarPrivacidade } from '../api.js';
import { formatarDuracao } from '../format.js';

function createVercelIcon() {
  const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  svg.setAttribute('viewBox', '0 0 24 24');
  svg.setAttribute('width', '24');
  svg.setAttribute('height', '24');
  svg.setAttribute('fill', 'currentColor');
  const path = document.createElementNS('http://www.w3.org/2000/svg', 'path');
  path.setAttribute('d', 'M12 1L24 22H0L12 1Z');
  svg.appendChild(path);
  return svg;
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

export async function abrirGlanceVercel() {
  try {
    let data = await buscarDetalheServico('vercel');
    const privacidade = await buscarPrivacidade();
    let logsRevelados = !!privacidade.logs;

    const grid = document.createElement('div');
    grid.className = 'glance-split-equal';

    // Coluna esquerda (1/2): Histórico de Deploys
    const depCard = document.createElement('div');
    depCard.className = 'glance-card-inner';

    const depTitle = document.createElement('div');
    depTitle.className = 'card-title';
    depTitle.textContent = 'HISTÓRICO DE DEPLOYS';
    depCard.appendChild(depTitle);

    const depList = document.createElement('div');
    depList.className = 'glance-list-items';

    (data.deploys || []).forEach(d => {
      const row = document.createElement('div');
      row.className = 'glance-deploy-row';

      let stateTag = 'PRONTO';
      let stateColor = 'var(--status-ok)';
      let stateBg = 'rgba(111, 165, 122, 0.15)';
      if (d.estado === 'erro') {
        stateTag = 'ERRO';
        stateColor = 'var(--status-error)';
        stateBg = 'rgba(200, 80, 62, 0.15)';
      } else if (d.estado === 'construindo') {
        stateTag = 'CONSTRUINDO';
        stateColor = 'var(--status-warn)';
        stateBg = 'rgba(232, 163, 74, 0.15)';
      }

      const topRow = document.createElement('div');
      topRow.style.display = 'flex';
      topRow.style.alignItems = 'center';
      topRow.style.justifyContent = 'space-between';
      topRow.style.width = '100%';

      const leftTop = document.createElement('div');
      leftTop.style.display = 'flex';
      leftTop.style.alignItems = 'center';
      leftTop.style.gap = '8px';

      const tagSpan = document.createElement('span');
      tagSpan.style.fontSize = '10px';
      tagSpan.style.fontWeight = '700';
      tagSpan.style.padding = '2px 5px';
      tagSpan.style.borderRadius = '3px';
      tagSpan.style.backgroundColor = stateBg;
      tagSpan.style.color = stateColor;
      tagSpan.style.textTransform = 'uppercase';
      tagSpan.textContent = stateTag;

      const branchBadge = document.createElement('span');
      branchBadge.className = 'glance-badge-branch';
      branchBadge.textContent = d.branch || 'main';

      leftTop.appendChild(tagSpan);
      leftTop.appendChild(branchBadge);

      const dateSpan = document.createElement('span');
      dateSpan.style.fontSize = '11px';
      dateSpan.style.color = 'var(--text-secondary)';
      dateSpan.textContent = d.em || '';

      topRow.appendChild(leftTop);
      topRow.appendChild(dateSpan);

      const msgDiv = document.createElement('div');
      msgDiv.style.fontSize = '13px';
      msgDiv.style.fontWeight = '500';
      msgDiv.style.color = 'var(--text-primary)';
      msgDiv.style.marginTop = '2px';
      msgDiv.textContent = d.mensagem || '';

      const durDiv = document.createElement('div');
      durDiv.style.fontSize = '11px';
      durDiv.style.color = 'var(--text-muted)';
      durDiv.style.fontFamily = 'var(--font-mono)';
      durDiv.textContent = `Duração: ${formatarDuracao(d.duracao_s)}`;

      row.appendChild(topRow);
      row.appendChild(msgDiv);
      row.appendChild(durDiv);
      depList.appendChild(row);
    });

    depCard.appendChild(depList);
    grid.appendChild(depCard);

    // Coluna direita (1/2): Log de Build
    const logCard = document.createElement('div');
    logCard.className = 'glance-card-inner';

    const logTitle = document.createElement('div');
    logTitle.className = 'card-title';
    logTitle.textContent = 'LOG DE BUILD';
    logCard.appendChild(logTitle);

    const logBox = document.createElement('div');
    logBox.className = 'glance-log-box';

    function renderBuildLogs() {
      logBox.innerHTML = '';

      // Se logs de build forem null/privados
      if (data.log_build === null || data.log_build === undefined) {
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
        msg.textContent = 'Logs de build ocultos por privacidade.';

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
            data = await buscarDetalheServico('vercel');
          } catch (_) {}
          renderBuildLogs();
        });

        privateWrap.appendChild(icon);
        privateWrap.appendChild(msg);
        privateWrap.appendChild(btnRevelar);
        logBox.appendChild(privateWrap);
        return;
      }

      // Se logs forem lista vazia devolvida pela API
      if (Array.isArray(data.log_build) && data.log_build.length === 0) {
        const emptyMsg = document.createElement('div');
        emptyMsg.style.fontSize = '12px';
        emptyMsg.style.color = 'var(--text-secondary)';
        emptyMsg.style.textAlign = 'center';
        emptyMsg.style.padding = '32px 16px';
        emptyMsg.textContent = 'Nenhum registro de log de build disponível.';
        logBox.appendChild(emptyMsg);
        return;
      }

      // Renderiza logs de build que a API devolver (sem logs fictícios)
      (data.log_build || []).forEach(l => {
        const line = document.createElement('div');
        line.className = 'log-line';

        const timeSpan = document.createElement('span');
        timeSpan.className = 'log-time tabular-nums';
        timeSpan.textContent = l.hora || '';

        const msgSpan = document.createElement('span');
        msgSpan.className = 'log-msg';
        if (l.mensagem && l.mensagem.includes('concluído')) {
          msgSpan.style.color = 'var(--status-ok)';
        } else {
          msgSpan.style.color = 'var(--text-primary)';
        }
        msgSpan.textContent = l.mensagem || '';

        line.appendChild(timeSpan);
        line.appendChild(msgSpan);
        logBox.appendChild(line);
      });
    }

    renderBuildLogs();
    logCard.appendChild(logBox);
    grid.appendChild(logCard);

    abrirGlance({
      titulo: 'VERCEL',
      subtitulo: data.subtitulo || 'Deploys e logs de build',
      iconeSvg: createVercelIcon(),
      status: 'ok',
      conteudoEl: grid
    });
  } catch (err) {
    console.error('Erro ao abrir glance da Vercel:', err);
  }
}
