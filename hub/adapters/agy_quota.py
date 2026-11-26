import json

from .shapes import objeto, registros
from .command_quota import ComandoQuotaAdapter


def analisar_antigravity(stdout):
    try: data = json.loads(stdout)
    except (TypeError, ValueError): return None
    groups = objeto(objeto(objeto(data).get('command')).get('data')).get('groups')
    if not isinstance(groups, list): return None
    output = []
    for group in groups:
        if not isinstance(group, dict): continue
        name = group.get('name')
        title = {'Gemini Models': 'Modelos Gemini', 'Claude and GPT models': 'Modelos Claude e GPT'}.get(name)
        if not title: continue
        items = []
        for bucket in registros(group.get('buckets')):
            if not isinstance(bucket, dict): continue
            remaining = bucket.get('remaining_fraction')
            if not isinstance(remaining, (int, float)): continue
            try: reset = None if bucket.get('reset_time') == '1970-01-01T00:00:00Z' else bucket.get('reset_time')
            except AttributeError: reset = None
            label = 'Sessão' if bucket.get('window') == '5h' else 'Semanal' if bucket.get('window') == 'weekly' else str(bucket.get('window') or 'Uso')
            items.append({'nome': label, 'pct': max(0, min(100, round((1 - remaining) * 100))), 'reinicia_em': reset if isinstance(reset, str) else None, '_modelo': bucket.get('name'), '_id': bucket.get('id')})
        if items: output.append({'titulo': title, 'itens': items})
    return {'plano': None, 'grupos': output} if output else None


class AntigravityQuotaAdapter(ComandoQuotaAdapter):
    def __init__(self, initial_delay_s=30):
        super().__init__('agy_quota', 600, 90, ['agy', '-p', '/usage', '--output-format', 'json'], analisar_antigravity, initial_delay_s)

    def _current(self): return self.consultar()

    @staticmethod
    def _model_groups(groups):
        return [{'titulo': group['titulo'], 'itens': [{'nome': item['nome'], 'pct': item['pct'], 'reinicia_em': item['reinicia_em']} for item in group['itens']]} for group in groups]

    def coletar(self):
        result = self._current()
        if result is None: return {'estado': 'sem_dados', 'valor': {'provedores': []}}
        groups = result['grupos']
        primary_group = next((group for group in groups if group['titulo'] == 'Modelos Gemini'), groups[0])
        session = next((item for item in primary_group['itens'] if item['nome'] == 'Sessão'), primary_group['itens'][0] if primary_group['itens'] else None)
        provider = {'id': 'antigravity', 'nome': 'Antigravity', 'plano': None, 'rotulo': 'Sessão, Gemini', 'pct': session['pct'] if session else None, 'reinicia_em': session['reinicia_em'] if session else None, 'estado': 'ok'}
        value = {'provedores': [provider]}
        return {'estado': 'ok', 'valor': value}

    def detalhe(self, id='antigravity'):
        result = self._current()
        if result is None: return {'id': id, 'nome': 'Antigravity', 'plano': None, 'estado': 'sem_dados', 'grupos': []}
        return {'id': id, 'nome': 'Antigravity', 'plano': None, 'estado': 'ok', 'grupos': self._model_groups(result['grupos'])}

    def valor_vazio(self): return {'provedores': []}
