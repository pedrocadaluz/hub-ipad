"""Gera o ícone h sem dependências de execução ou ferramentas externas."""

from pathlib import Path
import struct


def gerar(destino):
    imagens = []
    for tamanho in (16, 24, 32, 48, 64, 128, 256):
        pixels = bytearray()
        for y in reversed(range(tamanho)):
            for x in range(tamanho):
                px, py = (x + 0.5) * 64 / tamanho, (y + 0.5) * 64 / tamanho
                haste = 19 <= px < 26 and 14 <= py < 49
                perna = 39 <= px < 46 and 35 <= py < 49
                arco = 26 <= px < 46 and 26 <= py < 38 and 5 <= ((px - 33) ** 2 + (py - 37) ** 2) ** 0.5 < 13
                r, g, b = (240, 234, 226) if haste or perna or arco else (20, 17, 15)
                pixels.extend((b, g, r, 255))
        mascara = bytes(((tamanho + 31) // 32) * 4 * tamanho)
        cabecalho = struct.pack('<IIIHHIIIIII', 40, tamanho, tamanho * 2, 1, 32, 0, len(pixels), 0, 0, 0, 0)
        imagens.append((tamanho, cabecalho + pixels + mascara))
    offset = 6 + len(imagens) * 16
    entradas = bytearray()
    for tamanho, dados in imagens:
        entradas.extend(struct.pack('<BBBBHHII', tamanho % 256, tamanho % 256, 0, 0, 1, 32, len(dados), offset))
        offset += len(dados)
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_bytes(struct.pack('<HHH', 0, 1, len(imagens)) + entradas + b''.join(dados for _, dados in imagens))


if __name__ == '__main__':
    gerar(Path(__file__).resolve().parent.parent / 'assets/hub.ico')
