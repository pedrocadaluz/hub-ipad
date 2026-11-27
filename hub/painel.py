"""Janela de controle. Fechar esta janela não encerra o serviço."""

import argparse
import base64
import ctypes
import io
import os
import queue
import threading
import time
import tkinter as tk
from tkinter import font, messagebox

# O LNK entra diretamente neste modulo; preservar o preparo stdlib antes
# de importar controle, que depende de psutil.
if __name__ == '__main__':
    import importlib.util
    if any(importlib.util.find_spec(nome) is None for nome in ('psutil', 'segno')):
        from .inicio import main as preparar
        raise SystemExit(preparar())

from . import controle


FUNDO = '#14110F'
PAINEL = '#1E1A17'
ACENTO = '#E8833A'
TEXTO = '#F0EAE2'
SUAVE = '#B3A69B'
APP_USER_MODEL_ID = 'Hub.iPad.Painel'


def configurar_icone(root):
    try:
        root.iconbitmap(default=str(controle.REPO / 'assets/hub.ico'))
    except tk.TclError:
        # PNG mantido no repo; Pillow nao e dependencia de execucao.
        root._hub_icone = tk.PhotoImage(master=root, file=str(controle.REPO / 'assets/hub.png'))
        root.iconphoto(True, root._hub_icone)


class Painel:
    def __init__(self, root, demo=False):
        self.root = root
        self.demo = demo
        self.pasta = controle.pasta_dados()
        self.atual = None
        self.ocupado = False
        self.resultados = queue.Queue()
        self.url = ''
        root.title('Hub iPad')
        root.configure(bg=FUNDO)
        root.resizable(False, False)
        self.fonte = 'Inter' if 'Inter' in font.families(root) else 'Segoe UI'
        root.option_add('*Font', (self.fonte, 10))
        corpo = tk.Frame(root, bg=FUNDO, padx=24, pady=18)
        corpo.pack(fill='both', expand=True)
        self.label(corpo, 'hub', size=22, cor=ACENTO).pack(anchor='w')
        self.status = self.label(corpo, 'DESLIGADO', size=26)
        self.status.pack(pady=(8, 2))
        self.endereco = tk.Entry(corpo, width=47, relief='flat', justify='center',
                                 readonlybackground=PAINEL, fg=TEXTO, borderwidth=8)
        self.endereco.pack(fill='x', pady=(6, 4))
        self.copiar = self.botao(corpo, 'Copiar endereço', self.copiar_endereco)
        self.copiar.pack(fill='x')
        self.principal = self.botao(corpo, 'Ligar', self.alternar, principal=True)
        self.principal.pack(fill='x', pady=(12, 10))
        self.qr = tk.Label(corpo, bg=FUNDO, width=0)
        self.qr.pack()
        self.dica = self.label(corpo, 'Ligue o Hub para conectar o iPad.', cor=SUAVE)
        self.dica.pack(pady=8)
        self.renovar = self.botao(corpo, 'Gerar novo QR', self.novo_qr)
        self.renovar.pack(fill='x', pady=(0, 8))
        self.auto = tk.BooleanVar(value=(controle.pasta_inicializar() / 'Hub iPad.lnk').exists())
        self.check = tk.Checkbutton(corpo, text='Ligar junto com o Windows', variable=self.auto,
                                   command=self.alternar_inicializacao, bg=FUNDO, fg=TEXTO,
                                   selectcolor=PAINEL, activebackground=FUNDO, activeforeground=TEXTO,
                                   highlightthickness=0, anchor='w')
        self.check.pack(fill='x', pady=6)
        self.rodape = self.label(corpo, 'Serviço desligado', cor=SUAVE, size=9)
        self.rodape.pack(pady=(6, 4))
        link = self.label(corpo, 'Abrir pasta de dados', cor=ACENTO, size=9)
        link.configure(cursor='hand2')
        link.pack()
        link.bind('<Button-1>', lambda _: self.abrir_pasta())
        root.protocol('WM_DELETE_WINDOW', root.destroy)
        self.atualizar()

    def label(self, pai, texto, size=10, cor=TEXTO):
        return tk.Label(pai, text=texto, bg=FUNDO, fg=cor, font=(self.fonte, size))

    def botao(self, pai, texto, acao, principal=False):
        return tk.Button(pai, text=texto, command=acao, relief='flat', borderwidth=0,
                         padx=12, pady=9, bg=ACENTO if principal else PAINEL,
                         fg=FUNDO if principal else TEXTO, activebackground=ACENTO,
                         activeforeground=FUNDO, disabledforeground=SUAVE, cursor='hand2')

    def executar(self, acao, mensagem):
        if self.ocupado:
            return
        self.ocupado = True
        self.principal.configure(text=mensagem, state='disabled')
        self.renovar.configure(state='disabled')
        self.check.configure(state='disabled')
        def trabalho():
            try:
                acao()
                self.resultados.put(None)
            except Exception:
                self.resultados.put('Não foi possível concluir. Confira hub.log na pasta de dados.')
        threading.Thread(target=trabalho, daemon=True).start()

    def alternar(self):
        if self.atual:
            self.executar(lambda: controle.desligar(self.pasta), 'Desligando...')
        else:
            self.executar(lambda: controle.iniciar(self.pasta, self.demo), 'Ligando...')

    def novo_qr(self):
        if self.atual and messagebox.askyesno('Gerar novo QR', 'Os acessos atuais serão invalidados. Continuar?', parent=self.root):
            self.executar(lambda: controle.enviar_comando(self.pasta, self.atual, 'novo_qr'), 'Atualizando...')

    def alternar_inicializacao(self):
        ativar = self.auto.get()
        self.executar(lambda: controle.inicializacao(ativar), 'Salvando...')

    def copiar_endereco(self):
        if self.url:
            self.root.clipboard_clear()
            self.root.clipboard_append(self.url)

    def abrir_pasta(self):
        self.pasta.mkdir(parents=True, exist_ok=True)
        os.startfile(self.pasta)

    def atualizar(self):
        try:
            erro = self.resultados.get_nowait()
        except queue.Empty:
            pass
        else:
            self.ocupado = False
            self.auto.set((controle.pasta_inicializar() / 'Hub iPad.lnk').exists())
            if erro:
                messagebox.showerror('Hub iPad', erro, parent=self.root)
        try:
            self.atual = controle.estado(self.pasta)
            nova_url = controle.endereco_atual(self.pasta, self.atual)
            ligado = self.atual is not None
            self.status.configure(text='LIGADO' if ligado else 'DESLIGADO', fg=ACENTO if ligado else SUAVE)
            if not self.ocupado:
                self.principal.configure(text='Desligar' if ligado else 'Ligar', state='normal')
                self.check.configure(state='normal')
            self.renovar.configure(state='normal' if ligado and not self.ocupado else 'disabled')
            self.copiar.configure(state='normal' if nova_url else 'disabled')
            if nova_url != self.url:
                self.url = nova_url
                self.endereco.configure(state='normal')
                self.endereco.delete(0, tk.END)
                self.endereco.insert(0, nova_url or 'Servidor desligado')
                self.endereco.configure(state='readonly')
                if nova_url:
                    import segno
                    buffer = io.BytesIO()
                    segno.make(nova_url, error='m').save(buffer, kind='png', scale=5, border=3,
                                                       dark=FUNDO, light='#FFFFFF')
                    self.imagem = tk.PhotoImage(data=base64.b64encode(buffer.getvalue()).decode('ascii'))
                    self.qr.configure(image=self.imagem)
                else:
                    self.qr.configure(image='')
            self.dica.configure(text='No iPad: abra a Câmera e aponte para o QR' if nova_url else
                                ('Conecte o computador a uma rede local.' if ligado else 'Ligue o Hub para conectar o iPad.'))
            segundos = max(0, int(time.time() - self.atual['created'])) if ligado else 0
            self.rodape.configure(text=f'Ligado há {segundos // 3600:02d}:{segundos // 60 % 60:02d}:{segundos % 60:02d}' if ligado else 'Serviço desligado')
        except (OSError, ValueError):
            self.status.configure(text='DESLIGADO', fg=SUAVE)
        self.root.after(1000, self.atualizar)


def main(argv=None):
    parser = argparse.ArgumentParser(description='Painel de controle do Hub iPad')
    parser.add_argument('--desligar', action='store_true')
    parser.add_argument('--demo', action='store_true')
    args = parser.parse_args(argv)
    if os.name == 'nt':
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_USER_MODEL_ID)
    root = tk.Tk()
    configurar_icone(root)
    if args.desligar:
        root.withdraw()
        try:
            desligou = controle.desligar(controle.pasta_dados())
            messagebox.showinfo('Hub iPad', 'Hub desligado.' if desligou else 'O Hub já está desligado.', parent=root)
        except Exception:
            messagebox.showerror('Hub iPad', 'Não foi possível desligar. Confira hub.log na pasta de dados.', parent=root)
        finally:
            root.destroy()
        return
    Painel(root, args.demo)
    root.mainloop()


if __name__ == '__main__':
    main()
