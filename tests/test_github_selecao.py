import json
from urllib.parse import parse_qs, urlparse

import pytest

from hub.adapters.github import GitHubAdapter


def repo(index):
    return {'full_name': f'pedro/repo-{index}', 'name': f'repo-{index}', 'owner': {'login': 'pedro'}, 'private': index % 2 == 0, 'pushed_at': f'2026-11-{26 - index:02d}T00:00:00Z', 'default_branch': 'main'}


def graphql_for(query, variables):
    count = len(variables) // 2
    return {'data': {f'r{index}': {'pullRequests': {'totalCount': 0, 'nodes': []}} for index in range(count)}}


def make_adapter(tmp_path, repos, graphql=graphql_for):
    pages = [repos[index:index + 100] for index in range(0, len(repos), 100)] or [[]]
    def fetch(url, headers):
        if '/user/repos?' not in url:
            return 200, {}
        page = int(parse_qs(urlparse(url).query)['page'][0])
        return 200, pages[page - 1] if page <= len(pages) else []
    return GitHubAdapter(token='fake-token-not-real', fetch=fetch, graphql=graphql, preferencias_file=tmp_path / 'preferencias.json')


def test_lista_todos_os_repos_com_paginacao(tmp_path):
    adapter = make_adapter(tmp_path, [repo(i) for i in range(105)])
    value = adapter.lista_repositorios()
    assert value['total'] == 105
    assert len(value['repos']) == 105
    assert value['repos'][0]['nome'] == 'pedro/repo-0'
    assert value['limite_selecao'] == 30


def test_selecao_persiste_em_preferencias(tmp_path):
    repos = [repo(i) for i in range(7)]
    adapter = make_adapter(tmp_path, repos)
    adapter.salvar_selecao(['pedro/repo-6', 'pedro/repo-2'])
    reloaded = make_adapter(tmp_path, repos)
    value = reloaded.lista_repositorios()
    assert [item['nome'] for item in value['repos'] if item['selecionado']] == ['pedro/repo-2', 'pedro/repo-6']
    assert (tmp_path / 'preferencias.json').exists()


def test_selecao_acima_do_limite_recusada(tmp_path):
    adapter = make_adapter(tmp_path, [repo(i) for i in range(31)])
    with pytest.raises(ValueError):
        adapter.salvar_selecao([f'pedro/repo-{i}' for i in range(31)])


def test_detalhe_usa_so_selecionados(tmp_path):
    repos = [repo(i) for i in range(8)]
    seen = {}
    def graphql(query, variables):
        seen.update(variables)
        return graphql_for(query, variables)
    adapter = make_adapter(tmp_path, repos, graphql)
    adapter.salvar_selecao(['pedro/repo-2', 'pedro/repo-6'])
    detail = adapter.detalhe()
    assert [item['nome'] for item in detail['repos']] == ['pedro/repo-2', 'pedro/repo-6']
    assert len(seen) == 4


def test_sem_selecao_usa_5_mais_recentes(tmp_path):
    repos = [repo(i) for i in range(8)]
    adapter = make_adapter(tmp_path, repos)
    detail = adapter.detalhe()
    assert len(detail['repos']) == 5
    assert [item['nome'] for item in detail['repos']] == [f'pedro/repo-{i}' for i in range(5)]


def test_token_nao_vaza(tmp_path):
    token = 'token-privado-de-teste'
    def fetch(url, headers):
        assert headers['Authorization'] == f'Bearer {token}'
        return 401, {'message': f'credencial recusada {token}'}
    adapter = GitHubAdapter(token=token, fetch=fetch, graphql=graphql_for, preferencias_file=tmp_path / 'preferencias.json')
    result = adapter.coletar()
    assert result['estado'] == 'erro'
    assert token not in json.dumps(result)


def test_ci_usa_actions_e_status_combinado_sem_check_runs(tmp_path):
    repo_data = repo(1)
    urls = []
    def fetch(url, headers):
        urls.append(url)
        if '/user/repos?' in url:
            return 200, [repo_data]
        if '/actions/runs?' in url:
            return 200, {'workflow_runs': [{'status': 'completed', 'conclusion': 'success'}]}
        if url.endswith('/commits/main/status'):
            return 200, {'state': 'failure'}
        raise AssertionError(url)
    def graphql(query, variables):
        assert 'statusCheckRollup' not in query
        return {'data': {'r0': {'pullRequests': {'totalCount': 0, 'nodes': []}}}}
    adapter = GitHubAdapter(token='fake-token', fetch=fetch, graphql=graphql, preferencias_file=tmp_path / 'preferencias.json')
    detail = adapter.detalhe()
    assert detail['repos'][0]['ci'] == 'falhou'
    assert any('/actions/runs?branch=main&per_page=1' in url for url in urls)
    assert any('/commits/main/status' in url for url in urls)
    assert not any('check-runs' in url for url in urls)


def test_readme_documenta_permissoes_fine_grained_sem_checks():
    from pathlib import Path
    readme = (Path(__file__).parents[1] / 'README.md').read_text(encoding='utf-8')
    linha = next(line for line in readme.splitlines() if line.startswith('- GitHub:'))
    assert 'Actions read' in linha and 'Commit statuses read' in linha
    assert 'Checks' not in linha
