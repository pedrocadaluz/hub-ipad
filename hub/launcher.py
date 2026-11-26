from datetime import datetime, timedelta, timezone
import argparse
import base64
import io
import socket
import subprocess
import threading
import time
import tkinter as tk
from tkinter import messagebox

from . import config as config_module
from .adapters.pc import PCAdapter
from .adapters.claude_quota import ClaudeQuotaAdapter
from .adapters.codex_quota import CodexQuotaAdapter
from .adapters.agy_quota import AntigravityQuotaAdapter
from .adapters.foco import FocoAdapter
from .adapters.github import GitHubAdapter
from .adapters.render import RenderAdapter
from .adapters.vercel import VercelAdapter
from .adapters.supabase import SupabaseAdapter
from .collector import Collector
from .server import criar
from .session import QrTokenStore
from .state import Store


def descobrir_ip_privado():
    candidates = []
    try:
        for item in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            address = item[4][0]
            if address.startswith('127.'):
                continue
            try:
                if __import__('ipaddress').ip_address(address).is_private:
                    candidates.append(address)
            except ValueError:
                pass
    except OSError:
        pass
    if candidates:
        return candidates[0]
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.connect(('192.0.2.1', 80))
        address = sock.getsockname()[0]
        return address if address and not address.startswith('127.') else None
    except OSError:
        return None
    finally:
        sock.close()


def porta_livre(inicial, host='0.0.0.0'):
    for port in range(inicial, min(inicial + 100, 65536)):
        sock = socket.socket()
        try:
            sock.bind((host, port))
            return port
        except OSError:
            pass
        finally:
            sock.close()
    raise OSError('Não foi possível encontrar uma porta livre.')


def deve_desligar_por_ociosidade(ultimo_cliente, agora, limite_s=1800):
    return (agora - ultimo_cliente).total_seconds() >= limite_s


def endereco_qr(ip, porta, token):
    return f'http://{ip}:{porta}/?t={token}'


def habilitar_diagnostico(adapters, data_dir, integracoes):
    if integracoes.get('HUB_DIAGNOSTICO') != '1':
        return
    for adapter in adapters:
        if hasattr(adapter, 'habilitar_diagnostico'):
            adapter.habilitar_diagnostico(data_dir / 'diagnostico.log')


def rede_publica_windows():
    try:
        result = subprocess.run(
            ['powershell', '-NoProfile', '-Command', "(Get-NetConnectionProfile | Where-Object {$_.IPv4Connectivity -ne 'Disconnected'} | Select-Object -First 1 -ExpandProperty NetworkCategory)"],
            capture_output=True, text=True, timeout=3, check=False,
        )
        return result.stdout.strip().lower() == 'public'
    except (OSError, subprocess.SubprocessError):
        return False


def abrir_janela(server, ip, token, iniciar_coletor=None, demo=False):
    import segno

    root = tk.Tk()
    root.title('Hub iPad')
    root.configure(bg='white')
    root.resizable(False, False)
    porta = server.server_port
    url = endereco_qr(ip, porta, token)
    qr_label = tk.Label(root, bg='white')
    qr_label.pack(padx=24, pady=(24, 12))
    qr_images = []

    def atualizar_qr(novo_token):
        novo_url = endereco_qr(ip, porta, novo_token)
        qr = segno.make(novo_url, error='m')
        buffer = io.BytesIO()
        qr.save(buffer, kind='png', scale=8, border=3, dark='#14110F', light='#FFFFFF')
        encoded = base64.b64encode(buffer.getvalue())
        image = tk.PhotoImage(data=encoded.decode('ascii'))
        qr_images[:] = [image]
        qr_label.configure(image=image)
        endereco.configure(state='normal')
        endereco.delete(0, tk.END)
        endereco.insert(0, novo_url)
        endereco.configure(state='readonly')

    endereco = tk.Entry(root, font=('Segoe UI', 11), width=48, readonlybackground='white')
    endereco.pack(padx=20, pady=8)
    atualizar_qr(token)
    tk.Label(root, text='No iPad: abra a Câmera, aponte para o QR', font=('Segoe UI', 10), bg='white', fg='#555').pack(pady=4)
    status = 'Modo demonstração' if demo else 'Servidor ativo'
    tk.Label(root, text=status, font=('Segoe UI', 10), bg='white', fg='#555').pack(pady=4)

    shutdown = threading.Event()
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    if iniciar_coletor:
        iniciar_coletor()
    last_seen = [datetime.now(timezone.utc)]

    def monitor():
        if shutdown.is_set():
            return
        now = datetime.now(timezone.utc)
        activity = server.last_client_activity
        last_seen[0] = datetime.fromtimestamp(time.time() - (time.monotonic() - activity), timezone.utc)
        if deve_desligar_por_ociosidade(last_seen[0], now):
            root.destroy()
            return
        root.after(5000, monitor)

    def close():
        if shutdown.is_set():
            return
        shutdown.set()
        server.shutdown()
        server.server_close()
        root.destroy()

    tk.Button(root, text='Gerar novo QR', command=lambda: atualizar_qr(server.gerar_novo_qr()), font=('Segoe UI', 11), bg='#1E1A17', fg='white', relief='flat', padx=18, pady=8).pack(pady=(8, 4))
    tk.Button(root, text='Desligar', command=close, font=('Segoe UI', 11), bg='#1E1A17', fg='white', relief='flat', padx=18, pady=8).pack(pady=(4, 20))
    root.protocol('WM_DELETE_WINDOW', close)
    root.after(5000, monitor)
    root.mainloop()
    if not shutdown.is_set():
        close()


def main(argv=None):
    parser = argparse.ArgumentParser(description='Hub iPad local')
    parser.add_argument('--demo', action='store_true', help='servir dados inventados de demonstração')
    args = parser.parse_args(argv)
    cfg = config_module.load()
    qr_token_store = QrTokenStore(cfg.data_dir / 'sessao.json')
    token = qr_token_store.obter(cfg.token)
    ip = descobrir_ip_privado()
    if not ip:
        raise SystemExit('Nenhum IP privado encontrado. Conecte-se a uma rede local ou use o hotspot do celular.')
    port = porta_livre(cfg.port, cfg.host)
    cfg = config_module.Config(cfg.data_dir, cfg.secrets_file, cfg.host, port, token, cfg.senha, integracoes=cfg.integracoes)
    if rede_publica_windows():
        root = tk.Tk(); root.withdraw()
        messagebox.showwarning('Rede pública', 'A rede atual está marcada como pública. O Hub só funciona na rede local. Considere usar o hotspot do celular.')
        root.destroy()
    store = Store()
    secrets = cfg.integracoes
    adapters = [PCAdapter(), ClaudeQuotaAdapter(), CodexQuotaAdapter(), AntigravityQuotaAdapter(), FocoAdapter(path=secrets.get('HUB_FOCO_ARQUIVO')),
        GitHubAdapter(token=secrets.get('HUB_GITHUB_TOKEN'), preferencias_file=cfg.data_dir / 'preferencias.json'),
        RenderAdapter(token=secrets.get('HUB_RENDER_TOKEN'), owner_id=secrets.get('HUB_RENDER_OWNER_ID')),
        VercelAdapter(token=secrets.get('HUB_VERCEL_TOKEN'), team_id=secrets.get('HUB_VERCEL_TEAM_ID')),
        SupabaseAdapter(token=secrets.get('HUB_SUPABASE_TOKEN'), project_refs=[ref.strip() for ref in secrets.get('HUB_SUPABASE_PROJECTS', '').split(',') if ref.strip()])]
    habilitar_diagnostico(adapters, cfg.data_dir, secrets)
    collector = None if args.demo else Collector(adapters, store)
    server = criar(cfg, store, demo=args.demo, collector=collector, qr_token_store=qr_token_store, local_ip=ip)
    try:
        abrir_janela(server, ip, cfg.token, collector.iniciar if collector else None, args.demo)
    finally:
        if collector:
            collector.parar()


if __name__ == '__main__':
    main()
