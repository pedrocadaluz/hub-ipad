from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from hub import painel


@pytest.mark.parametrize('args', [[], ['--desligar']])
def test_painel_e_aviso_definem_identidade_antes_da_janela(monkeypatch, args):
    eventos = []
    root = Mock()
    monkeypatch.setattr(painel.ctypes, 'windll', SimpleNamespace(shell32=SimpleNamespace(
        SetCurrentProcessExplicitAppUserModelID=lambda valor: eventos.append(('aumid', valor)))), raising=False)
    monkeypatch.setattr(painel.tk, 'Tk', lambda: eventos.append(('janela',)) or root)
    monkeypatch.setattr(painel, 'Painel', Mock())
    monkeypatch.setattr(painel.controle, 'desligar', lambda _: False)
    monkeypatch.setattr(painel.messagebox, 'showinfo', Mock())
    painel.main(args)
    assert eventos[:2] == [('aumid', 'Hub.iPad.Painel'), ('janela',)]
    root.iconbitmap.assert_called_once_with(default=str(painel.controle.REPO / 'assets/hub.ico'))


def test_iconphoto_e_plano_b_quando_ico_falha(monkeypatch):
    root = Mock()
    root.iconbitmap.side_effect = painel.tk.TclError('ico indisponivel')
    imagem = object()
    monkeypatch.setattr(painel.tk, 'PhotoImage', lambda **_: imagem)
    painel.configurar_icone(root)
    root.iconphoto.assert_called_once_with(True, imagem)
    assert root._hub_icone is imagem
