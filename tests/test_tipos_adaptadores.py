"""Respostas parciais preservam registros validos sem tratar metadados como objetos."""
import json
from types import SimpleNamespace

import pytest

from hub.adapters.claude_quota import analisar_claude
from hub.adapters.codex_quota import CodexQuotaAdapter, extrair_limites, analisar_codex
from hub.adapters.agy_quota import analisar_antigravity
from hub.adapters.github import GitHubAdapter
from hub.adapters.render import RenderAdapter
from hub.adapters.vercel import VercelAdapter
from hub.adapters.supabase import SupabaseAdapter
from hub.adapters.pc import _contadores_rede
from hub.adapters.foco import FocoAdapter


@pytest.mark.parametrize('invalid', [None, 'metadado', 42, False, []])
@pytest.mark.parametrize('parser,envelope', [
    (analisar_claude, lambda value: value),
    (analisar_claude, lambda value: {'type': 'control_response', 'response': value}),
    (analisar_antigravity, lambda value: {'command': value}),
    (analisar_antigravity, lambda value: {'command': {'data': value}}),
    (extrair_limites, lambda value: value),
])
def test_parsers_de_cota_ignoram_envelopes_sem_objeto(invalid, parser, envelope):
    assert parser(json.dumps(envelope(invalid))) is None


def test_codex_janelas_ausentes_nao_entram_em_limites():
    result = analisar_codex(json.dumps({'id': 2, 'result': {'rateLimits': {
        'limitId': 'codex', 'primary': {'usedPercent': 18}, 'secondary': None},
        'rateLimitsByLimitId': {'meta': 'texto', 'nulo': None}}}))
    assert result['limites'] == {'sessao': {'pct': 18, 'reinicia_em': None}}
    assert result['extras'] == []


def test_codex_fallback_filtra_janelas_mistas(tmp_path):
    import time
    adapter = CodexQuotaAdapter(root=tmp_path, initial_delay_s=999)
    adapter._latest = {'sessao': {'pct': 18}, 'semanal': 'meta', 'plano': 'Plus'}
    adapter._source_mtime = time.time()
    adapter.consultar = lambda: None
    assert adapter.coletar()['valor']['provedores'][0]['pct'] == 18
    assert adapter._fallback_logs()['limites'] == {'sessao': {'pct': 18}}


@pytest.mark.parametrize('scope', ['metadado', {'model': 'metadado'}])
def test_claude_preserva_janela_com_scope_invalido(scope):
    raw = {'type': 'control_response', 'response': {'request_id': 'hub-usage', 'response': {
        'subscription_type': 'max', 'rate_limits': {'five_hour': {'utilization': 6},
        'limits': [None, 'metadado', {'kind': 'weekly_scoped', 'percent': 5, 'scope': scope}]}}}}
    result = analisar_claude(json.dumps(raw))
    assert result['grupos'][0]['itens'][0]['pct'] == 6
    assert result['grupos'][1]['titulo'] == 'Modelo'


def test_codex_extra_vencido_oculta_pct_e_ignora_metadados():
    adapter = CodexQuotaAdapter(initial_delay_s=999)
    adapter.consultar = lambda: {'limites': {'sessao': {'pct': 18}}, 'extras': [None, 'meta', {
        'limit_name': 'Extra', 'limites': {'semanal': {'pct': 9, 'reinicia_em': '2000-01-01T00:00:00Z'}, 'meta': 'texto'}}]}
    detail = adapter.detalhe()
    assert detail['grupos'][0]['itens'][0]['pct'] == 18
    assert detail['grupos'][1]['itens'][0]['pct'] is None


def test_render_filtra_servicos_deploys_e_logs_mistos():
    def fetch(url, headers):
        if '/services?' in url:
            return 200, [None, 'meta', {'service': None}, {'service': 'meta'}, {'service': {'id': 'demo', 'name': 'API'}}]
        if '/deploys?' in url:
            return 200, [None, 'meta', {'deploy': None}, {'deploy': 'meta'}, {'deploy': {'status': 'live', 'createdAt': '2030-01-01T00:00:00Z'}}]
        return 200, [None, 'meta', {'level': 'info', 'message': 'ok'}]
    adapter = RenderAdapter(token='falso', owner_id='demo', fetch=fetch)
    assert adapter.coletar()['servicos'] == 1
    detail = adapter.detalhe(revelado=True)
    assert [row['estado'] for row in detail['deploys']] == ['live']
    assert len(detail['logs']) == 1


def test_vercel_filtra_deploys_eventos_e_meta_mistos():
    def fetch(url, headers):
        if '/events?' in url: return 200, [None, 'meta', {'type': 'text', 'text': 'ok'}]
        return 200, {'deployments': [None, 'meta', {'uid': 'demo', 'name': 'API', 'state': 'READY', 'meta': 'texto'}]}
    adapter = VercelAdapter(token='falso', fetch=fetch)
    assert adapter.coletar()['deploys'] == 1
    detail = adapter.detalhe(revelado=True)
    assert detail['deploys'][0]['branch'] is None
    assert len(detail['log_build']) == 1


def test_github_preserva_prs_com_nos_e_workflows_mistos():
    def fetch(url, headers):
        if '/user/repos?' in url: return 200, [None, 'meta', {'full_name': 'demo/api', 'name': 'api', 'owner': 'meta', 'default_branch': 'main'}]
        return 200, {}
    adapter = GitHubAdapter(token='falso', fetch=fetch, graphql=lambda *args: {'data': {
        'r0': {'pullRequests': {'totalCount': 1, 'nodes': [None, 'meta', {'title': 'Entrega'}]}}}})
    detail = adapter.detalhe()
    assert len(detail['repos']) == 1
    assert [pr['titulo'] for pr in detail['prs']] == ['Entrega']


def test_github_workflow_e_graphql_nao_objeto():
    def fetch(url, headers):
        if '/user/repos?' in url: return 200, [{'full_name': 'demo/api', 'name': 'api', 'owner': {'login': 'demo'}, 'default_branch': 'main'}]
        if '/actions/runs?' in url: return 200, {'workflow_runs': ['metadado']}
        return 200, {'state': 'success'}
    adapter = GitHubAdapter(token='falso', fetch=fetch, graphql=lambda *args: {'data': {'r0': 'metadado'}})
    assert adapter.coletar()['repos'] == 1


def test_supabase_preserva_secoes_com_registros_mistos():
    def fetch(url, headers):
        if '/health?' in url: return 200, [None, 'meta', {'name': 'auth', 'status': 'UNHEALTHY'}]
        if '/advisors/' in url: return 200, {'lints': [None, 'meta', {'level': 'WARN', 'title': 'Aviso'}]}
        if url.endswith('/backups'): return 200, {'backups': [None, 'meta', {'inserted_at': '2030-01-01'}]}
        if url.endswith('/migrations'): return 200, [None, 'meta', {'version': '20300101'}]
        if url.endswith('/metrics'): return 200, 'node_memory_MemTotal_bytes 100\nnode_memory_MemAvailable_bytes 50\n'
        return 200, {'name': 'Demo', 'status': 'ACTIVE_HEALTHY'}
    adapter = SupabaseAdapter(token='falso', project_refs=['demo'], fetch=fetch)
    assert adapter.coletar()['status'] == 'ok'
    detail = adapter.detalhe()
    assert detail['servicos']['auth']['erros'] == 1
    assert detail['recursos']['ram_pct'] == 50
    assert detail['ultimo_backup'] == '2030-01-01'
    assert len(detail['avisos_seguranca']) == 1


@pytest.mark.parametrize('invalid', ['metadado', 42, [None]])
def test_supabase_projeto_invalido_vira_erro_sem_descartar_outras_secoes(invalid):
    def fetch(url, headers):
        if url.endswith('/projects/demo'): return 200, invalid
        if '/health?' in url: return 200, [{'name': 'auth', 'status': 'UNHEALTHY'}]
        return 200, []
    adapter = SupabaseAdapter(token='falso', project_refs=['demo'], fetch=fetch)
    assert adapter.coletar()['estado'] == 'erro'
    detail = adapter.detalhe()
    assert detail['projeto_erro'] is True
    assert detail['servicos']['auth']['erros'] == 1


def test_pc_filtra_metadados_nos_mapas_de_interfaces():
    fake = SimpleNamespace(
        net_io_counters=lambda **kwargs: {'eth': SimpleNamespace(bytes_recv=100, bytes_sent=50), 'meta': 'texto', 'nulo': None},
        net_if_stats=lambda: {'eth': SimpleNamespace(isup=True), 'meta': 'texto', 'nulo': None})
    assert _contadores_rede(fake) == (100, 50)


def test_foco_frontmatter_misto_nao_vira_itens(tmp_path):
    path = tmp_path / 'foco.md'
    path.write_text('---\nmeta: null\nlista: [1, texto]\n---\n# Foco\n## Entregas\n- Entrega\n', encoding='utf-8')
    result = FocoAdapter(path=path).coletar()
    assert result['valor']['secoes'] == [{'titulo': 'Entregas', 'itens': [{'texto': 'Entrega', 'subitens': []}]}]
