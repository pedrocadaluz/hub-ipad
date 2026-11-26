from __future__ import annotations

from datetime import datetime, timezone
import json
import os
from pathlib import Path


def processar(entrada: str, destino: Path | None = None, anterior: str | None = None) -> str:
    try:
        data = json.loads(entrada)
    except (TypeError, json.JSONDecodeError):
        data = {}
    windows = data.get('rate_limits') if isinstance(data, dict) else None
    limites = []
    for key, nome in [('five_hour', 'Sessão'), ('seven_day', 'Semanal')]:
        window = (windows or {}).get(key) if isinstance(windows, dict) else None
        if not isinstance(window, dict):
            continue
        pct = window.get('used_percentage')
        reset = window.get('resets_at')
        if isinstance(pct, (int, float)) and not isinstance(pct, bool) and isinstance(reset, (int, float)):
            try:
                reset_iso = datetime.fromtimestamp(reset, timezone.utc).isoformat()
            except (OverflowError, OSError, ValueError):
                continue
            limites.append({'nome': nome, 'pct': max(0, min(100, float(pct))), 'reinicia_em': reset_iso})
    if destino is not None and limites:
        destino.parent.mkdir(parents=True, exist_ok=True)
        payload = {'atualizado_em': datetime.now(timezone.utc).isoformat(), 'limites': limites}
        tmp = destino.with_suffix(destino.suffix + '.tmp')
        tmp.write_text(json.dumps(payload, ensure_ascii=False), encoding='utf-8')
        os.replace(tmp, destino)
    return anterior or ''


def main(argv=None):
    import argparse
    import sys

    parser = argparse.ArgumentParser(description='Statusline de cotas do Hub')
    parser.add_argument('--anterior', type=Path, help='arquivo existente com a sa?da da statusline anterior')
    args = parser.parse_args(argv)
    raw = sys.stdin.read()
    destination = Path.home() / '.claude' / 'hub-rate-limits.json'
    previous = ''
    if args.anterior and args.anterior.is_file() and not args.anterior.is_symlink():
        try:
            previous = args.anterior.read_text(encoding='utf-8').rstrip()
        except (OSError, UnicodeError):
            previous = ''
    output = processar(raw, destination, previous)
    if output:
        print(output)


if __name__ == '__main__':
    main()
