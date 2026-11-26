from hub.mask import mascarar


def test_cpf_com_e_sem_pontuacao():
    assert mascarar('123.456.789-01') != '123.456.789-01'
    assert mascarar('12345678901') != '12345678901'


def test_cnpj():
    assert mascarar('12.345.678/0001-90') != '12.345.678/0001-90'


def test_email():
    assert mascarar('ana@example.com') != 'ana@example.com'


def test_telefone_br():
    assert mascarar('+55 (61) 98765-4321') != '+55 (61) 98765-4321'


def test_numero_de_oito_digitos_sem_ddd_nao_e_telefone():
    assert mascarar('fatura 12345678') == 'fatura 12345678'


def test_token_longo():
    assert mascarar('ghp_' + 'a' * 36) != 'ghp_' + 'a' * 36


def test_tokens_de_integracao_curto_sao_mascarados():
    for token in ('rnd_' + 'a' * 24, 'sbp_' + 'b' * 24, 'AIzaSy' + 'c' * 28):
        assert token not in mascarar(token)


def test_texto_limpo_nao_muda():
    value = 'Serviço iniciou sem erros.'
    assert mascarar(value) == value
