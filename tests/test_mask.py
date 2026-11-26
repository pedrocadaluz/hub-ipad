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


def test_jwt_e_credencial_em_url_sao_mascarados():
    jwt = 'eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0.assinatura-exemplo-abc123'
    url = 'https://alice:senha-ficticia@example.test/path'
    assert jwt not in mascarar(jwt)
    assert 'senha-ficticia' not in mascarar(url)


def test_pares_de_segredo_mascaram_valores_curto_e_token_vercel():
    vercel = 'a' * 24
    text = f'token: curto key=curta secret: oculto password=privada authorization: Bearer {vercel}'
    result = mascarar(text)
    for value in ('curto', 'curta', 'oculto', 'privada', vercel):
        assert value not in result


def test_token_vercel_sem_nome_de_campo_nao_e_mascarado():
    value = 'identificador ' + 'a' * 24
    assert mascarar(value) == value


def test_palavras_comuns_nao_sao_mascaradas():
    value = 'Token budget definido; o secret sauce fica no password reset do produto.'
    assert mascarar(value) == value
