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

  const seriesList = (options.series && Array.isArray(options.series))
    ? options.series
    : [{ valores, cor }];

  const range = maxVal - minVal || 1;
  const paddingY = 2; // Margem para não cortar traço
  const usableHeight = height - paddingY * 2;

  let anyRendered = false;

  seriesList.forEach(s => {
    const vals = s.valores || [];
    const strokeColor = s.cor || cor;
    const strokeWidth = s.strokeWidth || '1.5';
    const strokeDash = s.strokeDasharray || null;
    const strokeOpacity = s.opacity !== undefined ? s.opacity : 1;

    if (!vals || vals.length < 2) return;

    anyRendered = true;
    const step = width / (vals.length - 1);
    const points = vals.map((v, i) => {
      const num = Number(v) || 0;
      const clamped = Math.max(minVal, Math.min(maxVal, num));
      const x = i * step;
      const y = height - paddingY - ((clamped - minVal) / range) * usableHeight;
      return `${x.toFixed(1)},${y.toFixed(1)}`;
    }).join(' ');

    const polyline = document.createElementNS('http://www.w3.org/2000/svg', 'polyline');
    polyline.setAttribute('points', points);
    polyline.setAttribute('fill', 'none');
    polyline.setAttribute('stroke', strokeColor);
    polyline.setAttribute('stroke-width', strokeWidth);
    polyline.setAttribute('stroke-linecap', 'round');
    polyline.setAttribute('stroke-linejoin', 'round');
    if (strokeDash) polyline.setAttribute('stroke-dasharray', strokeDash);
    if (strokeOpacity < 1) polyline.setAttribute('stroke-opacity', String(strokeOpacity));

    svg.appendChild(polyline);
  });

  if (!anyRendered) {
    // Linha reta padrão quando sem dados
    const line = document.createElementNS('http://www.w3.org/2000/svg', 'line');
    line.setAttribute('x1', '0');
    line.setAttribute('y1', height / 2);
    line.setAttribute('x2', width);
    line.setAttribute('y2', height / 2);
    line.setAttribute('stroke', 'var(--border-color)');
    line.setAttribute('stroke-width', '1.5');
    svg.appendChild(line);
  }

  return svg;
}
