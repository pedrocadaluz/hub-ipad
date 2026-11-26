import { abrirGlance } from './glance.js';
import { buscarEstado } from '../api.js';

function createFocusIcon() {
  const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  svg.setAttribute('viewBox', '0 0 24 24');
  svg.setAttribute('width', '24');
  svg.setAttribute('height', '24');
  svg.setAttribute('fill', 'none');
  svg.setAttribute('stroke', 'currentColor');
  svg.setAttribute('stroke-width', '2');
  svg.setAttribute('stroke-linecap', 'round');
  svg.setAttribute('stroke-linejoin', 'round');
  svg.innerHTML = `
    <circle cx="12" cy="12" r="10"></circle>
    <circle cx="12" cy="12" r="6"></circle>
    <circle cx="12" cy="12" r="2"></circle>
  `;
  return svg;
}

export async function abrirGlanceFoco(focoData) {
  let data = focoData;
  if (!data || (!data.valor && data.estado !== 'sem_dados')) {
    try {
      const res = await buscarEstado();
      if (res && res.sucesso && res.dados && res.dados.foco) {
        data = res.dados.foco;
      }
    } catch (_) {}
  }

  const container = document.createElement('div');
  container.className = 'glance-foco-container';

  const scrollWrap = document.createElement('div');
  scrollWrap.className = 'glance-foco-scroll';

  let valor = (data && data.valor) ? data.valor : {};
  if (valor && valor.valor) {
    valor = valor.valor;
  }
  const secoes = valor.secoes || [];
  const semana = valor.semana || '';

  if (data && (data.estado === 'sem_dados' || (secoes.length === 0 && (!valor.itens || valor.itens.length === 0)))) {
    const emptyNotice = document.createElement('div');
    emptyNotice.className = 'glance-foco-empty';
    emptyNotice.textContent = 'Sem dados de foco para esta semana.';
    scrollWrap.appendChild(emptyNotice);
  } else if (secoes.length > 0) {
    secoes.forEach((secao) => {
      const secaoEl = document.createElement('div');
      secaoEl.className = 'glance-foco-secao';

      if (secao.titulo) {
        const titleEl = document.createElement('div');
        titleEl.className = 'glance-foco-secao-titulo';
        titleEl.textContent = secao.titulo.toUpperCase();
        secaoEl.appendChild(titleEl);
      }

      const listaEl = document.createElement('ol');
      listaEl.className = 'glance-foco-lista';

      (secao.itens || []).forEach((item, idx) => {
        const itemEl = document.createElement('li');
        itemEl.className = 'glance-foco-item';

        const mainRow = document.createElement('div');
        mainRow.className = 'glance-foco-item-main';

        const numSpan = document.createElement('span');
        numSpan.className = 'glance-foco-item-num tabular-nums';
        numSpan.textContent = `${idx + 1}.`;

        const textSpan = document.createElement('span');
        textSpan.className = 'glance-foco-item-text';
        textSpan.textContent = typeof item === 'string' ? item : (item.texto || '');

        mainRow.appendChild(numSpan);
        mainRow.appendChild(textSpan);
        itemEl.appendChild(mainRow);

        if (item && Array.isArray(item.subitens) && item.subitens.length > 0) {
          const subList = document.createElement('ul');
          subList.className = 'glance-foco-subitens';

          item.subitens.forEach((sub) => {
            const subLi = document.createElement('li');
            subLi.className = 'glance-foco-subitem';
            subLi.textContent = sub;
            subList.appendChild(subLi);
          });

          itemEl.appendChild(subList);
        }

        listaEl.appendChild(itemEl);
      });

      secaoEl.appendChild(listaEl);
      scrollWrap.appendChild(secaoEl);
    });
  } else if (Array.isArray(valor.itens) && valor.itens.length > 0) {
    // Suporte ao formato simples legado com lista de strings
    const secaoEl = document.createElement('div');
    secaoEl.className = 'glance-foco-secao';

    const listaEl = document.createElement('ol');
    listaEl.className = 'glance-foco-lista';

    valor.itens.forEach((texto, idx) => {
      const itemEl = document.createElement('li');
      itemEl.className = 'glance-foco-item';

      const mainRow = document.createElement('div');
      mainRow.className = 'glance-foco-item-main';

      const numSpan = document.createElement('span');
      numSpan.className = 'glance-foco-item-num tabular-nums';
      numSpan.textContent = `${idx + 1}.`;

      const textSpan = document.createElement('span');
      textSpan.className = 'glance-foco-item-text';
      textSpan.textContent = texto;

      mainRow.appendChild(numSpan);
      mainRow.appendChild(textSpan);
      itemEl.appendChild(mainRow);
      listaEl.appendChild(itemEl);
    });

    secaoEl.appendChild(listaEl);
    scrollWrap.appendChild(secaoEl);
  } else {
    const emptyNotice = document.createElement('div');
    emptyNotice.className = 'glance-foco-empty';
    emptyNotice.textContent = 'Nenhum item definido para esta semana.';
    scrollWrap.appendChild(emptyNotice);
  }

  container.appendChild(scrollWrap);

  const subtitulo = semana ? `Semana ${semana}` : (valor.titulo || 'Planejamento semanal');

  abrirGlance({
    titulo: 'FOCO DA SEMANA',
    subtitulo: subtitulo,
    iconeSvg: createFocusIcon(),
    status: (data && data.estado === 'sem_dados') ? 'sem_dados' : 'ok',
    conteudoEl: container
  });
}
