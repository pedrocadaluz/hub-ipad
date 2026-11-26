import re

_URL_CREDENTIALS = re.compile(r'(?i)(://)([^/@:\s]+):([^/@\s]+)@')
_SECRET_PAIR = re.compile(r'(?i)\b(token|key|secret|password|authorization)\b(\s*[=:]\s*)((?:Bearer\s+)?[^\s,;&]+(?:\s+[A-Za-z0-9._~+/-]{20,})?)')

_PATTERNS = [
    (re.compile(r'(?<!\d)(\d{3})\.?\s?(\d{3})\.?\s?(\d{3})-?\s?(\d{2})(?!\d)'), 'CPF'),
    (re.compile(r'(?<!\d)(\d{2})\.?\s?(\d{3})\.?\s?(\d{3})/?\s?(\d{4})-?\s?(\d{2})(?!\d)'), 'CNPJ'),
    (re.compile(r'(?i)(?<![\w.+-])[\w.+-]+@[\w.-]+\.[a-z]{2,}(?!\w)'), 'E-MAIL'),
    (re.compile(r'(?<!\d)(?:\+?55\s*)?(?:(?:\(?\d{2}\)?\s*)?9?\d{4}[-. ]\d{4}|\(?\d{2}\)?\s*9?\d{4}[-.]?\d{4})(?!\d)'), 'TELEFONE'),
    (re.compile(r'(?<![A-Za-z0-9_-])eyJ[A-Za-z0-9_-]{5,}\.[A-Za-z0-9_-]{5,}\.[A-Za-z0-9_-]{5,}(?![A-Za-z0-9_-])'), 'JWT'),
    (re.compile(r'(?i)\b(?:gh[pousr]_[A-Za-z0-9_]{20,}|github_pat_[A-Za-z0-9_]{20,}|sk-[A-Za-z0-9_-]{20,}|xox[baprs]-[A-Za-z0-9-]{10,}|Bearer\s+[A-Za-z0-9._~+/-]{20,}|(?:rnd_|sbp_)[A-Za-z0-9_-]{16,}|AIzaSy[A-Za-z0-9_-]{20,}|[A-Za-z0-9_-]{40,})\b'), 'TOKEN'),
]


def mascarar(texto: str) -> str:
    result = str(texto)
    result = _URL_CREDENTIALS.sub(lambda match: f'{match.group(1)}[CREDENCIAL ocultada]@', result)
    result = _SECRET_PAIR.sub(lambda match: f'{match.group(1)}{match.group(2)}[TOKEN ocultado]', result)
    for pattern, label in _PATTERNS:
        result = pattern.sub(f'[{label} ocultado]', result)
    return result
