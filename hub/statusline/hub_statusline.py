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


def main():
    import os
    import subprocess
    import sys
    raw = sys.stdin.read()
    destination = Path.home() / '.claude' / 'hub-rate-limits.json'
    previous = os.environ.get('HUB_STATUSLINE_ANTERIOR')
    output = processar(raw, destination, previous)
    if previous:
        try:
            command = __import__('shlex').split(previous)
            result = subprocess.run(command, input=raw, capture_output=True, text=True, timeout=3, check=False)
            output = result.stdout.rstrip()
        except (OSError, subprocess.SubprocessError, ValueError):
            output = ''
    if output:
        print(output)


if __name__ == '__main__':
    main()
