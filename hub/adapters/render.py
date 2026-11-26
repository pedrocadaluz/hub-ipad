from urllib.parse import urlencode, quote
from datetime import datetime, timezone

from .api import ApiAdapter
from .shapes import registros
from ..mask import mascarar


class RenderAdapter(ApiAdapter):
    base_url = 'https://api.render.com/v1'

    def __init__(self, token=None, owner_id=None, fetch=None, sleep=None, clock=None):
        import time
        super().__init__('render', token, 60, fetch=fetch, sleep=sleep or time.sleep)
        self.owner_id = owner_id
        self.clock = clock or (lambda: datetime.now(timezone.utc))

    def _services(self):
        data = self._get_json(self.base_url + '/services?limit=20')
        return [service for item in registros(data) if isinstance(service := item.get('service', item), dict)]

    def _deploys(self, sid, limit):
        data = self._get_json(self.base_url + f'/services/{quote(sid)}/deploys?limit={limit}')
        return [deploy for row in registros(data) if isinstance(deploy := row.get('deploy', row), dict)]

    def coletar(self):
        if not self.token: return self._missing()
        try:
            services = self._services()
            active = sum(1 for item in services if item.get('suspended') != 'suspended')
            deploy_times = []
            falhas_deploy = 0
            for service in services:
                sid = service.get('id')
                if not sid:
                    continue
                try:
                    rows = self._deploys(sid, 1)
                    deploy = rows[0] if rows else {}
                    if deploy.get('createdAt'):
                        deploy_times.append(deploy['createdAt'])
                except (PermissionError, RuntimeError):
                    falhas_deploy += 1
            latest = max(deploy_times, key=lambda value: self._timestamp(value), default=None)
            relativo = self.tempo_relativo(latest, self.clock()) or 'sem dados'
            label_servicos = 'serviço' if active == 1 else 'serviços'
            return {'estado': 'ok', 'status': 'aviso' if falhas_deploy else 'ok', 'resumo': f'{active} {label_servicos} no ar · deploy {relativo}', 'servicos': len(services)}
        except (PermissionError, RuntimeError) as error:
            return self._error(error)

    def detalhe(self, id='render', revelado=False):
        if not self.token: return {'servicos': [], 'deploys': [], 'logs': None, 'logs_privados': True}
        def load():
            services_out, deploys_out, logs = [], [], []
            try:
                services = self._services()[:10]
            except (PermissionError, RuntimeError) as error:
                return {'estado': 'erro', 'servicos': None, 'servicos_erro': True, 'deploys': None, 'deploys_erro': True, 'logs': None, 'logs_erro': True, 'logs_privados': not revelado}
            deploys_erro = False
            logs_erro = False
            for service in services:
                    sid = service.get('id')
                    services_out.append({'nome': service.get('name', ''), 'estado': 'suspenso' if service.get('suspended') == 'suspended' else 'ativo', 'ultimo_deploy_em': service.get('updatedAt')})
                    if not sid: continue
                    try:
                        for deploy in self._deploys(sid, 5):
                            deploys_out.append({'servico': service.get('name', ''), 'estado': deploy.get('status', 'unknown'), 'em': deploy.get('createdAt')})
                    except (PermissionError, RuntimeError):
                        deploys_erro = True
                    if revelado and self.owner_id:
                        try:
                            query = urlencode({'ownerId': self.owner_id, 'resource': sid, 'limit': 5})
                            log_rows = self._get_json(self.base_url + f'/logs?{query}') or []
                            for row in registros(log_rows):
                                logs.append({'hora': row.get('timestamp'), 'nivel': str(row.get('level') or 'info').lower(), 'mensagem': self.truncar(mascarar(str(row.get('message', ''))), 160)})
                        except (PermissionError, RuntimeError):
                            logs_erro = True
            return {'estado': 'aviso' if deploys_erro or logs_erro else 'ok', 'servicos': services_out, 'servicos_erro': False, 'deploys': None if deploys_erro else deploys_out[:20], 'deploys_erro': deploys_erro, 'logs': (None if logs_erro else logs) if revelado else None, 'logs_erro': logs_erro, 'logs_privados': not revelado}
        return self._cached_detail('render:logs' if revelado else 'render:summary', load)

    @staticmethod
    def _timestamp(value):
        from datetime import datetime, timezone
        try:
            if isinstance(value, (int, float)) or str(value).isdigit():
                number = float(value)
                return number / 1000 if number > 10_000_000_000 else number
            parsed = datetime.fromisoformat(str(value).replace('Z', '+00:00'))
            if parsed.tzinfo is None:
                parsed = parsed.replace(tzinfo=timezone.utc)
            return parsed.timestamp()
        except (OSError, OverflowError, TypeError, ValueError):
            return 0

