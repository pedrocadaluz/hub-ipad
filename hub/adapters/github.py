from __future__ import annotations

import json
from pathlib import Path
import time
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

from .api import ApiAdapter
from .shapes import objeto, registros


class GitHubAdapter(ApiAdapter):
    base_url = 'https://api.github.com'
    limite_selecao = 30
    ttl_repos_s = 300

    def __init__(self, token=None, fetch=None, sleep=None, graphql=None, preferencias_file=None, clock=None):
        super().__init__('github', token, 300, fetch=fetch, sleep=sleep or time.sleep)
        # O resumo agrega ate 30 repositorios; timeout_s continua sendo por HTTP.
        self.timeout_coleta_s = 120
        self.graphql = graphql
        self.preferencias_file = Path(preferencias_file) if preferencias_file else None
        self._clock = clock or time.monotonic
        self._repos_cache: tuple[float, list[dict]] | None = None
        self._selecao: list[str] | None = self._ler_selecao()

    def _ler_selecao(self):
        if not self.preferencias_file:
            return None
        try:
            value = json.loads(self.preferencias_file.read_text(encoding='utf-8'))
            repos = value.get('github_repos_selecionados')
            return repos if isinstance(repos, list) and all(isinstance(repo, str) for repo in repos) else None
        except (OSError, ValueError, AttributeError):
            return None

    def _repositories(self):
        now = self._clock()
        if self._repos_cache and now - self._repos_cache[0] < self.ttl_repos_s:
            return list(self._repos_cache[1])
        result = []
        page = 1
        while True:
            url = f'{self.base_url}/user/repos?affiliation=owner&sort=pushed&direction=desc&per_page=100&page={page}'
            value = self._get_json(url)
            batch = value if isinstance(value, list) else []
            result.extend(repo for repo in batch if isinstance(repo, dict) and repo.get('full_name'))
            if len(batch) < 100:
                break
            page += 1
        result.sort(key=lambda repo: repo.get('pushed_at') or '', reverse=True)
        self._repos_cache = (now, result)
        return list(result)

    def _selecionados(self, repos):
        if self._selecao is None:
            return repos[:5]
        escolhidos = set(self._selecao)
        return [repo for repo in repos if repo.get('full_name') in escolhidos]

    def lista_repositorios(self):
        repos = self._repositories()
        selecionados = {repo.get('full_name') for repo in self._selecionados(repos)}
        return {
            'repos': [
                {'nome': repo.get('full_name'), 'privado': bool(repo.get('private')), 'ultimo_push_em': repo.get('pushed_at'), 'selecionado': repo.get('full_name') in selecionados}
                for repo in repos
            ],
            'total': len(repos),
            'limite_selecao': self.limite_selecao,
        }

    def salvar_selecao(self, nomes):
        if not isinstance(nomes, list) or len(nomes) > self.limite_selecao or any(not isinstance(nome, str) for nome in nomes):
            raise ValueError('Seleção inválida.')
        if len(set(nomes)) != len(nomes):
            raise ValueError('Seleção inválida.')
        disponiveis = {repo.get('full_name') for repo in self._repositories()}
        if any(nome not in disponiveis for nome in nomes):
            raise ValueError('Seleção inválida.')
        self._selecao = list(nomes)
        self._details.pop('github', None)
        if self.preferencias_file:
            self.preferencias_file.parent.mkdir(parents=True, exist_ok=True)
            temporary = self.preferencias_file.with_suffix('.tmp')
            temporary.write_text(json.dumps({'github_repos_selecionados': self._selecao}, ensure_ascii=False), encoding='utf-8')
            temporary.replace(self.preferencias_file)
        return list(self._selecao)

    def _graphql(self, repos):
        started = time.perf_counter()
        url = 'https://api.github.com/graphql'
        try:
            result = self._graphql_request(repos)
        except Exception as error:
            self._registrar_diagnostico(url, type(error).__name__, started)
            raise
        self._registrar_diagnostico(url, 200, started)
        return result

    def _graphql_request(self, repos):
        fields = []
        variables = {}
        declarations = []
        for index, repo in enumerate(repos):
            owner = objeto(repo.get('owner')).get('login', '')
            name = repo.get('name', '')
            owner_key, name_key = f'owner{index}', f'name{index}'
            variables[owner_key], variables[name_key] = owner, name
            declarations.extend([f'${owner_key}: String!', f'${name_key}: String!'])
            fields.append(f'''r{index}: repository(owner: ${owner_key}, name: ${name_key}) {{
                pullRequests(states: OPEN, first: 20) {{ totalCount nodes {{ title createdAt }} }}
            }}''')
        if not fields:
            return {}
        query = 'query (' + ', '.join(declarations) + ') { ' + ' '.join(fields) + ' }'
        if self.graphql:
            value = self.graphql(query, variables)
        else:
            payload = json.dumps({'query': query, 'variables': variables}).encode('utf-8')
            headers = {'Accept': 'application/json', 'Content-Type': 'application/json', 'Authorization': f'Bearer {self.token}'}
            value = None
            for attempt in range(3):
                try:
                    request = Request('https://api.github.com/graphql', data=payload, headers=headers, method='POST')
                    with urlopen(request, timeout=self.timeout_s) as response:
                        value = json.loads(response.read().decode('utf-8'))
                    break
                except HTTPError as error:
                    if error.code == 429 and attempt < 2:
                        try:
                            delay = min(5, max(.1, float(error.headers.get('Retry-After', (attempt + 1) * .25))))
                        except ValueError:
                            delay = (attempt + 1) * .25
                        self.sleep(delay)
                        continue
                    if error.code in (401, 403):
                        raise PermissionError('Credencial inválida ou sem permissão de leitura.') from None
                    raise RuntimeError('Falha ao consultar serviço externo.') from None
                except (URLError, TimeoutError, OSError, json.JSONDecodeError):
                    raise RuntimeError('Serviço indisponível no momento.') from None
            if value is None:
                raise RuntimeError('Limite temporário da API.')
        if not isinstance(value, dict) or value.get('errors'):
            raise RuntimeError('Falha ao consultar serviço externo.')
        return objeto(value.get('data'))

    def _estado_ci(self, repo):
        owner = objeto(repo.get('owner')).get('login', '')
        name = repo.get('name', '')
        branch = repo.get('default_branch', '')
        if not owner or not name or not branch:
            return 'sem'
        base = f'{self.base_url}/repos/{quote(owner)}/{quote(name)}'
        workflow_state = 'sem'
        combined_state = 'sem'
        try:
            runs = self._get_json(f'{base}/actions/runs?branch={quote(branch, safe="")}&per_page=1') or {}
            valid_runs = registros(objeto(runs).get('workflow_runs'))
            latest = valid_runs[0] if valid_runs else None
            if latest:
                status = str(latest.get('status') or '').lower()
                conclusion = str(latest.get('conclusion') or '').lower()
                if status != 'completed':
                    workflow_state = 'rodando' if status in ('queued', 'in_progress', 'waiting', 'pending', 'requested') else 'sem'
                elif conclusion == 'success':
                    workflow_state = 'verde'
                elif conclusion in ('failure', 'cancelled', 'timed_out', 'action_required'):
                    workflow_state = 'falhou'
        except (PermissionError, RuntimeError):
            workflow_state = 'erro'
        try:
            combined = self._get_json(f'{base}/commits/{quote(branch, safe="")}/status') or {}
            state = str(combined.get('state') or '').lower() if isinstance(combined, dict) else ''
            combined_state = {'success': 'verde', 'failure': 'falhou', 'error': 'falhou', 'pending': 'rodando'}.get(state, 'sem')
        except (PermissionError, RuntimeError):
            combined_state = 'erro'
        if 'erro' in (workflow_state, combined_state):
            return 'erro'
        if 'falhou' in (workflow_state, combined_state):
            return 'falhou'
        if 'rodando' in (workflow_state, combined_state):
            return 'rodando'
        return 'verde' if workflow_state == combined_state == 'verde' else 'sem'

    def _detalhe_atual(self):
        repos = self._selecionados(self._repositories())
        if not repos:
            return {'repos': [], 'prs': []}
        try:
            data = self._graphql(repos)
            prs_erro = False
        except (PermissionError, RuntimeError):
            data = {}
            prs_erro = True
        repos_out, prs_out = [], []
        for index, repo in enumerate(repos):
            info = objeto(data.get(f'r{index}'))
            pulls = objeto(info.get('pullRequests'))
            nodes = registros(pulls.get('nodes'))
            full_name = repo.get('full_name', repo.get('name', ''))
            ci = self._estado_ci(repo)
            repos_out.append({
                'nome': self.truncar(full_name, 80),
                'branch': repo.get('default_branch'),
                'ultimo_push_em': repo.get('pushed_at'),
                'prs_abertos': None if prs_erro else int(pulls.get('totalCount') or 0),
                'ci': ci,
                'ci_erro': ci == 'erro',
            })
            for pr in nodes[:10]:
                prs_out.append({'titulo': self.truncar(pr.get('title', ''), 120), 'repo': full_name, 'aberto_em': pr.get('createdAt'), 'ci': 'sem'})
        return {'estado': 'aviso' if prs_erro else 'ok', 'repos': repos_out, 'prs': None if prs_erro else prs_out, 'prs_erro': prs_erro, 'repos_erro': False}

    def coletar(self):
        if not self.token:
            return self._missing()
        started = time.perf_counter()
        stage = 'consultar_dados_resumo'
        try:
            detail = self._detalhe_atual()
            stage = 'montar_resumo'
            count = sum(repo['prs_abertos'] or 0 for repo in detail['repos'])
            states = [repo['ci'] for repo in detail['repos']]
            status = 'erro' if detail.get('prs_erro') or 'erro' in states else ('aviso' if 'falhou' in states or 'sem' in states else 'ok')
            label = 'vermelho' if status == 'erro' else 'com alertas' if status == 'aviso' else 'rodando' if 'rodando' in states else 'verde'
            return {'estado': 'ok', 'status': status, 'resumo': f'{count} PRs abertos · CI {label}', 'repos': len(detail['repos'])}
        except Exception as error:
            if self._diagnostico:
                try:
                    self._diagnostico.registrar_comando(self.id, stage, None,
                        (time.perf_counter() - started) * 1000, type(error).__name__)
                except OSError:
                    pass
            if stage == 'consultar_dados_resumo' and isinstance(error, (PermissionError, RuntimeError)):
                return self._error(error)
            return {'estado': 'erro', 'status': 'erro', 'resumo': 'Falha ao montar o resumo'}

    def detalhe(self, id='github', revelado=False):
        if not self.token:
            return {'estado': 'sem_dados', 'repos': [], 'prs': []}
        try:
            return self._cached_detail('github', self._detalhe_atual)
        except (PermissionError, RuntimeError):
            return {'estado': 'erro', 'repos': None, 'prs': None, 'repos_erro': True, 'prs_erro': True}
