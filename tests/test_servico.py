import threading
from types import SimpleNamespace

from hub import controle, launcher, servico


def test_servico_publica_estado_renova_qr_e_limpa_ao_desligar(monkeypatch, tmp_path):
    eventos = []
    parar = threading.Event()
    class Servidor:
        server_port = 8799
        server_address = ('127.0.0.2', 8799)
        last_client_activity = 0
        def serve_forever(self):
            assert (tmp_path / 'hub.porta').read_text() == '8799'
            registro = controle.ler_pid(tmp_path)
            assert registro['host'] == '127.0.0.2'
            controle.enviar_comando(tmp_path, registro, 'novo_qr')
            parar.wait(5)
        def gerar_novo_qr(self):
            eventos.append('qr')
            controle.enviar_comando(tmp_path, controle.ler_pid(tmp_path), 'desligar')
        def shutdown(self):
            eventos.append('shutdown')
            parar.set()
        def server_close(self):
            eventos.append('close')
    class Coletor:
        def iniciar(self):
            eventos.append('iniciar')
        def parar(self, timeout=None):
            eventos.append('parar')
    monkeypatch.setattr(controle, 'pasta_dados', lambda: tmp_path)
    monkeypatch.setattr(launcher, 'preparar_runtime', lambda demo: (Servidor(), Coletor(), '127.0.0.1', 'segredo-qr'))
    monkeypatch.setenv('HUB_OCIOSO_MIN', '0')
    assert servico.executar() == 0
    assert eventos == ['iniciar', 'qr', 'shutdown', 'close', 'parar']
    assert not (tmp_path / 'hub.pid').exists()
    assert not (tmp_path / 'hub.porta').exists()
    assert 'segredo-qr' not in (tmp_path / 'hub.log').read_text()
    with controle.Trava(tmp_path) as trava:
        assert trava.adquirida


def test_segundo_servico_nao_monta_runtime(monkeypatch, tmp_path):
    monkeypatch.setattr(controle, 'pasta_dados', lambda: tmp_path)
    def proibido(*args):
        raise AssertionError('duplicou serviço')
    monkeypatch.setattr(launcher, 'preparar_runtime', proibido)
    with controle.Trava(tmp_path):
        assert servico.executar() == 0


def test_erro_de_inicio_limpa_estado_sem_registrar_segredo(monkeypatch, tmp_path):
    monkeypatch.setattr(controle, 'pasta_dados', lambda: tmp_path)
    def falhar(*args):
        raise RuntimeError('token-super-secreto')
    monkeypatch.setattr(launcher, 'preparar_runtime', falhar)
    assert servico.executar() == 1
    texto = (tmp_path / 'hub.log').read_text()
    assert 'RuntimeError' in texto
    assert 'token-super-secreto' not in texto
    assert not (tmp_path / 'hub.pid').exists()
