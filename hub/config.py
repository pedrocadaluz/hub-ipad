from dataclasses import dataclass
from pathlib import Path
import os
import secrets


@dataclass(frozen=True)
class Config:
    data_dir: Path
    secrets_file: Path
    host: str
    port: int
    token: str
    senha: str


def _ler_env(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    try:
        for line in path.read_text(encoding='utf-8').splitlines():
            line = line.strip()
            if not line or line.startswith('#') or '=' not in line:
                continue
            key, value = line.split('=', 1)
            values[key.strip()] = value.strip().strip('"').strip("'")
    except OSError:
        pass
    return values


def load() -> Config:
    root = Path(os.environ.get('APPDATA') or Path.home() / 'AppData' / 'Roaming')
    data_dir = root / 'hub-ipad'
    secrets_file = data_dir / 'segredos.env'
    values = _ler_env(secrets_file)
    return Config(
        data_dir=data_dir,
        secrets_file=secrets_file,
        host=os.environ.get('HUB_HOST', '0.0.0.0'),
        port=int(os.environ.get('HUB_PORT', '8787')),
        token=os.environ.get('HUB_TOKEN') or values.get('HUB_TOKEN') or secrets.token_urlsafe(32),
        senha=os.environ.get('HUB_SENHA') or values.get('HUB_SENHA') or secrets.token_urlsafe(24),
    )
