/**
 * Sparkline: gráfico linear fino sem eixos para histórico recente
 */
export function Sparkline(valores = [], cor = 'var(--status-ok)', options = {}) {
  const width = options.width || 190;
  const height = options.height || 20;
  const minVal = options.min !== undefined ? options.min : 0;
  const maxVal = options.max !== undefined ? options.max : 100;

  const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  svg.setAttribute('viewBox', `0 0 ${width} ${height}`);
  svg.setAttribute('preserveAspectRatio', 'none');
  svg.setAttribute('width', '100%');
  svg.setAttribute('height', height);

  if (!valores || valores.length < 2) {
    // Linha reta padrão quando sem dados
    const line = document.createElementNS('http://www.w3.org/2000/svg', 'line');
    line.setAttribute('x1', '0');
    line.setAttribute('y1', height / 2);
    line.setAttribute('x2', width);
    line.setAttribute('y2', height / 2);
    line.setAttribute('stroke', 'var(--border-color)');
    line.setAttribute('stroke-width', '1.5');
    svg.appendChild(line);
    return svg;
  }

  const range = maxVal - minVal || 1;
  const step = width / (valores.length - 1);
  const paddingY = 2; // Margem para não cortar traço
  const usableHeight = height - paddingY * 2;

  const points = valores.map((v, i) => {
    const clamped = Math.max(minVal, Math.min(maxVal, v));
    const x = i * step;
    const y = height - paddingY - ((clamped - minVal) / range) * usableHeight;
    return `${x.toFixed(1)},${y.toFixed(1)}`;
  }).join(' ');

  const polyline = document.createElementNS('http://www.w3.org/2000/svg', 'polyline');
  polyline.setAttribute('points', points);
  polyline.setAttribute('fill', 'none');
  polyline.setAttribute('stroke', cor);
  polyline.setAttribute('stroke-width', '1.5');
  polyline.setAttribute('stroke-linecap', 'round');
  polyline.setAttribute('stroke-linejoin', 'round');

  svg.appendChild(polyline);
  return svg;
}
