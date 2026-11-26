/**
 * Camada de comunicação com a API do Hub iPad
 * Trata estados: ok, velho, erro, sem_dados e reconectando
 * Suporte a demo estritamente sob parâmetro ?demo=1 na URL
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

function modoDemoAtivo() {
  return typeof window !== 'undefined' && new URLSearchParams(window.location.search).get('demo') === '1';
}

/**
 * Busca estado geral do Hub (/api/estado)
 */
export async function buscarEstado() {
  try {
    const res = await fetch('/api/estado', { cache: 'no-store' });
    if (!res.ok) {
      if (res.status === 401) {
        return { sucesso: false, erro: 'sessao_expirada', status: 401 };
      }
      if (!modoDemoAtivo()) {
        return { sucesso: false, erro: 'reconectando', status: res.status };
      }
      throw new Error(`HTTP ${res.status}`);
    }
    const data = await res.json();
    return { sucesso: true, dados: data };
  } catch (err) {
    if (modoDemoAtivo()) {
      try {
        const demoRes = await fetch('./demo/estado.json');
        if (demoRes.ok) {
          const demoData = await demoRes.json();
          return { sucesso: true, dados: demoData, fallbackDemo: true };
        }
      } catch (_) {}
    }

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

  if (modoDemoAtivo()) {
    const fallback = await fetch(`./demo/${providerId}.json`);
    if (fallback.ok) return await fallback.json();
  }

  throw new Error(`Não foi possível carregar cota ${providerId}`);
}

/**
 * Busca detalhe de um serviço (/api/detalhe/servico/:id)
 */
export async function buscarDetalheServico(serviceId, queryParams = null) {
  let queryString = '';
  if (queryParams) {
    if (typeof queryParams === 'string') {
      queryString = `?projeto=${encodeURIComponent(queryParams)}`;
    } else {
      const q = new URLSearchParams(queryParams).toString();
      if (q) queryString = `?${q}`;
    }
  }

  try {
    const res = await fetch(`/api/detalhe/servico/${serviceId}${queryString}`, { cache: 'no-store' });
    if (res.ok) {
      return await res.json();
    }
    try {
      const errJson = await res.json();
      if (errJson && (errJson.estado === 'erro' || errJson.mensagem)) {
        return errJson;
      }
    } catch (_) {}
  } catch (_) {}

  if (modoDemoAtivo()) {
    try {
      const fallback = await fetch(`./demo/${serviceId}.json`);
      if (fallback.ok) {
        const demoData = await fallback.json();

        if (serviceId === 'supabase') {
          const refSolicitado = typeof queryParams === 'string'
            ? queryParams
            : (queryParams && queryParams.projeto ? queryParams.projeto : null);

          if (refSolicitado && demoData.projetos && demoData.projetos[refSolicitado]) {
            const projData = JSON.parse(JSON.stringify(demoData.projetos[refSolicitado]));
            projData.projetos_disponiveis = demoData.projetos_disponiveis;
            return projData;
          }
        }

        return demoData;
      }
    } catch (_) {}
  }

  throw new Error(`Não foi possível carregar serviço ${serviceId}`);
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

/**
 * Busca todos os repositórios do perfil GitHub (/api/github/repositorios)
 */
export async function buscarTodosRepositoriosGitHub() {
  try {
    const res = await fetch('/api/github/repositorios', { cache: 'no-store' });
    if (res.ok) {
      return await res.json();
    }
  } catch (_) {}

  if (modoDemoAtivo()) {
    try {
      const demoRes = await fetch('./demo/github-repositorios.json');
      if (demoRes.ok) {
        return await demoRes.json();
      }
    } catch (_) {}
  }

  return { repos: [], total: 0, limite_selecao: 30 };
}

/**
 * Salva repositórios selecionados do GitHub via API (/api/github/selecao)
 * Nomes de repositórios nunca são gravados em localStorage
 */
export async function salvarSelecaoRepositoriosGitHub(repos) {
  try {
    const res = await fetch('/api/github/selecao', {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json; charset=utf-8' },
      body: JSON.stringify({ repos })
    });
    if (res.ok) {
      return await res.json();
    }
  } catch (_) {}

  return { repos };
}
