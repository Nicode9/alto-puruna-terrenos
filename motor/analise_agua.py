"""Análise de água do terreno: córregos, drenagens e áreas úmidas que o mapa não mostra.

Etapa obrigatória do /novo-terreno, ANTES de gerar a maquete. O relevo de 30 m da maquete não enxerga
córrego pequeno, e um córrego no meio do lote pode tirar metade da área útil (APP).

    python3 motor/analise_agua.py terrenos/<pasta>
        → terrenos/<pasta>/analise/agua.jpg         imagem de satélite em alta resolução com:
                                                      divisas dos lotes, rios já conhecidos (OSM/KML) e faixa de APP,
                                                      linhas de drenagem calculadas pelo relevo (tracejado roxo),
                                                      grade de coordenadas em pixels (para traçar)
          terrenos/<pasta>/analise/agua_limpa.jpg   a mesma imagem sem desenhos, para olhar a vegetação
          terrenos/<pasta>/analise/resumo.md        áreas, APP por lote, drenagens do relevo dentro de cada lote

    python3 motor/analise_agua.py terrenos/<pasta> --tracar "x,y x,y x,y" [--tracar "..."] [--nome "córrego"]
        Transforma uma linha que você leu na imagem agua.jpg (coordenadas da grade, em pixels) em
        terrenos/<pasta>/agua-estimada.kml, redesenha a imagem com a faixa de APP e recalcula a APP por lote.
        Depois: incluir "agua-estimada.kml" em "extras_kml" da ficha — só se o corretor confirmar que a água
        corre o ano todo ou parte do ano (ver CLAUDE.md, "Análise de água").

O que procurar na imagem (sinais de curso d'água ou área úmida):
  - faixa estreita de arbustos/árvores atravessando pasto aberto (mata ciliar);
  - linha de capim mais escuro ou verde mais forte (solo úmido);
  - palmeiras, taboas ou brejo em linha;
  - a linha cai num fundo de vale (coincide com o tracejado roxo do relevo).

Imagem: Esri World Imagery (~0,5 m). Uso SÓ para análise interna — nunca publicar essa imagem nem colocá-la
na maquete (os termos da Esri não cobrem redistribuição).
"""
import argparse
import io
import json
import math
import os
import sys

from PIL import Image, ImageDraw, ImageFont

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import fontes   # noqa: E402
from geo import Proj, area, dentro, dist_linha, ler_kml   # noqa: E402

ESRI = 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}'
NOMES_RIO = ('rio', 'córrego', 'corrego', 'riacho', 'ribeirão', 'ribeirao', 'arroio', 'sanga', 'água', 'agua')
# linhas "faixa encharcada"/"brejo" sem APP (ver CLAUDE.md) não entram na conta de APP


def fonte(tam):
    for f in ('/System/Library/Fonts/Supplemental/Arial Bold.ttf', 'C:/Windows/Fonts/arialbd.ttf',
              '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'):
        if os.path.exists(f):
            return ImageFont.truetype(f, tam)
    return ImageFont.load_default()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('pasta')
    ap.add_argument('--tracar', action='append', default=[], help='"x,y x,y ..." em pixels da imagem agua.jpg')
    ap.add_argument('--nome', default='córrego (estimado por imagem, conferir)')
    a = ap.parse_args()
    pasta = os.path.abspath(a.pasta)
    with open(os.path.join(pasta, 'ficha.json'), encoding='utf-8') as f:
        ficha = json.load(f)
    cache = os.path.join(pasta, '.cache')
    saida = os.path.join(pasta, 'analise')
    os.makedirs(saida, exist_ok=True)
    app_m = float(ficha.get('app_m', 30))

    # ---- lotes e água já conhecida
    lotes = []
    for lt in ficha['lotes']:
        k = ler_kml(os.path.join(pasta, lt['kml']))
        P = max(k['poligonos'], key=lambda t: len(t[1]))[1]
        lotes.append((str(lt['id']), P))
    rios = []
    for ex in ficha.get('extras_kml', []):
        if ex == 'agua-estimada.kml':
            continue
        for nome, P in ler_kml(os.path.join(pasta, ex))['linhas']:
            if any(t in nome.lower() for t in NOMES_RIO) and not any(t in nome.lower() for t in ('encharc', 'brejo', 'efêmer', 'efemer')):
                rios.append(P)
    todos = [p for _, P in lotes for p in P]
    clon = (min(p[0] for p in todos) + max(p[0] for p in todos)) / 2
    clat = (min(p[1] for p in todos) + max(p[1] for p in todos)) / 2
    pj = Proj(clon, clat)
    xs = [pj.xy(*p)[0] for p in todos]; ys = [pj.xy(*p)[1] for p in todos]
    M = 120
    lonA, latA = pj.ll(min(xs) - M, min(ys) - M)
    lonB, latB = pj.ll(max(xs) + M, max(ys) + M)
    o = fontes.osm(cache, lonA, latA, lonB, latB)
    rios += o['rios']

    # ---- imagem de alta resolução (zoom 18, ou menor se o terreno for grande)
    z = 18
    while True:
        x0, y1 = fontes.lonlat_px(lonA, latA, z); x1, y0 = fontes.lonlat_px(lonB, latB, z)
        nt = (int(x1 // 256) - int(x0 // 256) + 1) * (int(y1 // 256) - int(y0 // 256) + 1)
        if nt <= 120 or z <= 15:
            break
        z -= 1
    tx0, ty0 = int(x0 // 256), int(y0 // 256)
    tx1, ty1 = int(x1 // 256), int(y1 // 256)
    print(f'· baixando imagem de alta resolução (zoom {z}, {nt} quadros)…')
    img = Image.new('RGB', ((tx1 - tx0 + 1) * 256, (ty1 - ty0 + 1) * 256))
    for ty in range(ty0, ty1 + 1):
        for tx in range(tx0, tx1 + 1):
            b = fontes._cache(os.path.join(cache, 'esri'), f'{z}_{tx}_{ty}.jpg', ESRI.format(z=z, x=tx, y=ty))
            img.paste(Image.open(io.BytesIO(b)).convert('RGB'), ((tx - tx0) * 256, (ty - ty0) * 256))
    # recorta na caixa do terreno
    cx0, cy0 = int(x0 - tx0 * 256), int(y0 - ty0 * 256)
    cx1, cy1 = int(x1 - tx0 * 256), int(y1 - ty0 * 256)
    img = img.crop((cx0, cy0, cx1, cy1))
    ox, oy = tx0 * 256 + cx0, ty0 * 256 + cy0
    n = 2 ** z

    def px(lon, lat):
        X, Y = fontes.lonlat_px(lon, lat, z)
        return (X - ox, Y - oy)

    def ll(x, y):
        X = (x + ox) / 256; Y = (y + oy) / 256
        return X / n * 360 - 180, math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * Y / n))))

    img.save(os.path.join(saida, 'agua_limpa.jpg'), quality=90)
    W, H = img.size
    mpp = 156543.03 * math.cos(math.radians(clat)) / n     # metros por pixel

    # ---- linhas de drenagem pelo relevo (D8, área de contribuição)
    print('· calculando drenagens pelo relevo…')
    rel = fontes.Relevo(cache, 15, lonA, latA, lonB, latB)
    passo = 8.0
    gx = int((max(xs) - min(xs) + 2 * M) / passo) + 1
    gy = int((max(ys) - min(ys) + 2 * M) / passo) + 1
    X0, Y0 = min(xs) - M, min(ys) - M
    Hh = [[rel.alt(*pj.ll(X0 + i * passo, Y0 + j * passo)) for i in range(gx)] for j in range(gy)]
    rec = {}
    for j in range(gy):
        for i in range(gx):
            best, bv = None, Hh[j][i]
            for dj in (-1, 0, 1):
                for di in (-1, 0, 1):
                    if (di or dj) and 0 <= i + di < gx and 0 <= j + dj < gy:
                        q = Hh[j + dj][i + di]
                        dq = (bv - q) / math.hypot(di, dj)
                        if q < Hh[j][i] and (best is None or dq > best[0]):
                            best = (dq, (i + di, j + dj))
            if best:
                rec[(i, j)] = best[1]
    ordem = sorted(((Hh[j][i], (i, j)) for j in range(gy) for i in range(gx)), reverse=True)
    acc = {c: 1 for _, c in ordem}
    for _, c in ordem:
        if c in rec:
            acc[rec[c]] += acc[c]
    limiar = 10000 / (passo * passo)       # ≥ 1 ha de contribuição
    dren = [c for c, v in acc.items() if v >= limiar]

    # ---- traçados do usuário
    tracos_ll = []
    for t in a.tracar:
        pts = [tuple(map(float, s.split(','))) for s in t.split()]
        tracos_ll.append([ll(*p) for p in pts])
    if tracos_ll:
        pm = ''.join(f'<Placemark><name>{a.nome}</name><LineString><coordinates>'
                     + ' '.join(f'{lo:.7f},{la:.7f},0' for lo, la in T) + '</coordinates></LineString></Placemark>' for T in tracos_ll)
        with open(os.path.join(pasta, 'agua-estimada.kml'), 'w', encoding='utf-8') as f:
            f.write('<?xml version="1.0" encoding="UTF-8"?><kml xmlns="http://www.opengis.net/kml/2.2"><Document>'
                    f'<name>água estimada por imagem</name>{pm}</Document></kml>')

    # ---- APP: área por lote
    linhas_app = [[pj.xy(*p) for p in R] for R in rios] + [[pj.xy(*p) for p in T] for T in tracos_ll]
    resumo = ['# Análise de água', '', f'Imagem: Esri World Imagery, zoom {z} (~{mpp:.2f} m/pixel). Uso só interno.', '']
    over = Image.new('RGBA', img.size, (0, 0, 0, 0)); od = over.load()
    lotes_xy = [(i, [pj.xy(*p) for p in P]) for i, P in lotes]
    passo_px = max(2, int(2 / mpp))
    for i, P in lotes_xy:
        tot = app = 0
        bx = [p[0] for p in P]; by = [p[1] for p in P]
        y = min(by)
        while y < max(by):
            x = min(bx)
            while x < max(bx):
                if dentro(P, x, y):
                    tot += 1
                    if linhas_app and min(dist_linha((x, y), L) for L in linhas_app) < app_m:
                        app += 1
                x += 2
            y += 2
        dr = sum(1 for c in dren if dentro(P, X0 + c[0] * passo, Y0 + c[1] * passo)) * passo
        resumo += [f'## Lote {i}', '', f'- Área (KML): {tot * 4:,.0f} m²'.replace(',', '.'),
                   f'- APP de {app_m:.0f} m dos cursos d\'água conhecidos/traçados: {app * 4:,.0f} m² ({100 * app / max(tot, 1):.0f}%)'.replace(',', '.'),
                   f'- Drenagens do relevo (≥ 1 ha de contribuição) dentro do lote: ~{dr:.0f} m' + (' → **procurar sinal de água na imagem**' if dr > 30 else ''), '']
    if linhas_app:
        for yy in range(0, H, passo_px):
            for xx in range(0, W, passo_px):
                q = pj.xy(*ll(xx, yy))
                if min(dist_linha(q, L) for L in linhas_app) < app_m:
                    for dx in range(passo_px):
                        for dy in range(passo_px):
                            if xx + dx < W and yy + dy < H:
                                od[xx + dx, yy + dy] = (40, 160, 255, 70)
    im = Image.alpha_composite(img.convert('RGBA'), over)
    d = ImageDraw.Draw(im)
    f_ = fonte(max(14, W // 70))
    # drenagens do relevo (roxo)
    for c in dren:
        x, y = px(*pj.ll(X0 + c[0] * passo, Y0 + c[1] * passo))
        d.ellipse((x - 2, y - 2, x + 2, y + 2), fill=(200, 60, 255, 230))
    for R in rios:
        d.line([px(*p) for p in R], fill=(0, 200, 255, 255), width=4)
    for T in tracos_ll:
        d.line([px(*p) for p in T], fill=(0, 230, 255, 255), width=5)
    cores = [(255, 80, 40), (255, 220, 0), (120, 255, 120), (255, 120, 220), (255, 255, 255), (255, 160, 0)]
    for k, (i, P) in enumerate(lotes):
        c = cores[k % len(cores)] + (255,)
        d.line([px(*p) for p in P + [P[0]]], fill=c, width=4)
        cxp = sum(px(*p)[0] for p in P) / len(P); cyp = sum(px(*p)[1] for p in P) / len(P)
        d.text((cxp, cyp), i, fill=c, font=f_, stroke_width=3, stroke_fill=(0, 0, 0, 255))
    # grade de coordenadas (pixels) para traçar
    g = 100
    for x in range(0, W, g):
        d.line([(x, 0), (x, H)], fill=(255, 255, 255, 45), width=1)
        d.text((x + 2, 2), str(x), fill=(255, 255, 255, 255), font=fonte(12), stroke_width=2, stroke_fill=(0, 0, 0, 255))
    for y in range(0, H, g):
        d.line([(0, y), (W, y)], fill=(255, 255, 255, 45), width=1)
        d.text((2, y + 2), str(y), fill=(255, 255, 255, 255), font=fonte(12), stroke_width=2, stroke_fill=(0, 0, 0, 255))
    leg = 'azul: água conhecida/traçada + APP · roxo: drenagem pelo relevo · grade em pixels (para --tracar)'
    d.text((8, H - 24), leg, fill=(255, 255, 255, 255), font=fonte(13), stroke_width=2, stroke_fill=(0, 0, 0, 255))
    im.convert('RGB').save(os.path.join(saida, 'agua.jpg'), quality=90)
    resumo += ['## Como ler', '',
               '- **Azul:** água conhecida (OpenStreetMap/KML) ou traçada, com a faixa de APP.',
               '- **Roxo:** fundo de vale pelo relevo (~30 m). Indica onde a água *pode* correr, mas não prova.',
               '- Confirmar na imagem limpa (`agua_limpa.jpg`) e nas fotos de drone: faixa de arbustos cortando o pasto, capim mais escuro, palmeiras ou taboas em linha.',
               '- **Regime decide a APP:** curso perene ou intermitente → APP; efêmero (só com chuva) → sem APP. Perguntar ao corretor.', '']
    with open(os.path.join(saida, 'resumo.md'), 'w', encoding='utf-8') as f:
        f.write('\n'.join(resumo))
    print('\n'.join(resumo))
    print(f'OK → {os.path.relpath(os.path.join(saida, "agua.jpg"))}  ({W}×{H} px, ~{mpp:.2f} m/px)')


if __name__ == '__main__':
    main()
