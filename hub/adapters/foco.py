import os
import re
from datetime import date
from pathlib import Path

from .base import Adapter
from ..config import arquivo_foco_valido
from ..mask import mascarar


class FocoAdapter(Adapter):
    def __init__(self, path=None):
        super().__init__('foco', 30, timeout_s=2)
        configured = path or os.environ.get('HUB_FOCO_ARQUIVO')
        self.path = Path(configured) if arquivo_foco_valido(configured) else None

    def coletar(self):
        vazio = {'titulo': '', 'semana': '', 'secoes': []}
        if self.path is None or not arquivo_foco_valido(self.path):
            return {'estado': 'sem_dados', 'valor': vazio}
        try:
            lines = self.path.read_text(encoding='utf-8').splitlines()
        except (OSError, UnicodeError):
            return {'estado': 'sem_dados', 'valor': vazio}

        semana = ''
        titulo = ''
        if lines and lines[0].strip() == '---':
            try:
                end = next(i for i, line in enumerate(lines[1:], start=1) if line.strip() == '---')
            except StopIteration:
                end = 0
            if end:
                for line in lines[1:end]:
                    match = re.match(r'^\s*semana\s*:\s*(.*?)\s*$', line, re.IGNORECASE)
                    if match:
                        semana = match.group(1)
                lines = lines[end + 1:]

        sections = []
        current_section = None
        current_item = None
        current_indent = -1
        total = 0
        for line in lines:
            stripped = line.strip()
            if re.match(r'^>\s?', stripped):
                continue
            heading = re.match(r'^(#{1,6})\s+(.+?)\s*#*$', stripped)
            if heading:
                level, text = len(heading.group(1)), self._limpar(heading.group(2))
                if level == 1 and not titulo:
                    titulo = text
                elif level == 2:
                    current_section = {'titulo': text, 'itens': []}
                    sections.append(current_section)
                    current_item = None
                    current_indent = -1
                else:
                    current_item = None
                continue
            item_match = re.match(r'^(\s*)(?:[-*+]|\d+[.)])\s+(.+?)\s*$', line)
            if not item_match:
                continue
            indent = len(item_match.group(1).expandtabs(4))
            text = self._limpar(item_match.group(2))
            if not text or total >= 40:
                continue
            if current_section is None:
                current_section = {'titulo': 'Geral', 'itens': []}
                sections.append(current_section)
            if current_item is not None and indent > current_indent:
                current_item['subitens'].append(self._limitar(text))
                total += 1
                continue
            current_item = {'texto': self._limitar(text), 'subitens': []}
            current_section['itens'].append(current_item)
            current_indent = indent
            total += 1

        display_week, generated_title = self._semana(semana)
        if generated_title:
            titulo = generated_title
        return {'estado': 'ok', 'valor': {'titulo': titulo, 'semana': display_week, 'secoes': sections}}

    @staticmethod
    def _limpar(text):
        def link(match):
            return match.group(1).rsplit('|', 1)[-1]
        text = re.sub(r'\[\[([^\]]+)\]\]', link, text)
        text = re.sub(r'\*\*(.*?)\*\*|__(.*?)__', lambda match: match.group(1) or match.group(2), text)
        text = text.replace('`', '')
        return ' '.join(mascarar(text).split())

    @staticmethod
    def _limitar(text):
        return text if len(text) <= 300 else text[:297] + '...'

    @staticmethod
    def _semana(raw):
        match = re.fullmatch(r'(\d{4}-\d{2}-\d{2})\s+a\s+(\d{4}-\d{2}-\d{2})', raw)
        if not match:
            return raw, f'Foco da semana: {raw}' if raw else ''
        try:
            inicio, fim = date.fromisoformat(match.group(1)), date.fromisoformat(match.group(2))
        except ValueError:
            return raw, f'Foco da semana: {raw}'
        dias = ('seg', 'ter', 'qua', 'qui', 'sex', 'sáb', 'dom')
        semana = f'{inicio:%d/%m} a {fim:%d/%m}'
        titulo = f'Foco da semana: {inicio:%d/%m} ({dias[inicio.weekday()]}) a {fim:%d/%m} ({dias[fim.weekday()]})'
        return semana, titulo
