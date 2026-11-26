import { CircularGauge } from './gauge.js';
import { Sparkline } from './sparkline.js';
import { ProgressBar } from './bars.js';

/**
 * Retorna cor semântica baseada no percentual de carga
 */
export function getStatusColor(pct, warn = 75, error = 90) {
  if (pct >= error) return 'var(--status-error)';
  if (pct >= warn) return 'var(--status-warn)';
  return 'var(--status-ok)';
}

/**
 * Cartão CPU
 */
export function renderCPU(container, cpu) {
  if (!container) return;
  container.innerHTML = '';

  const pct = cpu && cpu.pct !== undefined ? cpu.pct : 0;
  const cor = getStatusColor(pct);
  const historico = (cpu && cpu.historico) || [];

  const title = document.createElement('div');
  title.className = 'card-title';
  title.textContent = 'CPU';
  container.appendChild(title);

  const body = document.createElement('div');
  body.className = 'metric-body';

  const gauge = CircularGauge(pct, cor, { size: 64, strokeWidth: 5 });
  body.appendChild(gauge);

  const valLarge = document.createElement('div');
  valLarge.className = 'metric-value-large tabular-nums';
  valLarge.textContent = `${pct}%`;
  body.appendChild(valLarge);

  container.appendChild(body);

  const sparkWrap = document.createElement('div');
  sparkWrap.className = 'metric-sparkline';
  const spark = Sparkline(historico, cor, { height: 18, min: 0, max: 100 });
  sparkWrap.appendChild(spark);
  container.appendChild(sparkWrap);
}

/**
 * Cartão Memória
 */
export function renderMemory(container, mem) {
  if (!container) return;
  container.innerHTML = '';

  const pct = mem && mem.pct !== undefined ? mem.pct : 0;
  const cor = getStatusColor(pct, 80, 92);
  const usada = mem && mem.usada_gb !== undefined ? mem.usada_gb.toFixed(1).replace('.', ',') : '0';
  const total = mem && mem.total_gb !== undefined ? Math.round(mem.total_gb) : '16';

  const title = document.createElement('div');
  title.className = 'card-title';
  title.textContent = 'MEMÓRIA';
  container.appendChild(title);

  const body = document.createElement('div');
  body.className = 'metric-body';

  const gauge = CircularGauge(pct, cor, { size: 64, strokeWidth: 5 });
  body.appendChild(gauge);

  const fraction = document.createElement('div');
  fraction.className = 'metric-fraction tabular-nums';
  fraction.textContent = `${usada} / ${total} GB`;
  body.appendChild(fraction);

  container.appendChild(body);

  // Espaço vazio para alinhar altura com o sparkline da CPU
  const spacer = document.createElement('div');
  spacer.className = 'metric-sparkline';
  spacer.style.visibility = 'hidden';
  container.appendChild(spacer);
}

/**
 * Cartão Internet
 */
export function renderNetwork(container, net) {
  if (!container) return;
  container.innerHTML = '';

  const downNum = (net && net.down_mbps !== undefined && net.down_mbps !== null) ? Number(net.down_mbps) : 0;
  const upNum = (net && net.up_mbps !== undefined && net.up_mbps !== null) ? Number(net.up_mbps) : 0;

  const downVal = downNum.toFixed(1).replace('.', ',');
  const upVal = upNum.toFixed(1).replace('.', ',');

  const histDown = (net && Array.isArray(net.hist_down)) ? net.hist_down : [];
  const histUp = (net && Array.isArray(net.hist_up)) ? net.hist_up : [];

  // Escala relativa ao maior valor dos últimos 60 pontos (mínimo de escala 10 Mb/s)
  const todosPontos = [...histDown, ...histUp, downNum, upNum];
  const maxPonto = todosPontos.length > 0 ? Math.max(...todosPontos) : 0;
  const escalaMax = Math.max(10, maxPonto);

  const pctDown = Math.min(100, Math.max(0, (downNum / escalaMax) * 100));
  const pctUp = Math.min(100, Math.max(0, (upNum / escalaMax) * 100));

  const title = document.createElement('div');
  title.className = 'card-title';
  title.textContent = 'INTERNET';
  container.appendChild(title);

  const rates = document.createElement('div');
  rates.className = 'net-rates';

  // Download
  const rowDown = document.createElement('div');
  rowDown.className = 'net-row';
  const headerDown = document.createElement('div');
  headerDown.className = 'net-header tabular-nums';
  headerDown.textContent = `↓ ${downVal} Mb/s`;
  rowDown.appendChild(headerDown);
  const barDown = ProgressBar(pctDown, 'var(--status-ok)', { height: 4 });
  rowDown.appendChild(barDown);
  rates.appendChild(rowDown);

  // Upload
  const rowUp = document.createElement('div');
  rowUp.className = 'net-row';
  const headerUp = document.createElement('div');
  headerUp.className = 'net-header tabular-nums';
  headerUp.textContent = `↑ ${upVal} Mb/s`;
  rowUp.appendChild(headerUp);
  const barUp = ProgressBar(pctUp, 'var(--status-ok)', { height: 4 });
  rowUp.appendChild(barUp);
  rates.appendChild(rowUp);

  container.appendChild(rates);

  const sparkWrap = document.createElement('div');
  sparkWrap.className = 'metric-sparkline';
  const spark = Sparkline([], 'var(--status-ok)', {
    height: 18,
    min: 0,
    max: escalaMax,
    series: [
      { valores: histDown, cor: 'var(--status-ok)', strokeWidth: '1.5' },
      { valores: histUp, cor: 'var(--text-secondary)', strokeWidth: '1.2', opacity: 0.85 }
    ]
  });
  sparkWrap.appendChild(spark);
  container.appendChild(sparkWrap);
}

/**
 * Cartão Disco + Bateria
 */
export function renderDiskBattery(container, disco, bateria) {
  if (!container) return;
  container.innerHTML = '';

  // Topo: Disco
  const diskSec = document.createElement('div');
  diskSec.className = 'disk-section';

  const diskHeader = document.createElement('div');
  diskHeader.className = 'disk-header';

  const diskTitle = document.createElement('span');
  diskTitle.className = 'card-title';
  diskTitle.style.marginBottom = '0';
  diskTitle.textContent = 'DISCO';
  diskHeader.appendChild(diskTitle);

  const diskPct = disco && disco.pct !== undefined ? disco.pct : 0;
  const diskVal = document.createElement('span');
  diskVal.className = 'tabular-nums';
  diskVal.style.fontSize = '14px';
  diskVal.style.fontWeight = '500';
  diskVal.style.color = 'var(--text-primary)';
  diskVal.textContent = `${diskPct}%`;
  diskHeader.appendChild(diskVal);
  diskSec.appendChild(diskHeader);

  const diskBar = ProgressBar(diskPct, getStatusColor(diskPct, 85, 95), { height: 5 });
  diskSec.appendChild(diskBar);
  container.appendChild(diskSec);

  // Divisor sutil
  const div = document.createElement('div');
  div.className = 'disk-battery-divider';
  container.appendChild(div);

  // Base: Bateria
  const batSec = document.createElement('div');
  batSec.className = 'battery-section';

  const batTitle = document.createElement('span');
  batTitle.className = 'card-title';
  batTitle.style.marginBottom = '2px';
  batTitle.textContent = 'BATERIA';
  batSec.appendChild(batTitle);

  const batRow = document.createElement('div');
  batRow.className = 'battery-row';

  if (!bateria || bateria.pct === null || bateria.pct === undefined) {
    const semBat = document.createElement('span');
    semBat.style.color = 'var(--text-secondary)';
    semBat.style.fontSize = '13px';
    semBat.textContent = 'sem bateria';
    batRow.appendChild(semBat);
  } else {
    // Raio (bolt)
    const boltSvg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
    boltSvg.setAttribute('viewBox', '0 0 24 24');
    boltSvg.classList.add('battery-bolt');
    const boltPath = document.createElementNS('http://www.w3.org/2000/svg', 'path');
    boltPath.setAttribute('d', 'M13 2L3 14h9l-1 8 10-12h-9l1-8z');
    boltSvg.appendChild(boltPath);

    if (bateria.carregando) {
      boltSvg.style.fill = 'var(--status-ok)';
    } else {
      boltSvg.style.fill = 'var(--text-secondary)';
    }
    batRow.appendChild(boltSvg);

    const batVal = document.createElement('span');
    batVal.className = 'battery-pct-large tabular-nums';
    batVal.textContent = `${bateria.pct}%`;
    batRow.appendChild(batVal);
  }

  batSec.appendChild(batRow);
  container.appendChild(batSec);
}
