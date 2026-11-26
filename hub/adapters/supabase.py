from urllib.parse import quote

from .api import ApiAdapter


class SupabaseAdapter(ApiAdapter):
    base_url = 'https://api.supabase.com/v1'

    def __init__(self, token=None, project_refs=None, fetch=None, sleep=None):
        import time
        super().__init__('supabase', token, 60, fetch=fetch, sleep=sleep or time.sleep)
        self.project_refs = list(project_refs or [])

    def _project(self, ref):
        return self._get_json(self.base_url + f'/projects/{quote(ref)}')

    def _health(self, ref):
        return self._get_json(self.base_url + f'/projects/{quote(ref)}/health') or []

    def _advisors(self, ref):
        data = self._get_json(self.base_url + f'/projects/{quote(ref)}/advisors/security') or []
        return data.get('lints', []) if isinstance(data, dict) else data

    def _aggregate(self, ref):
        project = self._project(ref) or {}
        health = self._health(ref)
        advisors = self._advisors(ref)
        backups_data = self._get_json(self.base_url + f'/projects/{quote(ref)}/database/backups') or {}
        migrations_data = self._get_json(self.base_url + f'/projects/{quote(ref)}/database/migrations') or []
        disk_data = self._get_json(self.base_url + f'/projects/{quote(ref)}/config/disk/util') or {}
        services = {name: {'avisos': 0, 'erros': 0, 'serie': []} for name in ['postgres', 'edge_functions', 'auth', 'storage', 'realtime']}
        mapping = {'db': 'postgres', 'postgres': 'postgres', 'edge_functions': 'edge_functions', 'auth': 'auth', 'storage': 'storage', 'realtime': 'realtime'}
        for item in health if isinstance(health, list) else []:
            key = mapping.get(str(item.get('name', '')).lower())
            if key and 'UNHEALTHY' in str(item.get('status', '')).upper():
                services[key]['erros'] += 1
        warnings = []
        for item in advisors if isinstance(advisors, list) else []:
            level = str(item.get('level', '')).lower()
            warnings.append({'mensagem': str(item.get('title') or item.get('name') or 'Aviso de segurança')[:160]})
            if level in ('warn', 'warning', 'info'):
                services['postgres']['avisos'] += 1
        backups = backups_data.get('backups', []) if isinstance(backups_data, dict) else []
        latest_backup = max((item.get('inserted_at') for item in backups if item.get('inserted_at')), default=None)
        latest_migration = max((item.get('inserted_at') or item.get('created_at') or item.get('version') for item in migrations_data if isinstance(item, dict) and (item.get('inserted_at') or item.get('created_at') or item.get('version'))), default=None) if isinstance(migrations_data, list) else None
        disk_metrics = disk_data.get('metrics', {}) if isinstance(disk_data, dict) else {}
        disk_pct = round(disk_metrics['fs_used_bytes'] * 100 / disk_metrics['fs_size_bytes']) if disk_metrics.get('fs_size_bytes') else None
        return {'projeto': project.get('name', ref), 'status': 'saudavel' if str(project.get('status', '')).upper() == 'ACTIVE_HEALTHY' else 'aviso', 'compute': project.get('compute', project.get('compute_size')), 'ultima_migration': latest_migration, 'ultimo_backup': latest_backup, 'recursos': {'cpu_pct': None, 'disco_pct': disk_pct, 'ram_pct': None, 'conexoes': [0, 0]}, 'servicos': services, 'avisos_seguranca': warnings}

    def coletar(self):
        if not self.token or not self.project_refs: return self._missing()
        try:
            rows = [self._project(ref) or {} for ref in self.project_refs[:10]]
            warnings = sum(1 for project in rows if project.get('status') != 'ACTIVE_HEALTHY')
            label = 'saudável' if not warnings else f'{warnings} projeto(s) com aviso'
            return {'estado': 'ok', 'status': 'aviso' if warnings else 'ok', 'resumo': label, 'projetos': len(rows)}
        except (PermissionError, RuntimeError) as error:
            return self._error(error)

    def detalhe(self, id=None, revelado=False):
        ref = id if id in self.project_refs else (self.project_refs[0] if self.project_refs else None)
        if not self.token or not ref: return {'estado': 'sem_dados'}
        return self._cached_detail('supabase:' + ref, lambda: self._aggregate(ref))
