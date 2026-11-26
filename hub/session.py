from __future__ import annotations

import getpass
import json
import os
from pathlib import Path
import secrets
import subprocess


class QrTokenStore:
    def __init__(self, path: Path):
        self.path = Path(path)
        self._token: str | None = None

    def obter(self, token_inicial: str | None = None) -> str:
        if self._token:
            return self._token
        try:
            data = json.loads(self.path.read_text(encoding='utf-8'))
        except FileNotFoundError:
            token = token_inicial or secrets.token_urlsafe(32)
            self._gravar(token)
            self._token = token
            return token
        except (OSError, UnicodeError, ValueError):
            raise RuntimeError('Não foi possível ler o arquivo de sessão do Hub.') from None
        token = data.get('token') if isinstance(data, dict) else None
        if not isinstance(token, str) or not token:
            raise RuntimeError('O arquivo de sessão do Hub não contém um token válido.')
        self._restringir(self.path)
        self._token = token
        return token

    def gerar_novo(self) -> str:
        token = secrets.token_urlsafe(32)
        self._gravar(token)
        self._token = token
        return token

    def _gravar(self, token: str) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.path.with_name(self.path.name + '.tmp')
        try:
            temporary.write_text(json.dumps({'token': token}), encoding='utf-8')
            self._restringir(temporary)
            temporary.replace(self.path)
            self._restringir(self.path)
        except OSError:
            try:
                temporary.unlink(missing_ok=True)
            except OSError:
                pass
            raise RuntimeError('Não foi possível salvar o arquivo de sessão do Hub.') from None

    @staticmethod
    def _restringir(path: Path) -> None:
        if os.name == 'nt':
            result = subprocess.run(
                ['icacls', str(path), '/inheritance:r', '/grant:r', f'{getpass.getuser()}:(F)'],
                capture_output=True, text=True, check=False,
            )
            if result.returncode != 0:
                raise OSError('Não foi possível restringir as permissões do arquivo de sessão.')
        else:
            os.chmod(path, 0o600)
