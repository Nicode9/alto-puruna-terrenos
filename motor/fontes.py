"""Download dos dados abertos, com cache em terrenos/<slug>/.cache/ (rodar de novo não baixa de novo).

- Relevo: AWS Terrain Tiles (formato Terrarium). Base SRTM/ASTER ~30 m no Brasil.
  Gratuito, sem chave e sem limite diário.
- Satélite: Sentinel-2 cloudless (EOX). Duas versões (campo "satelite" da ficha):
    "2023" (padrão, FASE DE TESTES): imagem mais recente, licença CC BY-NC-SA 4.0 — NÃO permite uso comercial.
    "2016": imagem mais antiga, licença CC BY 4.0 — permite uso comercial. Usar esta quando a maquete
            passar a ser usada para vender (ver CLAUDE.md, "Licença do satélite").
- Estradas e rios: OpenStreetMap via Overpass API (ODbL), com espelhos e novas tentativas.
"""
import io
import json
import math
import os
import time
import urllib.parse
import urllib.request

from PIL import Image

UA = 'gerador-maquete-terreno/1.0 (+https://github.com)'
TERRARIUM = 'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png'
SATELITES = {
    '2023': dict(url='https://tiles.maps.eox.at/wmts/1.0.0/s2cloudless-2023_3857/default/g/{z}/{y}/{x}.jpg',
                 credito='satélite Sentinel-2 cloudless 2023 (EOX, CC BY-NC-SA 4.0)', limiar=41),
    '2016': dict(url='https://tiles.maps.eox.at/wmts/1.0.0/s2cloudless_3857/default/g/{z}/{y}/{x}.jpg',
                 credito='satélite Sentinel-2 cloudless 2016 (EOX, CC BY 4.0)', limiar=67),
}
SATELITE_PADRAO = '2023'
OVERPASS = ['https://overpass-api.de/api/interpreter',
            'https://overpass.kumi.systems/api/interpreter',
            'https://maps.mail.ru/osm/tools/overpass/api/interpreter']


def _baixar(url, dados=None, tentativas=4, espera=2.0):
    ultimo = None
    for i in range(tentativas):
        try:
            req = urllib.request.Request(url, data=dados, headers={'User-Agent': UA})
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read()
        except Exception as e:      # rede instável / servidor ocupado: tenta de novo com espera crescente
            ultimo = e
            time.sleep(espera * (2 ** i))
    raise RuntimeError(f'falha ao baixar {url}: {ultimo}')


def _cache(pasta, nome, url, dados=None):
    os.makedirs(pasta, exist_ok=True)
    f = os.path.join(pasta, nome)
    if os.path.exists(f) and os.path.getsize(f) > 0:
        with open(f, 'rb') as h:
            return h.read()
    b = _baixar(url, dados)
    with open(f, 'wb') as h:
        h.write(b)
    return b


# ---------------------------------------------------------------- tiles (Web Mercator)
def lonlat_px(lon, lat, z):
    """coordenada global em pixels (tiles de 256 px) no zoom z."""
    n = 2 ** z
    x = (lon + 180) / 360 * n * 256
    s = math.sin(math.radians(lat))
    y = (0.5 - math.log((1 + s) / (1 - s)) / (4 * math.pi)) * n * 256
    return x, y


class Relevo:
    """Amostrador de altitude (m) a partir de um mosaico de tiles Terrarium num zoom fixo."""

    def __init__(self, cache, z, lon0, lat0, lon1, lat1):
        self.z = z
        x0, y1 = lonlat_px(min(lon0, lon1), min(lat0, lat1), z)
        x1, y0 = lonlat_px(max(lon0, lon1), max(lat0, lat1), z)
        self.tx0, self.ty0 = int(x0 // 256), int(y0 // 256)
        self.tx1, self.ty1 = int(x1 // 256), int(y1 // 256)
        self.W = (self.tx1 - self.tx0 + 1) * 256
        self.H = (self.ty1 - self.ty0 + 1) * 256
        self.h = [0.0] * (self.W * self.H)
        for ty in range(self.ty0, self.ty1 + 1):
            for tx in range(self.tx0, self.tx1 + 1):
                b = _cache(os.path.join(cache, 'relevo'), f'{z}_{tx}_{ty}.png', TERRARIUM.format(z=z, x=tx, y=ty))
                im = Image.open(io.BytesIO(b)).convert('RGB')
                px = im.tobytes()
                ox, oy = (tx - self.tx0) * 256, (ty - self.ty0) * 256
                for j in range(256):
                    base = (oy + j) * self.W + ox
                    for i in range(256):
                        o = (j * 256 + i) * 3
                        self.h[base + i] = px[o] * 256 + px[o + 1] + px[o + 2] / 256 - 32768

    def alt(self, lon, lat):
        x, y = lonlat_px(lon, lat, self.z)
        fx = min(max(x - self.tx0 * 256 - .5, 0), self.W - 1.001)
        fy = min(max(y - self.ty0 * 256 - .5, 0), self.H - 1.001)
        i, j = int(fx), int(fy)
        a, b = fx - i, fy - j
        h = self.h; W = self.W
        return (h[j * W + i] * (1 - a) * (1 - b) + h[j * W + i + 1] * a * (1 - b)
                + h[(j + 1) * W + i] * (1 - a) * b + h[(j + 1) * W + i + 1] * a * b)


def satelite(cache, z, lon0, lat0, lon1, lat1, versao=SATELITE_PADRAO):
    """mosaico de satélite cobrindo a caixa. Devolve (Image RGB, meta) — meta no formato que a maquete usa."""
    x0, y1 = lonlat_px(min(lon0, lon1), min(lat0, lat1), z)
    x1, y0 = lonlat_px(max(lon0, lon1), max(lat0, lat1), z)
    tx0, ty0, tx1, ty1 = int(x0 // 256), int(y0 // 256), int(x1 // 256), int(y1 // 256)
    W, H = (tx1 - tx0 + 1) * 256, (ty1 - ty0 + 1) * 256
    im = Image.new('RGB', (W, H))
    for ty in range(ty0, ty1 + 1):
        for tx in range(tx0, tx1 + 1):
            b = _cache(os.path.join(cache, 'satelite-' + versao), f'{z}_{tx}_{ty}.jpg', SATELITES[versao]['url'].format(z=z, x=tx, y=ty))
            im.paste(Image.open(io.BytesIO(b)).convert('RGB'), ((tx - tx0) * 256, (ty - ty0) * 256))
    return im, dict(z=z, tx0=tx0, ty0=ty0, W=W, H=H)


def osm(cache, lon0, lat0, lon1, lat1):
    """estradas e cursos d'água do OpenStreetMap na caixa. Devolve {'estradas': [[(lon,lat)...]], 'rios': [...]}.
    Se todos os servidores falharem, devolve listas vazias e o aviso fica no relatório."""
    s, w, n, e = min(lat0, lat1), min(lon0, lon1), max(lat0, lat1), max(lon0, lon1)
    q = (f'[out:json][timeout:40];('
         f'way["highway"]({s},{w},{n},{e});'
         f'way["waterway"~"stream|river|canal|ditch|drain"]({s},{w},{n},{e}););out geom;')
    nome = f'osm_{s:.5f}_{w:.5f}_{n:.5f}_{e:.5f}.json'
    f = os.path.join(cache, nome)
    dados = None
    if os.path.exists(f):
        with open(f) as h:
            dados = json.load(h)
    else:
        corpo = urllib.parse.urlencode({'data': q}).encode()
        for url in OVERPASS:
            try:
                b = _baixar(url, corpo, tentativas=3, espera=3.0)
                dados = json.loads(b)
                os.makedirs(cache, exist_ok=True)
                with open(f, 'w') as h:
                    json.dump(dados, h)
                break
            except Exception:
                continue
    out = {'estradas': [], 'rios': [], 'ok': dados is not None}
    if not dados:
        return out
    for el in dados.get('elements', []):
        geom = el.get('geometry')
        if not geom:
            continue
        P = [(g['lon'], g['lat']) for g in geom]
        t = el.get('tags', {})
        if 'waterway' in t:
            out['rios'].append(P)
        elif t.get('highway') not in ('footway', 'path', 'steps', 'cycleway', 'bridleway', 'proposed', 'construction'):
            out['estradas'].append(P)
    return out
