/**
 * CircularGauge: renderiza anel fino com pontas arredondadas e valor central
 */
export function CircularGauge(pct, cor = 'var(--status-ok)', options = {}) {
  const size = options.size || 64;
  const strokeWidth = options.strokeWidth || 5;
  const showText = options.showText !== false;
  const radius = (size - strokeWidth) / 2;
  const circumference = 2 * Math.PI * radius;
  const validPct = Math.max(0, Math.min(100, Number(pct) || 0));
  const offset = circumference - (validPct / 100) * circumference;

  const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  svg.setAttribute('viewBox', `0 0 ${size} ${size}`);
  svg.setAttribute('width', size);
  svg.setAttribute('height', size);
  svg.classList.add('gauge-svg');

  // Trilha de fundo
  const bgCircle = document.createElementNS('http://www.w3.org/2000/svg', 'circle');
  bgCircle.setAttribute('cx', size / 2);
  bgCircle.setAttribute('cy', size / 2);
  bgCircle.setAttribute('r', radius);
  bgCircle.setAttribute('stroke', 'var(--track-bar)');
  bgCircle.setAttribute('stroke-width', strokeWidth);
  bgCircle.setAttribute('fill', 'none');

  // Arco de progresso
  const progressCircle = document.createElementNS('http://www.w3.org/2000/svg', 'circle');
  progressCircle.setAttribute('cx', size / 2);
  progressCircle.setAttribute('cy', size / 2);
  progressCircle.setAttribute('r', radius);
  progressCircle.setAttribute('stroke', cor);
  progressCircle.setAttribute('stroke-width', strokeWidth);
  progressCircle.setAttribute('fill', 'none');
  progressCircle.setAttribute('stroke-linecap', 'round');
  progressCircle.setAttribute('stroke-dasharray', circumference);
  progressCircle.setAttribute('stroke-dashoffset', offset);
  progressCircle.setAttribute('transform', `rotate(-90 ${size / 2} ${size / 2})`);

  svg.appendChild(bgCircle);
  svg.appendChild(progressCircle);

  // Container com texto opcional
  const wrapper = document.createElement('div');
  wrapper.className = 'metric-ring-wrap';
  wrapper.appendChild(svg);

  if (showText) {
    const text = document.createElement('span');
    text.className = 'metric-ring-inner';
    text.textContent = `${Math.round(validPct)}%`;
    wrapper.appendChild(text);
  }

  return wrapper;
}
