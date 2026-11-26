import json
import threading
import time

import pytest

from hub.adapters.github import GitHubAdapter
from hub.adapters.render import RenderAdapter
from hub.adapters.vercel import VercelAdapter
from hub.adapters.supabase import SupabaseAdapter
from hub.collector import Collector
from hub.state import Store


def github_fixture(states, delay=0):
    repos = [{'full_name': f'demo/repo-{i}', 'name': f'repo-{i}', 'owner': {'login': 'demo'},
              'default_branch': 'main'} for i in range(len(states))]
    def fetch(url, headers):
        time.sleep(delay)
        if '/user/repos?' in url: return 200, repos
        index = int(url.split('/repo-')[1].split('/')[0])
        state = states[index]
        if '/actions/runs?' in url:
            return 200, {'workflow_runs': [{'status': 'in_progress' if state == 'rodando' else 'completed',
                                           'conclusion': 'failure' if state == 'falhou' else 'success'}]}
        return 200, {'state': {'rodando': 'pending', 'falhou': 'failure', 'verde': 'success'}[state]}
    def graphql(query, variables):
        return {'data': {f'r{i}': {'pullRequests': {'totalCount': 1 if i < 4 else 0,
                        'nodes': [{'title': 'Entrega'}] if i < 4 else []}} for i in range(len(states))}}
    return GitHubAdapter(token='ficticio', fetch=fetch, graphql=graphql)


def collect_once(adapter):
    store = Store()
    collector = Collector([adapter], store)
    collector.definir_cliente_conectado(True)
    collector.iniciar()
    try:
        deadline = time.monotonic() + 3
        while store.get(adapter.id) is None and time.monotonic() < deadline:
            time.sleep(.005)
        assert store.get(adapter.id) is not None
        return store.get(adapter.id)
    finally:
        collector.parar()
        for thread in threading.enumerate():
            if thread.name == f'hub-call-{adapter.id}':
                thread.join(timeout=2)


@pytest.mark.parametrize('states,status,label', [
    (['rodando', 'falhou', 'rodando', 'rodando', 'rodando'], 'aviso', 'com alertas'),
    (['rodando'] * 5, 'ok', 'rodando'),
    (['verde'] * 5, 'ok', 'verde'),
])
def test_resumo_github_pelo_coletor_com_cinco_repos_e_quatro_prs(states, status, label):
    adapter = github_fixture(states)
    block = collect_once(adapter)
    assert block.estado == 'ok'
    assert block.valor['status'] == status
    assert block.valor['resumo'] == f'4 PRs abertos · CI {label}'
    detail = adapter.detalhe()
    assert [repo['ci'] for repo in detail['repos']] == states
    assert len(detail['prs']) == 4


def test_resumo_github_tem_prazo_proprio_para_multiplas_chamadas():
    adapter = github_fixture(['rodando', 'falhou', 'rodando', 'rodando', 'rodando'], delay=.01)
    adapter.timeout_s = .04  # cada HTTP cabe, a soma de onze HTTP nao
    block = collect_once(adapter)
    assert block.estado == 'ok'
    assert block.valor['status'] == 'aviso'
    assert block.valor['repos'] == 5


def test_excecao_na_montagem_retorna_mensagem_e_diagnostico_sem_dados_sensiveis(tmp_path):
    adapter = github_fixture(['verde'] * 5)
    log = tmp_path / 'diagnostico.log'
    adapter.habilitar_diagnostico(log)
    adapter._detalhe_atual = lambda: {'repos': [{'ci': 'verde'}]}  # falta prs_abertos
    block = collect_once(adapter)
    assert block.estado == 'erro'
    assert block.valor['resumo'] == 'Falha ao montar o resumo'
    row = next(row for row in map(json.loads, log.read_text().splitlines()) if row.get('etapa') == 'montar_resumo')
    assert row['classe_excecao'] == 'KeyError'
    assert 'prs_abertos' not in log.read_text()


@pytest.mark.parametrize('status_code', [401, 429, 503])
def test_falha_api_github_retorna_erro_com_mensagem(status_code):
    adapter = GitHubAdapter(token='ficticio', fetch=lambda *args: (status_code, {}), sleep=lambda *args: None)
    value = collect_once(adapter)
    assert value.estado == 'erro'
    assert value.valor['resumo'] and value.valor['resumo'] != 'SEM DADOS'


@pytest.mark.parametrize('failed_endpoint', ['actions/runs', 'commits/main/status'])
def test_falha_parcial_de_api_ci_continua_erro(failed_endpoint):
    adapter = github_fixture(['verde'] * 5)
    fetch = adapter.fetch
    adapter.fetch = lambda url, headers: (503, {}) if failed_endpoint in url else fetch(url, headers)
    value = adapter.coletar()
    assert value['status'] == 'erro'


def test_timeout_do_resumo_retorna_mensagem_e_etapa_no_diagnostico(tmp_path):
    adapter = github_fixture(['verde'] * 5, delay=.01)
    adapter.timeout_coleta_s = .02
    log = tmp_path / 'diagnostico.log'
    adapter.habilitar_diagnostico(log)
    block = collect_once(adapter)
    assert block.estado == 'erro'
    assert block.valor['resumo'] == 'Tempo limite excedido na coleta'
    rows = list(map(json.loads, log.read_text().splitlines()))
    assert any(row.get('etapa') == 'coletar' and row.get('classe_excecao') == 'TimeoutError' for row in rows)


@pytest.mark.parametrize('service', ['github', 'render', 'vercel', 'supabase'])
@pytest.mark.parametrize('outcome', ['ok', 'sem_dados', 'erro'])
def test_resumo_e_detalhe_concordam_sobre_dados_da_mesma_fixture(service, outcome):
    token = None if outcome == 'sem_dados' else 'ficticio'
    def fetch(url, headers):
        if outcome == 'erro': return 503, {}
        if '/services?' in url: return 200, [{'service': {'id': 'demo', 'name': 'Demo'}}]
        if '/deploys?' in url: return 200, [{'deploy': {'status': 'live', 'createdAt': '2030-01-01T00:00:00Z'}}]
        if '/deployments?' in url: return 200, {'deployments': [{'uid': 'demo', 'name': 'Demo', 'state': 'READY', 'meta': {}}]}
        if '/health?' in url or '/migrations' in url: return 200, []
        if '/advisors/' in url: return 200, {'lints': []}
        if '/backups' in url: return 200, {'backups': []}
        if '/metrics' in url: return 200, ''
        return 200, {'name': 'Demo', 'status': 'ACTIVE_HEALTHY'}
    adapters = {
        'github': github_fixture(['verde'] * 5),
        'render': RenderAdapter(token=token, fetch=fetch),
        'vercel': VercelAdapter(token=token, fetch=fetch),
        'supabase': SupabaseAdapter(token=token, project_refs=['demo'], fetch=fetch),
    }
    adapter = adapters[service]
    adapter.token = token
    if service == 'github' and outcome == 'erro':
        adapter.fetch = fetch
    summary = collect_once(adapter)
    detail = adapter.detalhe()
    has_detail = bool(detail.get({'github': 'repos', 'render': 'servicos', 'vercel': 'deploys', 'supabase': 'projeto'}[service]))
    assert summary.estado == outcome
    assert (summary.estado == 'ok') == has_detail == (outcome == 'ok')
