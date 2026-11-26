import json
from datetime import datetime, timezone

import pytest

from hub.adapters.github import GitHubAdapter
from hub.adapters.render import RenderAdapter
from hub.adapters.vercel import VercelAdapter
from hub.adapters.supabase import SupabaseAdapter


def test_token_ausente_sem_dados():
    for adapter in [GitHubAdapter(token=''), RenderAdapter(token=''), VercelAdapter(token=''), SupabaseAdapter(token='')]:
        assert adapter.coletar()['estado'] == 'sem_dados'


def test_429_recua():
    calls = []
    def fetch(url, headers):
        calls.append(url)
        return (429, None) if len(calls) == 1 else (200, {'items': []})
    adapter = GitHubAdapter(token='inventado', fetch=fetch, sleep=lambda _: None)
    assert adapter._get_json('https://example.invalid') == {'items': []}
    assert len(calls) == 2


def test_token_nao_vaza_na_resposta():
    secret = 'TOKEN_DE_TESTE_NAO_REAL'
    def fetch(url, headers):
        assert headers.get('Authorization') == f'Bearer {secret}'
        return 401, {'message': f'bad token {secret}'}
    result = GitHubAdapter(token=secret, fetch=fetch).coletar()
    assert result['estado'] == 'erro'
    assert secret not in json.dumps(result)


def test_log_vem_mascarado():
    def fetch(url, headers):
        if '/services?' in url:
            return 200, [{'service': {'id': 'service-demo', 'name': 'api-demo', 'updatedAt': '2026-01-01T00:00:00Z'}}]
        if '/deploys?' in url:
            return 200, []
        return 200, [{'timestamp': datetime.now(timezone.utc).isoformat(), 'level': 'error', 'message': 'falha no contato ana@example.com'}]
    adapter = RenderAdapter(token='inventado', owner_id='owner-demo', fetch=fetch)
    detail = adapter.detalhe('service-demo', revelado=True)
    assert 'ana@example.com' not in json.dumps(detail)
    assert detail['logs'][0]['mensagem'] != 'falha no contato ana@example.com'


def test_supabase_agrega_avisos_por_servico():
    fixture = {
        'project': {'ref': 'proj-demo', 'name': 'demo', 'status': 'ACTIVE_HEALTHY', 'compute': 'micro'},
        'health': [{'name': 'auth', 'status': 'ACTIVE_UNHEALTHY'}, {'name': 'db', 'status': 'ACTIVE_HEALTHY'}],
        'advisors': [{'level': 'WARN', 'title': 'RLS check'}],
    }
    def fetch(url, headers):
        if url.endswith('/health'): return 200, fixture['health']
        if url.endswith('/advisors/security'): return 200, fixture['advisors']
        return 200, fixture['project']
    result = SupabaseAdapter(token='inventado', project_refs=['proj-demo'], fetch=fetch).detalhe('proj-demo')
    assert result['servicos']['auth']['erros'] == 1
    assert result['servicos']['postgres']['avisos'] >= 0
    assert len(result['avisos_seguranca']) == 1


def test_fixture_de_servicos_e_inventada():
    import json
    from pathlib import Path
    fixture = json.loads((Path(__file__).parent / 'fixtures' / 'render_services.json').read_text(encoding='utf-8-sig'))
    adapter = RenderAdapter(token='inventado', fetch=lambda url, headers: (200, fixture))
    assert adapter.coletar()['servicos'] == 1

from datetime import datetime, timezone

from hub.adapters.render import RenderAdapter


def test_render_privacidade_nao_reusa_cache_aberto():
    calls = []
    def fetch(url, headers):
        calls.append(url)
        if '/services?' in url: return 200, [{'service': {'id': 'service-demo', 'name': 'api-demo'}}]
        if '/deploys?' in url: return 200, []
        return 200, [{'timestamp': datetime.now(timezone.utc).isoformat(), 'level': 'error', 'message': 'token fake abcdefghijklmnopqrstuvwxyz12345678901234567890'}]
    adapter = RenderAdapter(token='inventado', owner_id='owner-demo', fetch=fetch)
    private = adapter.detalhe(revelado=True)
    hidden = adapter.detalhe(revelado=False)
    assert private['logs']
    assert hidden['logs'] is None
    assert hidden['logs_privados'] is True
from hub.adapters.api import ApiAdapter


def test_trunca_texto_longo_com_reticencias():
    value = ApiAdapter.truncar('x' * 200, 80)
    assert len(value) == 80
    assert value.endswith('...')
