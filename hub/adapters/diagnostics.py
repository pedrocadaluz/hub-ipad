from datetime import datetime, timezone
import json
from pathlib import Path
import re
import threading
from urllib.parse import urlparse


_LOCK = threading.Lock()


def endpoint_template(adapter, url):
    path = urlparse(url).path
    patterns = {
        'supabase': [
            (r'/v1/projects/[^/]+/health', '/projects/{ref}/health'),
            (r'/v1/projects/[^/]+/advisors/(?:security|performance)', '/projects/{ref}/advisors/{advisor}'),
            (r'/v1/projects/[^/]+/analytics/endpoints/metrics', '/projects/{ref}/analytics/endpoints/metrics'),
            (r'/v1/projects/[^/]+/analytics/endpoints/logs(?:\.all)?', '/projects/{ref}/analytics/endpoints/logs'),
            (r'/v1/projects/[^/]+/database/backups', '/projects/{ref}/database/backups'),
            (r'/v1/projects/[^/]+/database/migrations', '/projects/{ref}/database/migrations'),
            (r'/v1/projects/[^/]+', '/projects/{ref}'),
        ],
        'github': [
            (r'/graphql', '/graphql'), (r'/user/repos', '/user/repos'),
            (r'/repos/[^/]+/[^/]+/actions/runs', '/repos/{owner}/{repo}/actions/runs'),
            (r'/repos/[^/]+/[^/]+/commits/[^/]+/status', '/repos/{owner}/{repo}/commits/{ref}/status'),
        ],
        'render': [
            (r'/v1/services/[^/]+/deploys', '/services/{service_id}/deploys'),
            (r'/v1/services', '/services'), (r'/v1/logs', '/logs'),
        ],
        'vercel': [
            (r'/v2/deployments/[^/]+/events', '/v2/deployments/{deployment_id}/events'),
            (r'/v6/deployments', '/v6/deployments'),
        ],
    }
    for pattern, template in patterns.get(adapter, []):
        if re.fullmatch(pattern, path):
            return template
    return '/{endpoint}'


class DiagnosticLogger:
    def __init__(self, path):
        self.path = Path(path)

    def registrar(self, adapter, url, status, duracao_ms):
        row = {
            'hora': datetime.now(timezone.utc).isoformat(),
            'adaptador': adapter,
            'endpoint': endpoint_template(adapter, url),
            'status': status,
            'duracao_ms': max(0, round(duracao_ms)),
        }
        line = json.dumps(row, ensure_ascii=False) + '\n'
        with _LOCK:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with self.path.open('a', encoding='utf-8') as file:
                file.write(line)


    def registrar_comando(self, adapter, etapa, codigo_retorno, duracao_ms, classe_excecao=None):
        row = {
            'hora': datetime.now(timezone.utc).isoformat(),
            'adaptador': adapter,
            'etapa': etapa,
            'duracao_ms': max(0, round(duracao_ms)),
        }
        if codigo_retorno is not None:
            row['codigo_retorno'] = codigo_retorno
        if classe_excecao:
            row['classe_excecao'] = classe_excecao
        line = json.dumps(row, ensure_ascii=True) + '\n'
        with _LOCK:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with self.path.open('a', encoding='utf-8') as file:
                file.write(line)
