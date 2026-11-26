/**
 * Hub iPad - Ponto de entrada do frontend
 * Vanilla ES Modules, compatível com Safari 15.6 (iPadOS 15.8)
 */
import { renderCPU, renderMemory, renderNetwork, renderDiskBattery } from './components/metric-cards.js';
import { renderQuotaWidget } from './components/quota-widget.js';
import { renderFocusWidget } from './components/focus-widget.js';
import { renderServicesWidget } from './components/services-widget.js';
import { initGlance } from './components/glance.js';
import { abrirGlanceCota } from './components/glance-quota.js';
import { abrirGlanceGitHub } from './components/glance-github.js';
import { abrirGlanceRender } from './components/glance-render.js';
import { abrirGlanceSupabase } from './components/glance-supabase.js';
import { abrirGlanceVercel } from './components/glance-vercel.js';

let estadoAtual = null;

export function abrirGlanceServico(id) {
  if (id === 'github') abrirGlanceGitHub();
  else if (id === 'render') abrirGlanceRender();
  else if (id === 'supabase') abrirGlanceSupabase();
  else if (id === 'vercel') abrirGlanceVercel();
}

// Expõe globalmente para uso direto
window.abrirGlanceCota = abrirGlanceCota;
window.abrirGlanceServico = abrirGlanceServico;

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
    // Destaca linha selecionada
    document.querySelectorAll('.cota-row, .cota-outras').forEach(r => r.classList.remove('is-active'));
    const target = document.querySelector(`[data-id="${providerId}"]`);
    if (target) target.classList.add('is-active');
    abrirGlanceCota(providerId);
  });

  renderFocusWidget(document.getElementById('card-foco'), dados.foco, (revelado) => {
    console.log('Privacidade do foco alterada:', revelado);
  });

  // 4. Faixa de Serviços
  renderServicesWidget(document.getElementById('row-services'), dados.servicos, (serviceId) => {
    document.querySelectorAll('.service-card').forEach(c => c.classList.remove('is-active'));
    const target = document.querySelector(`[data-service="${serviceId}"]`);
    if (target) target.classList.add('is-active');
    abrirGlanceServico(serviceId);
  });
  // Se houver parâmetro ?glance= na URL, abre automaticamente (útil para QA e deep link)
  const params = new URLSearchParams(window.location.search);
  const glanceParam = params.get('glance');
  if (glanceParam) {
    if (['claude', 'codex', 'antigravity', 'outras'].includes(glanceParam)) {
      abrirGlanceCota(glanceParam);
    } else if (['github', 'render', 'supabase', 'vercel'].includes(glanceParam)) {
      abrirGlanceServico(glanceParam);
    }
  }
}

document.addEventListener('DOMContentLoaded', () => {
  initGlance();
  carregarDados();
});
