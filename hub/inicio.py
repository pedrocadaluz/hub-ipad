"""Entrada stdlib para oferecer instalação de dependências antes do painel."""

import argparse
import importlib.util
from pathlib import Path
import subprocess
import sys
import tkinter as tk
from tkinter import messagebox


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument('--desligar', action='store_true')
    args = parser.parse_args(argv)
    faltando = [nome for nome in ('psutil', 'segno') if importlib.util.find_spec(nome) is None]
    if faltando:
        root = tk.Tk()
        root.withdraw()
        try:
            if not messagebox.askyesno('Preparar Hub iPad',
                    'Faltam componentes do Hub. Instalar agora?\nO progresso aparecerá em uma janela.', parent=root):
                return 1
            repo = Path(__file__).resolve().parent.parent
            python = Path(sys.executable).with_name('python.exe')
            resultado = subprocess.run([str(python), '-m', 'pip', 'install', '-r', str(repo / 'requirements.txt')],
                                       cwd=repo, creationflags=subprocess.CREATE_NEW_CONSOLE)
            if resultado.returncode:
                messagebox.showerror('Hub iPad', 'A instalação falhou. Confira a conexão e tente abrir o Hub novamente.', parent=root)
                return 1
        finally:
            root.destroy()
    from .painel import main as abrir
    abrir(['--desligar'] if args.desligar else [])
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
