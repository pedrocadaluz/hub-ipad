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


def test_token_longo():
    assert mascarar('ghp_' + 'a' * 36) != 'ghp_' + 'a' * 36


def test_texto_limpo_nao_muda():
    value = 'Serviço iniciou sem erros.'
    assert mascarar(value) == value
