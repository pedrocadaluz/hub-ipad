from urllib.parse import quote

from .api import ApiAdapter


class GitHubAdapter(ApiAdapter):
    base_url = 'https://api.github.com'

    def __init__(self, token=None, fetch=None, sleep=None):
        import time
        super().__init__('github', token, 60, fetch=fetch, sleep=sleep or time.sleep)

    def _repositories(self):
        result = self._get_json(self.base_url + '/user/repos?sort=pushed&per_page=5')
        return result if isinstance(result, list) else []

    def _pulls(self, repo):
        owner = repo.get('owner', {}).get('login', '')
        name = repo.get('name', '')
        if not owner or not name: return []
        value = self._get_json(f'{self.base_url}/repos/{quote(owner)}/{quote(name)}/pulls?state=open&per_page=20')
        return value if isinstance(value, list) else []

    def _ci(self, repo):
        owner = repo.get('owner', {}).get('login', '')
        name = repo.get('name', '')
        branch = repo.get('default_branch', '')
        if not owner or not name or not branch: return 'sem'
        from urllib.parse import quote
        try:
            data = self._get_json(f'{self.base_url}/repos/{quote(owner)}/{quote(name)}/commits/{quote(branch)}/check-runs?per_page=5') or {}
        except (PermissionError, RuntimeError):
            return 'sem'
        checks = data.get('check_runs', []) if isinstance(data, dict) else []
        conclusions = [str(item.get('conclusion') or item.get('status') or '').lower() for item in checks]
        if any(value in ('failure', 'cancelled', 'timed_out', 'action_required') for value in conclusions): return 'falhou'
        if any(value in ('queued', 'in_progress', 'pending') for value in conclusions): return 'rodando'
        if conclusions and all(value == 'success' for value in conclusions): return 'verde'
        return 'sem'

    def coletar(self):
        if not self.token: return self._missing()
        try:
            repos = self._repositories()
            prs = sum(len(self._pulls(repo)) for repo in repos)
            summary = f'{prs} PRs abertos · CI sem dados'
            return {'estado': 'ok', 'status': 'ok', 'resumo': summary, 'repos': len(repos)}
        except (PermissionError, RuntimeError) as error:
            return self._error(error)

    def detalhe(self, id='github', revelado=False):
        if not self.token: return {'estado': 'sem_dados', 'repos': [], 'prs': []}
        def load():
            try:
                repos_out, prs_out = [], []
                for repo in self._repositories():
                    owner = repo.get('owner', {}).get('login', '')
                    name = repo.get('name', '')
                    pull_requests = self._pulls(repo)
                    repos_out.append({'nome': self.truncar(repo.get('full_name', name), 80), 'branch': repo.get('default_branch'), 'ultimo_push_em': repo.get('pushed_at'), 'prs_abertos': len(pull_requests), 'ci': self._ci(repo)})
                    for pr in pull_requests[:10]:
                        prs_out.append({'titulo': self.truncar(pr.get('title', ''), 120), 'repo': repo.get('full_name', name), 'aberto_em': pr.get('created_at'), 'ci': 'sem'})
                return {'repos': repos_out, 'prs': prs_out}
            except (PermissionError, RuntimeError) as error:
                return self._error(error)
        return self._cached_detail('github', load)
