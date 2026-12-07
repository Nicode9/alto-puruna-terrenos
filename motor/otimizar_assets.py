"""Gera as versões leves (celular) dos assets compartilhados: assets/m/<arquivo>.webp

Rodar só quando um asset de assets/ for trocado ou incluído:
    python3 motor/otimizar_assets.py

- texturas e árvores-imagem: metade da resolução (WebP com perda, qualidade 82)
- céus HDR: guardados como par WebP SEM perda (mantissa RGB + expoente, formato RGBE).
  O par é decodificado para ponto flutuante, reduzido 2×2 e recodificado. Redimensionar
  as duas imagens separadamente estragaria o HDR.
"""
import glob
import math
import os

from PIL import Image

AQUI = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(AQUI, '..', 'assets')
SAIDA = os.path.join(ASSETS, 'm')


def reduzir_textura(caminho):
    im = Image.open(caminho)
    w, h = im.size
    im = im.resize((w // 2, h // 2), Image.LANCZOS)
    im.save(os.path.join(SAIDA, os.path.basename(caminho)), 'WEBP', quality=82, method=6)


def rgbe_para_float(rgb, e):
    """devolve lista de (r, g, b) em ponto flutuante — mesmo decodificador da maquete."""
    w, h = rgb.size
    a = rgb.tobytes()
    ex = e.tobytes()
    out = [None] * (w * h)
    for i in range(w * h):
        ee = ex[i * 3]
        if ee == 0:
            out[i] = (0.0, 0.0, 0.0)
            continue
        s = 2.0 ** (ee - 136)
        o = i * 3
        out[i] = ((a[o] + .5) * s, (a[o + 1] + .5) * s, (a[o + 2] + .5) * s)
    return out


def float_para_rgbe(px, w, h):
    rgb = bytearray(w * h * 3)
    ex = bytearray(w * h * 3)
    for i, (r, g, b) in enumerate(px):
        m = max(r, g, b)
        if m < 1e-32:
            continue
        # m = f * 2**k, f em [0.5, 1)  ->  mantissa 0..255 com expoente k+128 (+8 do formato da maquete)
        f, k = math.frexp(m)
        ee = k + 128
        s = 2.0 ** (ee - 136)
        if ee < 1 or ee > 255:
            continue
        rgb[i * 3] = max(0, min(255, int(r / s)))
        rgb[i * 3 + 1] = max(0, min(255, int(g / s)))
        rgb[i * 3 + 2] = max(0, min(255, int(b / s)))
        ex[i * 3] = ex[i * 3 + 1] = ex[i * 3 + 2] = ee
    return (Image.frombytes('RGB', (w, h), bytes(rgb)), Image.frombytes('RGB', (w, h), bytes(ex)))


def reduzir_ceu(base):
    rgb = Image.open(base + '_rgb.webp').convert('RGB')
    e = Image.open(base + '_e.webp').convert('RGB')
    w, h = rgb.size
    px = rgbe_para_float(rgb, e)
    W, H = w // 2, h // 2
    red = []
    for j in range(H):
        for i in range(W):
            acc = [0.0, 0.0, 0.0]
            for dj in (0, 1):
                for di in (0, 1):
                    p = px[(j * 2 + dj) * w + i * 2 + di]
                    acc[0] += p[0]; acc[1] += p[1]; acc[2] += p[2]
            red.append((acc[0] / 4, acc[1] / 4, acc[2] / 4))
    a, b = float_para_rgbe(red, W, H)
    nome = os.path.basename(base)
    a.save(os.path.join(SAIDA, nome + '_rgb.webp'), 'WEBP', lossless=True)
    b.save(os.path.join(SAIDA, nome + '_e.webp'), 'WEBP', lossless=True)


if __name__ == '__main__':
    os.makedirs(SAIDA, exist_ok=True)
    for f in sorted(glob.glob(os.path.join(ASSETS, '*.webp'))):
        nome = os.path.basename(f)
        if nome.startswith('sky_'):
            continue
        reduzir_textura(f)
        print('textura', nome)
    for f in sorted(glob.glob(os.path.join(ASSETS, 'sky_*_rgb.webp'))):
        base = f[:-len('_rgb.webp')]
        reduzir_ceu(base)
        print('céu', os.path.basename(base))
