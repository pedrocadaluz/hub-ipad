/**
 * Hub iPad - Ponto de entrada do frontend
 * Vanilla ES Modules, compatível com Safari 15.6 (iPadOS 15.8)
 */

async function init() {
  console.log('Hub iPad iniciando...');
  try {
    const res = await fetch('./demo/estado.json');
    if (!res.ok) throw new Error('Falha ao carregar estado de demonstração');
    const data = await res.json();
    console.log('Dados de estado carregados com sucesso:', data);
  } catch (err) {
    console.warn('Modo demo local ou erro ao carregar:', err);
  }
}

document.addEventListener('DOMContentLoaded', init);
