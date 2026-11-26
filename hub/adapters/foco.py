import os
from pathlib import Path

from .base import Adapter


class FocoAdapter(Adapter):
    def __init__(self, path=None):
        super().__init__('foco', 30, timeout_s=2)
        configured = path or os.environ.get('HUB_FOCO_ARQUIVO')
        self.path = Path(configured) if configured else None

    def coletar(self, revelado=False):
        if not revelado:
            return {'estado': 'oculto', 'valor': {'itens': []}}
        if self.path is None:
            return {'estado': 'sem_dados', 'valor': {'itens': []}}
        try:
            lines = self.path.read_text(encoding='utf-8').splitlines()
        except OSError:
            return {'estado': 'sem_dados', 'valor': {'itens': []}}
        items = []
        for line in lines:
            stripped = line.strip()
            if stripped.startswith(('- ', '* ', '+ ')) or (len(stripped) > 2 and stripped[0].isdigit() and stripped[1:3] in ('. ', ') ')):
                items.append(stripped.lstrip('-*+ ').strip())
                if len(items) == 6:
                    break
        return {'estado': 'ok' if items else 'sem_dados', 'valor': {'itens': items}}
