import ctypes
import json
import math
import os
from pathlib import Path

from .shapes import objeto, registros
from .command_quota import ComandoQuotaAdapter


def _windows_shell_folder(csidl):
    if os.name != 'nt':
        return None
    try:
        buf = ctypes.create_unicode_buffer(260)
        if ctypes.windll.shell32.SHGetFolderPathW(None, csidl, None, 0, buf) == 0 and buf.value:
            return buf.value
    except (AttributeError, OSError):
        pass
    return None


def _garantir_ambiente_agy():
    env = os.environ.copy()
    home = env.get('USERPROFILE') or env.get('HOME')
    if not home and env.get('HOMEDRIVE') and env.get('HOMEPATH'):
        home = env['HOMEDRIVE'] + env['HOMEPATH']
    if not home:
        for key in ('APPDATA', 'LOCALAPPDATA'):
            val = env.get(key)
            if val and Path(val).parent.name.lower() == 'appdata':
                home = str(Path(val).parent.parent)
                break
    if not home:
        try:
            home = str(Path.home())
        except RuntimeError:
            home = _windows_shell_folder(0x0028)
    if home and not env.get('USERPROFILE'):
        env['USERPROFILE'] = home
    if not env.get('APPDATA'):
        base = env.get('USERPROFILE') or home
        env['APPDATA'] = str(Path(base) / 'AppData' / 'Roaming') if base else (_windows_shell_folder(0x001a) or '')
        if not env['APPDATA']:
            env.pop('APPDATA', None)
    return env


def analisar_antigravity(stdout):
    try: data = json.loads(stdout)
    except (TypeError, ValueError): return None
    if isinstance(data, dict) and 'status' in data and data.get('status') != 'SUCCESS':
        return None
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
            if isinstance(remaining, bool) or not isinstance(remaining, (int, float)) or not math.isfinite(remaining): continue
            reset_raw = bucket.get('reset_time')
            reset = None if reset_raw in ('1970-01-01T00:00:00Z', '1970-01-01T00:00:00+00:00') else reset_raw
            label = 'Sessão' if bucket.get('window') == '5h' else 'Semanal' if bucket.get('window') == 'weekly' else str(bucket.get('window') or 'Uso')
            items.append({'nome': label, 'pct': max(0, min(100, round((1 - remaining) * 100))), 'reinicia_em': reset if isinstance(reset, str) else None, '_modelo': bucket.get('name'), '_id': bucket.get('id')})
        if items: output.append({'titulo': title, 'itens': items})
    return {'plano': None, 'grupos': output} if output else None


class AntigravityQuotaAdapter(ComandoQuotaAdapter):
    def __init__(self, initial_delay_s=0):
        super().__init__('agy_quota', 600, 90, ['agy', '-p', '/usage', '--output-format', 'json'], analisar_antigravity, initial_delay_s)

    def env(self):
        return _garantir_ambiente_agy()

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
        provider = {'id': 'antigravity', 'nome': 'Antigravity', 'plano': None, 'rotulo': 'Sess\u00e3o \u00b7 Gemini', 'pct': session['pct'] if session else None, 'reinicia_em': session['reinicia_em'] if session else None, 'estado': 'ok'}
        value = {'provedores': [provider]}
        return {'estado': 'ok', 'valor': value}

    def detalhe(self, id='antigravity'):
        result = self._current()
        if result is None: return {'id': id, 'nome': 'Antigravity', 'plano': None, 'estado': 'sem_dados', 'grupos': []}
        return {'id': id, 'nome': 'Antigravity', 'plano': None, 'estado': 'ok', 'grupos': self._model_groups(result['grupos'])}

    def valor_vazio(self): return {'provedores': []}
