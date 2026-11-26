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
        return { sucesso: false, erro: 'sessao_expirada', status: 401 };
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
  } catch (_) {}

  // Fallback demo
  const fallback = await fetch(`./demo/${serviceId}.json`);
  if (!fallback.ok) throw new Error(`Não foi possível carregar serviço ${serviceId}`);
  const demoData = await fallback.json();

  // Em modo demo para Supabase, suporta troca de projeto via ref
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

  // Em modo demo para GitHub, aplica filtro de seleção salvo se existir
  if (serviceId === 'github') {
    try {
      const selecaoRaw = localStorage.getItem('hub_github_selecao');
      if (selecaoRaw) {
        const selecao = JSON.parse(selecaoRaw);
        if (Array.isArray(selecao) && selecao.length > 0) {
          const repoSet = new Set(selecao.map(n => n.toLowerCase()));
          // Filtra repos que batem com a seleção
          const reposFiltrados = (demoData.repos || []).filter(r => {
            const nomeCurto = (r.nome.includes('/') ? r.nome.split('/')[1] : r.nome).toLowerCase();
            return repoSet.has(r.nome.toLowerCase()) || repoSet.has(nomeCurto) || selecao.some(s => s.toLowerCase().endsWith('/' + nomeCurto));
          });

          // Se algum repositório selecionado não estiver na lista demo padrão, busca de github-repositorios.json
          try {
            const allRes = await fetch('./demo/github-repositorios.json');
            if (allRes.ok) {
              const allData = await allRes.json();
              selecao.forEach(selNome => {
                const jaExiste = reposFiltrados.some(r => r.nome.toLowerCase() === selNome.toLowerCase() || selNome.toLowerCase().endsWith('/' + r.nome.toLowerCase()));
                if (!jaExiste) {
                  const achou = (allData.repos || []).find(r => r.nome.toLowerCase() === selNome.toLowerCase());
                  if (achou) {
                    reposFiltrados.push({
                      nome: achou.nome.includes('/') ? achou.nome.split('/')[1] : achou.nome,
                      branch: 'main',
                      ultimo_push_em: achou.ultimo_push_em,
                      prs_abertos: 0,
                      ci: 'verde'
                    });
                  }
                }
              });
            }
          } catch (_) {}

          demoData.repos = reposFiltrados;

          // Filtra PRs correspondentes
          const nomesAtivos = new Set(demoData.repos.map(r => r.nome.toLowerCase()));
          demoData.prs = (demoData.prs || []).filter(p => nomesAtivos.has(p.repo.toLowerCase()));
        }
      }
    } catch (_) {}
  }

  return demoData;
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

  // Fallback demo
  try {
    const demoRes = await fetch('./demo/github-repositorios.json');
    if (demoRes.ok) {
      const data = await demoRes.json();
      // Aplica seleção salva localmente se houver
      const selecaoRaw = localStorage.getItem('hub_github_selecao');
      if (selecaoRaw) {
        try {
          const selecao = JSON.parse(selecaoRaw);
          if (Array.isArray(selecao)) {
            const set = new Set(selecao.map(s => s.toLowerCase()));
            (data.repos || []).forEach(r => {
              const nomeCurto = (r.nome.includes('/') ? r.nome.split('/')[1] : r.nome).toLowerCase();
              r.selecionado = set.has(r.nome.toLowerCase()) || set.has(nomeCurto);
            });
          }
        } catch (_) {}
      }
      return data;
    }
  } catch (_) {}

  return { repos: [], total: 0, limite_selecao: 30 };
}

/**
 * Salva repositórios selecionados do GitHub (/api/github/selecao)
 */
export async function salvarSelecaoRepositoriosGitHub(repos) {
  try {
    localStorage.setItem('hub_github_selecao', JSON.stringify(repos));
  } catch (_) {}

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
