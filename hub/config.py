from dataclasses import dataclass, field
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
    integracoes: dict[str, str] = field(default_factory=dict)


def arquivo_foco_valido(value) -> bool:
    if not value:
        return False
    try:
        path = Path(value)
        return path.suffix.lower() in ('.md', '.txt') and not path.is_symlink() and path.is_file()
    except (OSError, TypeError, ValueError):
        return False


def ler_segredos(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    try:
        for line in path.read_text(encoding='utf-8').splitlines():
            line = line.lstrip('\ufeff').strip()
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
    values = ler_segredos(secrets_file)
    integrations = {}
    for key in ['HUB_GITHUB_TOKEN', 'HUB_RENDER_TOKEN', 'HUB_RENDER_OWNER_ID', 'HUB_VERCEL_TOKEN', 'HUB_VERCEL_TEAM_ID', 'HUB_SUPABASE_TOKEN', 'HUB_SUPABASE_PROJECTS', 'HUB_FOCO_ARQUIVO', 'HUB_DIAGNOSTICO']:
        env_value = os.environ.get(key)
        if env_value:
            integrations[key] = env_value
        elif key in values:
            integrations[key] = values[key]
    if 'HUB_FOCO_ARQUIVO' in integrations and not arquivo_foco_valido(integrations['HUB_FOCO_ARQUIVO']):
        integrations.pop('HUB_FOCO_ARQUIVO')
    return Config(
        data_dir=data_dir,
        secrets_file=secrets_file,
        host=os.environ.get('HUB_HOST', '0.0.0.0'),
        port=int(os.environ.get('HUB_PORT', '8787')),
        token=os.environ.get('HUB_TOKEN') or values.get('HUB_TOKEN') or secrets.token_urlsafe(32),
        senha=os.environ.get('HUB_SENHA') or values.get('HUB_SENHA') or secrets.token_urlsafe(24),
        integracoes=integrations,
    )
