from urllib.parse import urlencode
from datetime import datetime, timezone

from .api import ApiAdapter
from .shapes import objeto, registros
from ..mask import mascarar


class VercelAdapter(ApiAdapter):
    base_url = 'https://api.vercel.com'

    def __init__(self, token=None, team_id=None, fetch=None, sleep=None, clock=None):
        import time
        super().__init__('vercel', token, 60, fetch=fetch, sleep=sleep or time.sleep)
        self.team_id = team_id
        self.clock = clock or (lambda: datetime.now(timezone.utc))

    def _list(self):
        params = {'limit': 10}
        if self.team_id: params['teamId'] = self.team_id
        data = self._get_json(self.base_url + '/v6/deployments?' + urlencode(params))
        return registros(objeto(data).get('deployments'))

    def coletar(self):
        if not self.token: return self._missing()
        try:
            deploys = self._list()
            latest = max((item.get('createdAt') for item in deploys if item.get('createdAt') is not None), key=self._timestamp, default=None)
            relativo = self.tempo_relativo(latest, self.clock()) or 'sem dados'
            return {'estado': 'ok', 'status': 'ok', 'resumo': f'Último deploy {relativo}', 'deploys': len(deploys)}
        except (PermissionError, RuntimeError) as error:
            return self._error(error)

    def detalhe(self, id='vercel', revelado=False):
        if not self.token: return {'deploys': [], 'log_build': None, 'logs_privados': True}
        def load():
            try:
                rows = self._list()
            except (PermissionError, RuntimeError) as error:
                return {'estado': 'erro', 'deploys': None, 'deploys_erro': True, 'log_build': None, 'log_build_erro': True, 'logs_privados': not revelado}
            output = []
            logs = None
            for deploy in rows[:10]:
                output.append({'projeto': deploy.get('name', ''), 'estado': {'READY':'pronto','BUILDING':'construindo','ERROR':'erro'}.get(deploy.get('state'), 'construindo'), 'branch': objeto(deploy.get('meta')).get('githubCommitRef'), 'mensagem': '', 'duracao_s': None, 'em': deploy.get('createdAt')})
            logs_erro = False
            if revelado and rows:
                try:
                    params = {'direction': 'backward', 'limit': 20}
                    team = '&' + urlencode({'teamId': self.team_id}) if self.team_id else ''
                    events = self._get_json(self.base_url + f"/v2/deployments/{rows[0].get('uid')}/events?" + urlencode(params) + team) or []
                    logs = [{'hora': None, 'mensagem': self.truncar(mascarar(str(event.get('text', ''))), 160)} for event in registros(events) if event.get('type') == 'text']
                except (PermissionError, RuntimeError):
                    logs_erro = True
            return {'estado': 'aviso' if logs_erro else 'ok', 'deploys': output, 'deploys_erro': False, 'log_build': None if logs_erro else logs, 'log_build_erro': logs_erro, 'logs_privados': not revelado}
        return self._cached_detail('vercel:logs' if revelado else 'vercel:summary', load)

    @staticmethod
    def _timestamp(value):
        try:
            number = float(value)
            return number / 1000 if number > 10_000_000_000 else number
        except (TypeError, ValueError):
            try:
                parsed = datetime.fromisoformat(str(value).replace('Z', '+00:00'))
                if parsed.tzinfo is None:
                    parsed = parsed.replace(tzinfo=timezone.utc)
                return parsed.timestamp()
            except (OSError, OverflowError, TypeError, ValueError):
                return 0

