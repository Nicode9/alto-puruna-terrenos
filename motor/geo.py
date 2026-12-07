"""Geometria: leitura de KML/KMZ, projeção local em metros e utilidades de polígono.

Frame local: x = leste, y = norte (metros), origem no centro dos lotes.
Rumo (bearing) em graus: 0 = norte, 90 = leste (sentido horário), como na bússola.
"""
import math
import re
import zipfile

R_TERRA = 6371000.0


# ---------------------------------------------------------------- KML
def _ler_texto_kml(caminho):
    if caminho.lower().endswith('.kmz'):
        with zipfile.ZipFile(caminho) as z:
            nome = next(n for n in z.namelist() if n.lower().endswith('.kml'))
            return z.read(nome).decode('utf-8', 'replace')
    with open(caminho, encoding='utf-8', errors='replace') as f:
        return f.read()


def _coords(bloco):
    pts = []
    for tok in bloco.split():
        partes = tok.split(',')
        if len(partes) >= 2:
            pts.append((float(partes[0]), float(partes[1])))
    return pts


def ler_kml(caminho):
    """Devolve {'poligonos': [(nome, [(lon, lat), ...])], 'linhas': [(nome, [(lon, lat), ...])], 'pontos': [...]}.

    Polígono: só o contorno externo; o último vértice repetido é removido.
    """
    s = _ler_texto_kml(caminho)
    out = {'poligonos': [], 'linhas': [], 'pontos': []}
    placemarks = re.findall(r'<Placemark\b.*?</Placemark>', s, re.S) or [s]
    for pm in placemarks:
        m = re.search(r'<name>(.*?)</name>', pm, re.S)
        nome = re.sub(r'<!\[CDATA\[|\]\]>', '', m.group(1)).strip() if m else ''
        for pol in re.findall(r'<Polygon\b.*?</Polygon>', pm, re.S):
            ext = re.search(r'<outerBoundaryIs>.*?<coordinates>(.*?)</coordinates>', pol, re.S)
            if not ext:
                continue
            P = _coords(ext.group(1))
            if len(P) > 2 and P[0] == P[-1]:
                P = P[:-1]
            if len(P) >= 3:
                out['poligonos'].append((nome, P))
        for ln in re.findall(r'<LineString\b.*?</LineString>', pm, re.S):
            c = re.search(r'<coordinates>(.*?)</coordinates>', ln, re.S)
            if c:
                P = _coords(c.group(1))
                if len(P) >= 2:
                    out['linhas'].append((nome, P))
        for pt in re.findall(r'<Point\b.*?</Point>', pm, re.S):
            c = re.search(r'<coordinates>(.*?)</coordinates>', pt, re.S)
            if c:
                P = _coords(c.group(1))
                if P:
                    out['pontos'].append((nome, P[0]))
    return out


# ---------------------------------------------------------------- projeção
class Proj:
    """Equiretangular local: precisão de centímetros na escala de alguns km."""

    def __init__(self, lon0, lat0):
        self.lon0, self.lat0 = lon0, lat0
        self.k = math.cos(math.radians(lat0))

    def xy(self, lon, lat):
        return ((lon - self.lon0) * math.pi / 180 * R_TERRA * self.k,
                (lat - self.lat0) * math.pi / 180 * R_TERRA)

    def ll(self, x, y):
        return (self.lon0 + x / (R_TERRA * self.k) * 180 / math.pi,
                self.lat0 + y / R_TERRA * 180 / math.pi)


# ---------------------------------------------------------------- vetores e polígonos
def vec(rumo, d=1.0):
    b = math.radians(rumo)
    return (d * math.sin(b), d * math.cos(b))


def rumo(a, b):
    return (math.degrees(math.atan2(b[0] - a[0], b[1] - a[1])) + 360) % 360


def area(P):
    return abs(sum(P[i][0] * P[(i + 1) % len(P)][1] - P[(i + 1) % len(P)][0] * P[i][1]
                   for i in range(len(P)))) / 2


def perimetro(P):
    return sum(math.dist(P[i], P[(i + 1) % len(P)]) for i in range(len(P)))


def centroide(P):
    a = 0.0; cx = cy = 0.0
    for i in range(len(P)):
        x1, y1 = P[i]; x2, y2 = P[(i + 1) % len(P)]
        c = x1 * y2 - x2 * y1
        a += c; cx += (x1 + x2) * c; cy += (y1 + y2) * c
    if abs(a) < 1e-9:
        return (sum(p[0] for p in P) / len(P), sum(p[1] for p in P) / len(P))
    return (cx / (3 * a), cy / (3 * a))


def dentro(P, x, y):
    c = False
    n = len(P)
    for i in range(n):
        (x1, y1), (x2, y2) = P[i], P[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            c = not c
    return c


def dist_seg(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    L2 = dx * dx + dy * dy
    t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L2))
    return math.hypot(p[0] - (a[0] + dx * t), p[1] - (a[1] + dy * t))


def dist_linha(p, P):
    return min(dist_seg(p, P[i], P[i + 1]) for i in range(len(P) - 1)) if len(P) > 1 else math.dist(p, P[0])


def dist_borda(P, p):
    n = len(P)
    return min(dist_seg(p, P[i], P[(i + 1) % n]) for i in range(n))


def ponto_mais_proximo(p, P):
    """ponto da polilinha P mais perto de p."""
    best, bp = 1e18, P[0]
    for i in range(len(P) - 1):
        a, b = P[i], P[i + 1]
        dx, dy = b[0] - a[0], b[1] - a[1]
        L2 = dx * dx + dy * dy
        t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L2))
        q = (a[0] + dx * t, a[1] + dy * t)
        d = math.dist(p, q)
        if d < best:
            best, bp = d, q
    return bp


def recortar_linha(P, x0, y0, x1, y1, margem=0.0):
    """mantém o maior trecho contínuo da polilinha dentro da caixa (vértices fora são descartados)."""
    trechos, cur = [], []
    for p in P:
        if x0 - margem <= p[0] <= x1 + margem and y0 - margem <= p[1] <= y1 + margem:
            cur.append(p)
        elif cur:
            trechos.append(cur); cur = []
    if cur:
        trechos.append(cur)
    return [t for t in trechos if len(t) >= 2]


def densificar(P, passo):
    out = []
    for i in range(len(P) - 1):
        a, b = P[i], P[i + 1]
        n = max(1, int(math.ceil(math.dist(a, b) / passo)))
        for k in range(n):
            out.append((a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n))
    out.append(P[-1])
    return out


def r2(p):
    return [round(p[0], 2), round(p[1], 2)]
