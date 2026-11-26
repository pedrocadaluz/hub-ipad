from datetime import datetime, timedelta, timezone

from hub.adapters.github import GitHubAdapter
from hub.adapters.render import RenderAdapter
from hub.adapters.supabase import SupabaseAdapter
from hub.adapters.vercel import VercelAdapter


def test_supabase_health_envia_servicos_obrigatorios():
    urls = []

    def fetch(url, headers):
        urls.append(url)
        if '/health?' in url:
            return 200, []
        if '/advisors/security' in url:
            return 200, {'lints': []}
        if '/analytics/endpoints/metrics' in url:
            return 200, ''
        if '/database/backups' in url:
            return 200, {'backups': []}
        if '/database/migrations' in url:
            return 200, []
        return 200, {'name': 'Projeto demo', 'status': 'ACTIVE_HEALTHY'}

    SupabaseAdapter(token='falso', project_refs=['proj-demo'], fetch=fetch).detalhe('proj-demo')

    assert any('/health?services=auth%2Cdb%2Crealtime%2Crest%2Cstorage' in url for url in urls)


def test_supabase_detalhe_preserva_secoes_quando_metricas_falham():
    def fetch(url, headers):
        if '/analytics/endpoints/metrics' in url:
            return 403, {}
        if '/health?' in url:
            return 200, [{'name': 'auth', 'status': 'ACTIVE_HEALTHY'}]
        if '/advisors/security' in url:
            return 200, {'lints': []}
        if '/database/backups' in url:
            return 200, {'backups': []}
        if '/database/migrations' in url:
            return 200, []
        return 200, {'name': 'Projeto demo', 'status': 'ACTIVE_HEALTHY'}

    result = SupabaseAdapter(token='falso', project_refs=['proj-demo'], fetch=fetch).detalhe('proj-demo')

    assert result['estado'] == 'ok'
    assert result['recursos']['cpu_pct'] is None
    assert result['metricas_erro'] is True
    assert result['servicos']['auth']['erros'] == 0


def test_github_ci_vermelho_e_aviso_e_nao_erro():
    repos = [{'full_name': 'dono/projeto-demo', 'owner': {'login': 'dono'}, 'name': 'projeto-demo', 'default_branch': 'main'}]

    def fetch(url, headers):
        if '/user/repos' in url:
            return 200, repos
        if '/actions/runs' in url:
            return 200, {'workflow_runs': [{'status': 'completed', 'conclusion': 'failure'}]}
        if '/commits/' in url:
            return 200, {'state': 'failure'}
        raise AssertionError(url)

    adapter = GitHubAdapter(token='falso', fetch=fetch, graphql=lambda *_: {'data': {'r0': {'pullRequests': {'totalCount': 0, 'nodes': []}}}})

    assert adapter.coletar()['status'] == 'aviso'


def test_github_preserva_repos_quando_graphql_falha():
    repos = [{'full_name': 'dono/projeto-demo', 'owner': {'login': 'dono'}, 'name': 'projeto-demo', 'default_branch': 'main'}]

    def fetch(url, headers):
        if '/user/repos' in url:
            return 200, repos
        if '/actions/runs' in url:
            return 200, {'workflow_runs': []}
        if '/commits/' in url:
            return 200, {'state': 'success'}
        raise AssertionError(url)

    adapter = GitHubAdapter(token='falso', fetch=fetch, graphql=lambda *_: (_ for _ in ()).throw(RuntimeError('erro fixture')))
    result = adapter.detalhe()

    assert result['repos'][0]['nome'] == 'dono/projeto-demo'
    assert result['prs'] is None
    assert result['prs_erro'] is True


def test_github_falha_de_api_retorna_erro_no_resumo():
    repos = [{'full_name': 'dono/projeto-demo', 'owner': {'login': 'dono'}, 'name': 'projeto-demo', 'default_branch': 'main'}]

    def fetch(url, headers):
        if '/user/repos' in url:
            return 200, repos
        return 403, {}

    adapter = GitHubAdapter(token='falso', fetch=fetch, graphql=lambda *_: {'data': {'r0': {'pullRequests': {'totalCount': 0, 'nodes': []}}}})

    assert adapter.coletar()['status'] == 'erro'


def test_render_detalhe_preserva_servicos_se_um_deploy_falha():
    def fetch(url, headers):
        if '/services?' in url:
            return 200, [{'service': {'id': 'svc-demo', 'name': 'api-demo'}}]
        if '/deploys?' in url:
            return 403, {}
        raise AssertionError(url)

    result = RenderAdapter(token='falso', fetch=fetch).detalhe()

    assert result['servicos'][0]['nome'] == 'api-demo'
    assert result['deploys'] is None
    assert result['deploys_erro'] is True


def test_render_resumo_usa_data_do_deploy():
    agora = datetime(2026, 11, 26, 15, tzinfo=timezone.utc)
    deploy_em = int((agora - timedelta(hours=2)).timestamp() * 1000)

    def fetch(url, headers):
        if '/services?' in url:
            return 200, [{'service': {'id': 'svc-demo', 'name': 'api-demo'}}]
        if '/deploys?' in url:
            return 200, [{'deploy': {'createdAt': deploy_em, 'status': 'live'}}]
        raise AssertionError(url)

    result = RenderAdapter(token='falso', fetch=fetch, clock=lambda: agora).coletar()

    assert result['resumo'] == '1 serviço no ar · deploy há 2 h'


def test_vercel_resumo_usa_data_do_deploy_mais_recente():
    agora = datetime(2026, 11, 26, 15, tzinfo=timezone.utc)
    deploy_em = int((agora - timedelta(hours=2)).timestamp() * 1000)
    adapter = VercelAdapter(token='falso', fetch=lambda *_: (200, {'deployments': [{'createdAt': deploy_em}]}), clock=lambda: agora)

    assert adapter.coletar()['resumo'] == 'Último deploy há 2 h'


def test_vercel_preserva_deploys_se_eventos_de_log_falharem():
    def fetch(url, headers):
        if '/v6/deployments' in url:
            return 200, {'deployments': [{'uid': 'dep-demo', 'createdAt': 1, 'state': 'READY'}]}
        if '/events?' in url:
            return 403, {}
        raise AssertionError(url)

    result = VercelAdapter(token='falso', fetch=fetch).detalhe(revelado=True)

    assert len(result['deploys']) == 1
    assert result['log_build'] is None
    assert result['log_build_erro'] is True
