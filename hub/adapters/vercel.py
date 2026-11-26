from urllib.parse import urlencode

from .api import ApiAdapter
from ..mask import mascarar


class VercelAdapter(ApiAdapter):
    base_url = 'https://api.vercel.com'

    def __init__(self, token=None, team_id=None, fetch=None, sleep=None):
        import time
        super().__init__('vercel', token, 60, fetch=fetch, sleep=sleep or time.sleep)
        self.team_id = team_id

    def _list(self):
        params = {'limit': 10}
        if self.team_id: params['teamId'] = self.team_id
        data = self._get_json(self.base_url + '/v6/deployments?' + urlencode(params))
        return (data or {}).get('deployments', [])

    def coletar(self):
        if not self.token: return self._missing()
        try:
            deploys = self._list()
            return {'estado': 'ok', 'status': 'ok', 'resumo': f'Último deploy há {len(deploys)} registros', 'deploys': len(deploys)}
        except (PermissionError, RuntimeError) as error:
            return self._error(error)

    def detalhe(self, id='vercel', revelado=False):
        if not self.token: return {'deploys': [], 'log_build': None, 'logs_privados': True}
        def load():
            try:
                rows = self._list()
                output = []
                logs = None
                for deploy in rows[:10]:
                    output.append({'projeto': deploy.get('name', ''), 'estado': {'READY':'pronto','BUILDING':'construindo','ERROR':'erro'}.get(deploy.get('state'), 'construindo'), 'branch': deploy.get('meta', {}).get('githubCommitRef'), 'mensagem': '', 'duracao_s': None, 'em': deploy.get('createdAt')})
                if revelado and rows:
                    params = {'direction': 'backward', 'limit': 20}
                    team = '&' + urlencode({'teamId': self.team_id}) if self.team_id else ''
                    events = self._get_json(self.base_url + f"/v2/deployments/{rows[0].get('uid')}/events?" + urlencode(params) + team) or []
                    logs = [{'hora': None, 'mensagem': self.truncar(mascarar(str(event.get('text', ''))), 160)} for event in events if event.get('type') == 'text']
                return {'deploys': output, 'log_build': logs, 'logs_privados': not revelado}
            except (PermissionError, RuntimeError) as error:
                return self._error(error)
        return self._cached_detail('vercel:logs' if revelado else 'vercel:summary', load)

