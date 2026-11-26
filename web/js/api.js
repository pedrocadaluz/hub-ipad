/**
 * Camada de comunicação com a API do Hub iPad
 * Trata estados: ok, velho, erro, sem_dados e reconectando
 * Possui fallback transparente para demo local quando a API estiver inacessível
 */

export const DEFAULT_LAYOUT = {
  versao: 1,
  blocos: [
    { id: 'cpu', visivel: true, ordem: 1 },
    { id: 'memoria', visivel: true, ordem: 2 },
    { id: 'internet', visivel: true, ordem: 3 },
    { id: 'disco_bateria', visivel: true, ordem: 4 },
    { id: 'cotas', visivel: true, ordem: 5 },
    { id: 'foco', visivel: true, ordem: 6 },
    { id: 'servicos', visivel: true, ordem: 7 }
  ]
};

/**
 * Busca estado geral do Hub (/api/estado)
 */
export async function buscarEstado() {
  try {
    const res = await fetch('/api/estado', { cache: 'no-store' });
    if (!res.ok) {
      if (res.status === 401) {
        console.warn('Sessão não autorizada ou expirada na API');
      }
      throw new Error(`HTTP ${res.status}`);
    }
    const data = await res.json();
    return { sucesso: true, dados: data };
  } catch (err) {
    // Tenta fallback local para modo de desenvolvimento/demo
    try {
      const demoRes = await fetch('./demo/estado.json');
      if (demoRes.ok) {
        const demoData = await demoRes.json();
        return { sucesso: true, dados: demoData, fallbackDemo: true };
      }
    } catch (_) {}

    return { sucesso: false, erro: 'reconectando' };
  }
}

/**
 * Busca detalhe de uma cota de IA (/api/detalhe/cota/:id)
 */
export async function buscarDetalheCota(providerId) {
  try {
    const res = await fetch(`/api/detalhe/cota/${providerId}`, { cache: 'no-store' });
    if (res.ok) {
      return await res.json();
    }
  } catch (_) {}

  // Fallback demo
  const fallback = await fetch(`./demo/${providerId}.json`);
  if (!fallback.ok) throw new Error(`Não foi possível carregar cota ${providerId}`);
  return await fallback.json();
}

/**
 * Busca detalhe de um serviço (/api/detalhe/servico/:id)
 */
export async function buscarDetalheServico(serviceId) {
  try {
    const res = await fetch(`/api/detalhe/servico/${serviceId}`, { cache: 'no-store' });
    if (res.ok) {
      return await res.json();
    }
  } catch (_) {}

  // Fallback demo
  const fallback = await fetch(`./demo/${serviceId}.json`);
  if (!fallback.ok) throw new Error(`Não foi possível carregar serviço ${serviceId}`);
  return await fallback.json();
}

/**
 * Lê layout do servidor ou armazenamento local
 */
export async function buscarLayout() {
  try {
    const res = await fetch('/api/layout', { cache: 'no-store' });
    if (res.ok) {
      const layout = await res.json();
      if (layout && Array.isArray(layout.blocos)) {
        localStorage.setItem('hub_layout', JSON.stringify(layout));
        return layout;
      }
    }
  } catch (_) {}

  // Fallback para localStorage ou padrão
  try {
    const salvo = localStorage.getItem('hub_layout');
    if (salvo) return JSON.parse(salvo);
  } catch (_) {}

  return JSON.parse(JSON.stringify(DEFAULT_LAYOUT));
}

/**
 * Salva novo layout no servidor e no localStorage
 */
export async function salvarLayout(layout) {
  localStorage.setItem('hub_layout', JSON.stringify(layout));
  try {
    const res = await fetch('/api/layout', {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json; charset=utf-8' },
      body: JSON.stringify(layout)
    });
    return res.ok;
  } catch (_) {
    return false;
  }
}

/**
 * Busca configuração de privacidade da sessão
 */
export async function buscarPrivacidade() {
  try {
    const res = await fetch('/api/privacidade', { cache: 'no-store' });
    if (res.ok) return await res.json();
  } catch (_) {}
  return { foco: false, logs: false };
}

/**
 * Atualiza privacidade da sessão (/api/privacidade)
 */
export async function salvarPrivacidade(privacidade) {
  try {
    const res = await fetch('/api/privacidade', {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json; charset=utf-8' },
      body: JSON.stringify(privacidade)
    });
    if (res.ok) return await res.json();
  } catch (_) {}
  return privacidade;
}
