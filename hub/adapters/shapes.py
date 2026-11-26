"""Valida objetos e listas antes de percorrer respostas externas."""


def objeto(value):
    return value if isinstance(value, dict) else {}


def registros(value):
    return [row for row in value if isinstance(row, dict)] if isinstance(value, list) else []
