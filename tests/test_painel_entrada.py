import importlib.util
import runpy
import sys
import tkinter
from unittest.mock import Mock

import pytest

from hub import inicio


@pytest.mark.parametrize('faltando', ['psutil', 'segno'])
def test_entrada_direta_preserva_instalacao_assistida(monkeypatch, faltando):
    original = importlib.util.find_spec
    monkeypatch.setattr(importlib.util, 'find_spec', lambda nome, *args: None if nome == faltando else original(nome, *args))
    preparar = Mock(return_value=7)
    monkeypatch.setattr(inicio, 'main', preparar)
    monkeypatch.setattr(sys, 'argv', ['hub.painel', '--desligar'])
    monkeypatch.delitem(sys.modules, 'hub.painel', raising=False)
    monkeypatch.setattr(tkinter, 'Tk', Mock(side_effect=AssertionError('Instalar antes de abrir a janela')))
    with pytest.raises(SystemExit) as erro:
        runpy.run_module('hub.painel', run_name='__main__')
    assert erro.value.code == 7
    preparar.assert_called_once_with()
