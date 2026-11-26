from urllib.parse import quote, urlencode
import re

from .api import ApiAdapter
from .shapes import registros


def parse_metrics(raw):
    values = {}
    if not isinstance(raw, str):
        return values
    sample_pattern = re.compile(r'^([A-Za-z_:][A-Za-z0-9_:]*)(?:\{([^}]*)\})?\s+(-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?)')
    label_pattern = re.compile(r'([A-Za-z_][A-Za-z0-9_]*)="((?:\\.|[^"])*)"')
    for line in raw.splitlines():
        if not line or line.startswith('#'):
            continue
        match = sample_pattern.match(line)
        if not match:
            continue
        labels = dict(label_pattern.findall(match.group(2) or ''))
        values.setdefault(match.group(1), []).append((labels, float(match.group(3))))
    return values


def calcular_cpu_pct(before, after, elapsed_s):
    if elapsed_s <= 0:
        return None
    def by_cpu(sample):
        rows = sample.get('node_cpu_seconds_total', [])
        return {labels.get('cpu'): value for labels, value in rows if labels.get('mode') == 'idle' and labels.get('cpu')}
    previous = by_cpu(before)
    current = by_cpu(after)
    cpus = set(previous) & set(current)
    online = sum(value for _, value in after.get('node_cpu_online', []))
    if not cpus or online <= 0:
        online = len(cpus)
    if not cpus or online <= 0:
        return None
    idle_delta = sum(max(0.0, current[cpu] - previous[cpu]) for cpu in cpus)
    busy_pct = (1 - idle_delta / (elapsed_s * online)) * 100
    return max(0, min(100, round(busy_pct)))


class SupabaseAdapter(ApiAdapter):
    base_url = 'https://api.supabase.com/v1'

    def __init__(self, token=None, project_refs=None, fetch=None, sleep=None):
        import time
        super().__init__('supabase', token, 60, fetch=fetch, sleep=sleep or time.sleep)
        self.project_refs = list(project_refs or [])
        self._cpu_samples = {}

    def _project(self, ref):
        project = self._get_json(self.base_url + f'/projects/{quote(ref)}')
        if not isinstance(project, dict):
            raise RuntimeError('Resposta de projeto invalida.')
        return project

    def _health(self, ref):
        query = urlencode({'services': 'auth,db,realtime,rest,storage'})
        return self._get_json(self.base_url + f'/projects/{quote(ref)}/health?{query}') or []

    def _advisors(self, ref):
        data = self._get_json(self.base_url + f'/projects/{quote(ref)}/advisors/security') or []
        return data.get('lints', []) if isinstance(data, dict) else data

    def _metrics(self, ref):
        raw = self._get_json(self.base_url + f'/projects/{quote(ref)}/analytics/endpoints/metrics')
        return parse_metrics(raw)

    def _aggregate(self, ref):
        import time
        errors = {}
        successful_sections = 0

        def request(section, loader, fallback=None):
            nonlocal successful_sections
            try:
                value = loader()
            except (PermissionError, RuntimeError):
                errors[section] = True
                return fallback
            successful_sections += 1
            errors[section] = False
            return value

        project_rows = {}
        project_errors = False
        for project_ref in self.project_refs[:10]:
            row = request('projeto' if project_ref == ref else f'projeto_{project_ref}', lambda project_ref=project_ref: self._project(project_ref), {})
            if row is None:
                project_errors = True
            project_rows[project_ref] = row or {}
        project = project_rows.get(ref, {})
        projects_available = None if project_errors else [
            {'ref': project_ref, 'nome': project_rows.get(project_ref, {}).get('name') or project_ref}
            for project_ref in self.project_refs[:10]
        ]
        health = request('servicos', lambda: self._health(ref), None)
        advisors = request('avisos_seguranca', lambda: self._advisors(ref), None)
        backups_data = request('backup', lambda: self._get_json(self.base_url + f'/projects/{quote(ref)}/database/backups'), None)
        migrations_data = request('migration', lambda: self._get_json(self.base_url + f'/projects/{quote(ref)}/database/migrations'), None)
        metrics = request('metricas', lambda: self._metrics(ref), None)
        metrics = metrics or {}
        now = time.monotonic()
        previous = self._cpu_samples.get(ref)
        cpu_pct = calcular_cpu_pct(previous[1], metrics, now - previous[0]) if previous else None
        if not errors.get('metricas'):
            self._cpu_samples[ref] = (now, metrics)
        services = {name: {'avisos': 0, 'erros': 0, 'serie': []} for name in ['postgres', 'edge_functions', 'auth', 'storage', 'realtime']}
        mapping = {'db': 'postgres', 'postgres': 'postgres', 'edge_functions': 'edge_functions', 'auth': 'auth', 'storage': 'storage', 'realtime': 'realtime'}
        for item in registros(health):
            key = mapping.get(str(item.get('name', '')).lower())
            if key and 'UNHEALTHY' in str(item.get('status', '')).upper():
                services[key]['erros'] += 1
        warnings = []
        for item in registros(advisors):
            level = str(item.get('level', '')).lower()
            warnings.append({'mensagem': str(item.get('title') or item.get('name') or 'Aviso de seguranca')[:160]})
            if level in ('warn', 'warning', 'info'):
                services['postgres']['avisos'] += 1
        backups = backups_data.get('backups', []) if isinstance(backups_data, dict) else []
        latest_backup = max((item.get('inserted_at') for item in registros(backups) if item.get('inserted_at')), default=None)
        latest_migration = max((item.get('inserted_at') or item.get('created_at') or item.get('version') for item in migrations_data if isinstance(item, dict) and (item.get('inserted_at') or item.get('created_at') or item.get('version'))), default=None) if isinstance(migrations_data, list) else None
        def metric_sum(name):
            rows = metrics.get(name, [])
            return round(sum(value for _, value in rows)) if rows else None
        def metric_first(name):
            rows = metrics.get(name, [])
            return round(rows[0][1]) if rows else None
        memory_total = metric_sum('node_memory_MemTotal_bytes')
        memory_available = metric_sum('node_memory_MemAvailable_bytes')
        memory_pct = round(100 * (memory_total - memory_available) / memory_total) if memory_total and memory_available is not None else None
        connections = metric_sum('pgbouncer_pools_client_active_connections')
        max_connections = metric_first('pgbouncer_config_max_client_connections')
        return {'estado': 'erro' if successful_sections == 0 else 'ok', 'projeto': project.get('name', ref) if project else None, 'projeto_erro': bool(errors.get('projeto')), 'projeto_ref': ref, 'projetos_disponiveis': projects_available, 'status': self._status(project.get('status')) if project else None, 'compute': project.get('compute', project.get('compute_size')) if project else None, 'ultima_migration': latest_migration if not errors.get('migration') else None, 'migration_erro': bool(errors.get('migration')), 'ultimo_backup': latest_backup if not errors.get('backup') else None, 'backup_erro': bool(errors.get('backup')), 'recursos': {'cpu_pct': cpu_pct, 'disco_pct': None, 'ram_pct': memory_pct, 'conexoes': [connections, max_connections]}, 'disco_erro': False, 'metricas_erro': bool(errors.get('metricas')), 'servicos': services if not errors.get('servicos') else None, 'servicos_erro': bool(errors.get('servicos')), 'avisos_seguranca': warnings if not errors.get('avisos_seguranca') else None, 'avisos_seguranca_erro': bool(errors.get('avisos_seguranca'))}

    def coletar(self):
        if not self.token or not self.project_refs: return self._missing()
        try:
            rows = [self._project(ref) or {} for ref in self.project_refs[:10]]
            warnings = sum(1 for project in rows if str(project.get('status') or '').upper() != 'ACTIVE_HEALTHY')
            states = [self._status(project.get('status')) for project in rows]
            worst = 'erro' if 'erro' in states else ('aviso' if 'aviso' in states else 'ok')
            resumo = f'{warnings} aviso' if warnings == 1 else f'{warnings} avisos'
            return {'estado': 'ok', 'status': worst, 'resumo': f'{resumo} em {len(rows)} projetos', 'projetos': len(rows)}
        except (PermissionError, RuntimeError) as error:
            return self._error(error)

    @staticmethod
    def _status(status):
        normalized = str(status or '').upper()
        if normalized == 'ACTIVE_HEALTHY':
            return 'ok'
        if normalized == 'ACTIVE_UNHEALTHY':
            return 'erro'
        return 'aviso'

    def detalhe(self, id=None, revelado=False):
        ref = id if id in self.project_refs else (self.project_refs[0] if self.project_refs else None)
        if not self.token or not ref: return {'estado': 'sem_dados'}
        return self._cached_detail('supabase:' + ref, lambda: self._aggregate(ref))
