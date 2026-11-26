/**
 * Hub iPad - Ponto de entrada do frontend
 * Vanilla ES Modules, compatível com Safari 15.6 (iPadOS 15.8)
 */
import { renderCPU, renderMemory, renderNetwork, renderDiskBattery } from './components/metric-cards.js';
import { renderQuotaWidget } from './components/quota-widget.js';
import { renderFocusWidget } from './components/focus-widget.js';
import { renderServicesWidget } from './components/services-widget.js';
import { initGlance, abrirGlance } from './components/glance.js';
import { abrirGlanceCota } from './components/glance-quota.js';

let estadoAtual = null;

// Expõe globalmente para os componentes
window.abrirGlanceCota = abrirGlanceCota;

async function carregarDados() {
  try {
    const res = await fetch('./demo/estado.json');
    if (!res.ok) throw new Error('Falha ao carregar demo/estado.json');
    estadoAtual = await res.json();
    atualizarInterface(estadoAtual);
  } catch (err) {
    console.error('Erro ao buscar dados:', err);
  }
}

function atualizarInterface(dados) {
  if (!dados) return;

  // 1. Cabeçalho
  const statusDot = document.getElementById('header-status-dot');
  const statusLabel = document.getElementById('header-status-label');
  if (dados.pc && dados.pc.estado === 'ok') {
    statusDot.className = 'status-dot';
    statusLabel.textContent = 'PC LIGADO';
  } else {
    statusDot.className = 'status-dot warn';
    statusLabel.textContent = 'RECONECTANDO';
  }

  // 2. Faixa do Computador
  if (dados.pc && dados.pc.valor) {
    const pc = dados.pc.valor;
    renderCPU(document.getElementById('card-cpu'), pc.cpu);
    renderMemory(document.getElementById('card-memory'), pc.memoria);
    renderNetwork(document.getElementById('card-network'), pc.internet);
    renderDiskBattery(document.getElementById('card-disk-battery'), pc.disco, pc.bateria);
  }

  // 3. Faixa do Meio: Cotas e Foco
  renderQuotaWidget(document.getElementById('card-cotas'), dados.cotas, (providerId) => {
    console.log('Cota selecionada:', providerId);
    if (window.abrirGlanceCota) {
      window.abrirGlanceCota(providerId);
    }
  });

  renderFocusWidget(document.getElementById('card-foco'), dados.foco, (revelado) => {
    console.log('Privacidade do foco alterada:', revelado);
  });

  // 4. Faixa de Serviços
  renderServicesWidget(document.getElementById('row-services'), dados.servicos, (serviceId) => {
    console.log('Serviço selecionado:', serviceId);
    if (window.abrirGlanceServico) {
      window.abrirGlanceServico(serviceId);
    }
  });
}

document.addEventListener('DOMContentLoaded', () => {
  initGlance();
  carregarDados();
});
