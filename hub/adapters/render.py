from urllib.parse import urlencode, quote

from .api import ApiAdapter
from ..mask import mascarar


class RenderAdapter(ApiAdapter):
    base_url = 'https://api.render.com/v1'

    def __init__(self, token=None, owner_id=None, fetch=None, sleep=None):
        import time
        super().__init__('render', token, 60, fetch=fetch, sleep=sleep or time.sleep)
        self.owner_id = owner_id

    def _services(self):
        data = self._get_json(self.base_url + '/services?limit=20')
        return [item.get('service', item) for item in (data or []) if isinstance(item, dict)]

    def coletar(self):
        if not self.token: return self._missing()
        try:
            services = self._services()
            active = sum(1 for item in services if item.get('suspended') != 'suspended')
            return {'estado': 'ok', 'status': 'ok', 'resumo': f'{active} serviços listados', 'servicos': len(services)}
        except (PermissionError, RuntimeError) as error:
            return self._error(error)

    def detalhe(self, id='render', revelado=False):
        if not self.token: return {'servicos': [], 'deploys': [], 'logs': None, 'logs_privados': True}
        def load():
            try:
                services_out, deploys_out, logs = [], [], []
                for service in self._services()[:10]:
                    sid = service.get('id')
                    services_out.append({'nome': service.get('name', ''), 'estado': 'suspenso' if service.get('suspended') == 'suspended' else 'ativo', 'ultimo_deploy_em': service.get('updatedAt')})
                    if not sid: continue
                    data = self._get_json(self.base_url + f'/services/{quote(sid)}/deploys?limit=5') or []
                    for row in data:
                        deploy = row.get('deploy', row) if isinstance(row, dict) else {}
                        deploys_out.append({'servico': service.get('name', ''), 'estado': deploy.get('status', 'unknown'), 'em': deploy.get('createdAt')})
                    if revelado and self.owner_id:
                        query = urlencode({'ownerId': self.owner_id, 'resource': sid, 'limit': 5})
                        log_rows = self._get_json(self.base_url + f'/logs?{query}') or []
                        for row in log_rows:
                            logs.append({'hora': row.get('timestamp'), 'nivel': row.get('level', 'info').lower(), 'mensagem': self.truncar(mascarar(str(row.get('message', ''))), 160)})
                return {'servicos': services_out, 'deploys': deploys_out[:20], 'logs': logs if revelado else None, 'logs_privados': not revelado}
            except (PermissionError, RuntimeError) as error:
                return self._error(error)
        return self._cached_detail('render:logs' if revelado else 'render:summary', load)

