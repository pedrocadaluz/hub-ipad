"""Servidor destacado do Hub."""

import argparse
import os
import threading
import time

import psutil

from . import controle


def executar(demo=False):
    pasta = controle.pasta_dados()
    with controle.Trava(pasta) as trava:
        if not trava.adquirida:
            return 0
        logger = controle.criar_log(pasta)
        registro = None
        server = collector = thread = None
        resultado = 0
        try:
            # Importar após configurar o log, para registrar falhas sem console.
            from .launcher import preparar_runtime
            minutos = float(os.environ.get('HUB_OCIOSO_MIN', '0'))
            if minutos < 0 or not __import__('math').isfinite(minutos):
                raise ValueError('Inatividade inválida')
            controle.limpar_estado(pasta)
            for path in pasta.glob('comando-*.json'):
                path.unlink(missing_ok=True)
            registro = controle.gravar_pid(pasta)
            server, collector, ip, token = preparar_runtime(demo)
            host = server.server_address[0]
            registro.update(host='127.0.0.1' if host == '0.0.0.0' else host, ip=ip)
            controle.gravar_json(pasta / 'hub.pid', registro)
            (pasta / 'hub.porta').write_text(str(server.server_port), encoding='ascii')
            thread = threading.Thread(target=server.serve_forever, daemon=True, name='hub-http')
            thread.start()
            if collector:
                collector.iniciar()
            logger.info('Ligou; porta %d', server.server_port)
            while thread.is_alive():
                comandos = controle.ler_comandos(pasta, registro)
                if 'desligar' in comandos or controle.ocioso(server.last_client_activity, time.monotonic(), minutos):
                    break
                if 'novo_qr' in comandos:
                    server.gerar_novo_qr()
                    logger.info('QR renovado')
                time.sleep(0.2)
        except (Exception, SystemExit) as erro:
            # Nunca registrar str(erro), traceback, corpos ou configuração.
            logger.error('Falha no serviço (%s)', type(erro).__name__)
            resultado = 1
        finally:
            try:
                if server:
                    if thread and thread.is_alive():
                        server.shutdown()
                    server.server_close()
                if collector:
                    collector.parar(timeout=0.5)
                controle.encerrar_processos(psutil.Process().children(recursive=True))
            except Exception as erro:
                logger.error('Falha ao desligar (%s)', type(erro).__name__)
                resultado = 1
            finally:
                if registro:
                    controle.limpar_estado(pasta, registro)
                logger.info('Desligou')
                for handler in logger.handlers[:]:
                    handler.close()
                    logger.removeHandler(handler)
        return resultado


def main(argv=None):
    parser = argparse.ArgumentParser(description='Serviço local do Hub iPad')
    parser.add_argument('--demo', action='store_true')
    return executar(parser.parse_args(argv).demo)


if __name__ == '__main__':
    raise SystemExit(main())
