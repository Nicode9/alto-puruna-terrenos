"""Implantação automática: onde a casa fica no lote, para onde olha, e onde vão garagem, caminho,
pomar, horta, galinheiro e cabanas.

Critérios da casa (nesta ordem de peso):
  1. fora da APP (30 m de curso d'água) e com folga das divisas
  2. terreno aberto (pouca mata no satélite) — não derrubar mata
  3. ponto alto do lote (vista) e com pouca declividade sob a casa
  4. perto do acesso
A frente da casa (deck, sala) olha morro abaixo (vista), puxada para o norte quando a vista
permite (sol de inverno no hemisfério sul).
A ficha pode fixar o ponto e a direção da casa (lote.casa_local), e aí nada disso é calculado.
"""
import math

from geo import (dentro, dist_borda, dist_linha, ponto_mais_proximo, rumo, vec, densificar, perimetro, area)


class Ctx:
    """o que a implantação precisa saber do terreno."""

    def __init__(self, h, mata, rios, estradas, app_m=30.0, nascentes=(), app_nascente=50.0, umidos=(), folga_umido=10.0):
        self.h, self.mata, self.rios, self.estradas, self.app_m = h, mata, rios, estradas, app_m
        self.nascentes, self.app_nascente = list(nascentes), app_nascente
        # faixas encharcadas sem APP: não há proteção legal, mas não se constrói em cima (folga técnica)
        self.umidos, self.folga_umido = list(umidos), folga_umido

    def dist_rio(self, p):
        return min((dist_linha(p, R) for R in self.rios), default=1e9)

    def em_app(self, p):
        return (self.dist_rio(p) < self.app_m or any(math.dist(p, n) < self.app_nascente for n in self.nascentes)
                or any(dist_linha(p, U) < self.folga_umido for U in self.umidos))

    def declive(self, p, d=12.0):
        gx = (self.h(p[0] + d, p[1]) - self.h(p[0] - d, p[1])) / (2 * d)
        gy = (self.h(p[0], p[1] + d) - self.h(p[0], p[1] - d)) / (2 * d)
        desce = (math.degrees(math.atan2(-gx, -gy)) + 360) % 360     # rumo morro abaixo
        return desce, math.hypot(gx, gy)


def _frame(c, F, casa):
    """origin, r, b para a casa centrada em c olhando para o rumo F."""
    r = vec(F - 90); b = vec(F + 180)
    uc, wc = casa['uc'], casa['D'] / 2
    o = (c[0] - uc * r[0] - wc * b[0], c[1] - uc * r[1] - wc * b[1])
    return o, r, b


def _h2w(o, r, b):
    return lambda u, w: (o[0] + u * r[0] + w * b[0], o[1] + u * r[1] + w * b[1])


def _rect_pts(rc, n=3):
    u0, w0, u1, w1 = rc
    return [(u0 + (u1 - u0) * i / n, w0 + (w1 - w0) * j / n) for i in range(n + 1) for j in range(n + 1)]


def _mistura_rumo(a, b, t):
    """rumo entre a e b (fração t para b), pelo menor arco."""
    d = ((b - a + 540) % 360) - 180
    return (a + d * t) % 360


def _direcoes(ctx, c, fixo=None):
    if fixo is not None:
        return [fixo]
    desce, _ = ctx.declive(c, 20)
    dn = abs(((desce - 0 + 540) % 360) - 180)          # distância angular até o norte
    base = _mistura_rumo(desce, 0, .35) if dn < 100 else desce
    return [base, (base + 20) % 360, (base - 20) % 360]


def _avaliar(ctx, lote, casa, c, F, outros, h_rank):
    o, r, b = _frame(c, F, casa)
    H = _h2w(o, r, b)
    u0, w0, u1, w1 = casa['extent']
    pegada = [H(u, w) for (u, w) in _rect_pts((u0 - 4, w0 - 4, u1 + 4, w1 + 4), 4)]
    for p in pegada:
        if not dentro(lote, *p) or ctx.em_app(p) or dist_borda(lote, p) < 6:
            return None
        for q in outros:
            if math.dist(p, q) < 40:
                return None
    vol = [H(u, w) for v in casa['volumes'] for (u, w) in _rect_pts(v, 3)]
    hs = [ctx.h(*p) for p in vol]
    desnivel = max(hs) - min(hs)
    mata = sum(ctx.mata(*p) for p in pegada) / len(pegada)
    d_est = min((dist_linha(c, E) for E in ctx.estradas), default=80)
    score = (1.3 * (1 - mata) + 1.0 * h_rank(ctx.h(*c)) - desnivel / 5.0
             - max(0.0, d_est - 120) / 250 + min(dist_borda(lote, c), 40) / 200)
    return score, desnivel, mata


def implantar_casa(ctx, lote, casa, fixo=None, outros=()):
    """escolhe centro e direção. fixo = (centro_xy, rumo) ou (centro_xy, None)."""
    hs = sorted(ctx.h(x, y) for x, y in _grade(lote, 8))
    h_rank = (lambda z: sum(1 for v in hs if v <= z) / len(hs)) if hs else (lambda z: .5)
    if fixo:
        c, F = fixo
        return c, (F if F is not None else _direcoes(ctx, c)[0]), []
    cands = []
    for p in _grade(lote, 6):
        if ctx.em_app(p) or dist_borda(lote, p) < 15:
            continue
        for F in _direcoes(ctx, p):
            s = _avaliar(ctx, lote, casa, p, F, outros, h_rank)
            if s:
                cands.append((s[0], p, F))
    if not cands:
        # lote pequeno ou estreito: relaxa a folga das divisas e aceita qualquer direção
        for p in _grade(lote, 4):
            for F in range(0, 360, 30):
                o, r, b = _frame(p, F, casa)
                H = _h2w(o, r, b)
                if all(dentro(lote, *H(u, w)) for v in casa['volumes'] for (u, w) in _rect_pts(v, 2)):
                    cands.append((-ctx.mata(*p), p, F))
        if not cands:
            raise SystemExit('A casa não cabe neste lote com esse tamanho. Reduza a área da casa ou confira o KML.')
        avisos = ['A casa só coube relaxando as regras (folga das divisas / APP). Conferir a implantação.']
    else:
        avisos = []
    cands.sort(key=lambda t: -t[0])
    return cands[0][1], cands[0][2], avisos


def _grade(P, passo):
    xs = [p[0] for p in P]; ys = [p[1] for p in P]
    y = min(ys) + passo / 2
    while y < max(ys):
        x = min(xs) + passo / 2
        while x < max(xs):
            if dentro(P, x, y):
                yield (x, y)
            x += passo
        y += passo


def implantar(ctx, lote, casa, cli, infra, fixo=None, outros=()):
    """devolve o dict do lote para a maquete (formato lots_key) + avisos."""
    c, F, avisos = implantar_casa(ctx, lote, casa, fixo, outros)
    o, r, b = _frame(c, F, casa)
    H = _h2w(o, r, b)
    D = casa['D']; L = casa['L']
    u0e, w0e, u1e, w1e = casa['extent']

    def ok(p, folga=3.0):
        return dentro(lote, *p) and dist_borda(lote, p) >= folga and not ctx.em_app(p)

    def rect_ok(rc, folga=3.0):
        return all(ok(H(u, w), folga) for (u, w) in _rect_pts(rc, 2))

    # piso: entrada no nível do chão do lado de cima (fundo), pilares do lado da vista
    fundo = [ctx.h(*H(u, D)) for u in [casa['volumes'][0][0] + i * (L - casa['volumes'][0][0]) / 6 for i in range(7)]]
    floor = max(fundo) + 0.3

    # itens do sítio: tenta a posição padrão; se não couber, procura deslocando ao longo da casa
    site = {}
    for k in ('horta', 'galinheiro', 'raizes'):
        rc = casa['site'].get(k)
        if not rc:
            site[k] = None
            continue
        achou = None
        alt = [rc]
        if rc[1] < 0:      # também tenta atrás da casa (lado alto), além da frente
            alt.append((rc[0], D + 20, rc[2], D + 20 + (rc[3] - rc[1])))
        for base in alt:
            for du in (0, -8, 8, -16, 16, -24, 24, -(base[0] + base[2]) / 2 + L / 2):
                for dw in (0, -6, 6, 12):
                    t = (base[0] + du, base[1] + dw, base[2] + du, base[3] + dw)
                    if rect_ok(t) and not (site.get('horta') and _sobrepoe(t, site['horta'], 3)):
                        achou = t; break
                if achou:
                    break
            if achou:
                break
        site[k] = achou
        if not achou and k != 'raizes':
            avisos.append(f'{k} não coube no lote e ficou de fora da maquete.')
    site['extra'] = None
    fire = casa['site'].get('fire')
    if fire and not ok(H(*fire)):
        fire = None
    if not fire:
        fire = (L * .5, -10)        # a maquete sempre tem a fogueira como referência de cena; se não pedida, fica pequena

    # água
    agua = infra.get('agua', 'poco')
    site['agua'] = agua
    if agua == 'poco':
        site['poco'] = list(H(-6, D + 6))

    # garagem com telhado solar (retângulo alinhado ao norte, 13 × 7 m)
    solar = None
    if cli.get('garagem_solar', True):
        for (u, w) in ((-9, D + 12), (L * .3, D + 14), (L + 10, D + 6), (-12, D / 2), (L * .7, D + 16), (L / 2, D + 22)):
            cxy = H(u, w)
            S = [(cxy[0] - 6.5, cxy[1] - 3.5), (cxy[0] + 6.5, cxy[1] - 3.5), (cxy[0] + 6.5, cxy[1] + 3.5), (cxy[0] - 6.5, cxy[1] + 3.5)]
            if all(ok(p, 3) for p in S) and all(math.dist(p, c) > 14 for p in S):
                solar = S; break
        if not solar:
            avisos.append('Garagem solar não coube atrás da casa e ficou de fora.')
    destino = (sum(p[0] for p in solar) / 4, sum(p[1] for p in solar) / 4) if solar else H(casa['entry'][0], D + 6)

    # caminho: da estrada até a garagem, contornando a ponta da casa
    if ctx.estradas:
        melhor = None
        for E in ctx.estradas:
            q = ponto_mais_proximo(destino, E)
            d = math.dist(q, destino)
            if melhor is None or d < melhor[0]:
                melhor = (d, q)
        p0 = melhor[1]
    else:
        p0 = None
    if p0 is None or not _perto_lote(lote, p0):
        # sem estrada mapeada: entra pelo ponto da divisa mais perto do destino
        best = None
        n = len(lote)
        for i in range(n):
            q = ponto_mais_proximo(destino, [lote[i], lote[(i + 1) % n]])
            d = math.dist(q, destino)
            if best is None or d < best[0]:
                best = (d, q)
        p0 = best[1]
        avisos.append('Estrada não encontrada no OpenStreetMap perto do lote: o acesso foi desenhado pela divisa mais próxima da casa. Se estiver errado, desenhe a estrada no Google Earth e mande o KML (ver checklist).')
    dirx, diry = destino[0] - p0[0], destino[1] - p0[1]
    dl = math.hypot(dirx, diry) or 1
    p1 = (p0[0] + dirx / dl * 10, p0[1] + diry / dl * 10)
    pts = [p0, p1]
    # se a linha reta passa pela casa (ou pelo deck), desvia pela ponta mais próxima
    meio = [(p1[0] + (destino[0] - p1[0]) * t / 10, p1[1] + (destino[1] - p1[1]) * t / 10) for t in range(11)]
    bate = any(_na_casa(H, casa, p, 5) for p in meio)
    if bate:
        pontas = [H(u0e - 7, w0e - 2), H(u0e - 7, D + 4), H(u1e + 7, w0e - 2), H(u1e + 7, D + 4)]
        lado = min(((pontas[0], pontas[1]), (pontas[2], pontas[3])), key=lambda pp: math.dist(p1, pp[0]) + math.dist(pp[1], destino))
        for q in lado:
            if ok(q, 2):
                pts.append(q)
    pts.append(destino)
    path = densificar(pts, 12)
    if len(path) < 5:
        path = densificar(pts, 4)
    path_len = sum(math.dist(path[i], path[i + 1]) for i in range(len(path) - 1))

    # pomar: frutíferas em leque à frente da casa, em área aberta
    spots = []
    if cli.get('pomar', True):
        tipos = ['subtropical', 'temperada', 'nativa']
        for w in (-20, -27, -34, -41, -48):
            for i in range(-2, int((L + 4) / 7) + 3):
                u = i * 7 + (3.5 if w % 2 else 0)
                p = H(u, w)
                if len(spots) >= 13:
                    break
                if ok(p, 4) and ctx.mata(*p) < .45 and not _em_rect(H, site, p) and dist_linha(p, path) > 5:
                    spots.append([round(p[0], 2), round(p[1], 2), tipos[len(spots) % 3]])

    # cabanas Airbnb: longe da casa, em área aberta, afastadas entre si
    n = int(cli.get('cabanas_airbnb', 0) or 0)
    cab = []
    if n:
        cands = []
        for p in _grade(lote, 7):
            if not ok(p, 9):
                continue
            dc = math.dist(p, c)
            if dc < 50 or dist_linha(p, path) < 10:
                continue
            if solar and math.dist(p, destino) < 25:
                continue
            if any(math.dist(p, (s[0], s[1])) < 9 for s in spots):
                continue
            _, decl = ctx.declive(p, 8)
            if decl > .35:
                continue
            s = 1.2 * (1 - ctx.mata(*p)) - abs(dc - 90) / 120 - decl
            cands.append((s, p))
        cands.sort(key=lambda t: -t[0])
        for s, p in cands:
            if all(math.dist(p, q) >= 30 for q in cab):
                cab.append(p)
            if len(cab) >= n:
                break
        if len(cab) < n:
            avisos.append(f'Couberam {len(cab)} de {n} cabanas Airbnb fora da APP, longe da casa e em terreno aberto.')
    site['airbnb'] = [[round(p[0], 2), round(p[1], 2)] for p in cab]

    return dict(
        F=round(F, 1), origin=[round(o[0], 3), round(o[1], 3)], r=[round(r[0], 6), round(r[1], 6)], b=[round(b[0], 6), round(b[1], 6)],
        floor=round(floor, 2), uc=casa['uc'], volumes=casa['volumes'], spec=casa['spec'], glass=casa['glass'], deck=casa['deck'],
        gourmet=casa['gourmet'], tub=casa['tub'], sauna=casa['sauna'], fire=list(fire), beiral=casa['beiral'], entry=casa['entry'],
        chimney=casa['chimney'], site=site, solar=[[round(p[0], 2), round(p[1], 2)] for p in solar] if solar else None,
        path=[[round(p[0], 2), round(p[1], 2)] for p in path], spots=spots, house_center=[round(c[0], 2), round(c[1], 2)],
        path_len=round(path_len), perimetro=round(perimetro(lote)), area_lote=round(area(lote)),
    ), avisos


def _sobrepoe(a, b, folga=0):
    return not (a[2] + folga < b[0] or b[2] + folga < a[0] or a[3] + folga < b[1] or b[3] + folga < a[1])


def _perto_lote(lote, p, d=60):
    return dentro(lote, *p) or dist_borda(lote, p) < d


def _na_casa(H, casa, p, folga):
    """p (mundo) está dentro da pegada da casa + folga? converte p para o frame da casa."""
    o = H(0, 0); ru = H(1, 0); bw = H(0, 1)
    r = (ru[0] - o[0], ru[1] - o[1]); b = (bw[0] - o[0], bw[1] - o[1])
    dx, dy = p[0] - o[0], p[1] - o[1]
    u = dx * r[0] + dy * r[1]; w = dx * b[0] + dy * b[1]
    u0, w0, u1, w1 = casa['extent']
    return u0 - folga < u < u1 + folga and w0 - folga < w < w1 + folga


def _em_rect(H, site, p):
    o = H(0, 0); ru = H(1, 0); bw = H(0, 1)
    r = (ru[0] - o[0], ru[1] - o[1]); b = (bw[0] - o[0], bw[1] - o[1])
    dx, dy = p[0] - o[0], p[1] - o[1]
    u = dx * r[0] + dy * r[1]; w = dx * b[0] + dy * b[1]
    for k in ('horta', 'galinheiro', 'raizes'):
        rc = site.get(k)
        if rc and rc[0] - 4 < u < rc[2] + 4 and rc[1] - 4 < w < rc[3] + 4:
            return True
    return False
