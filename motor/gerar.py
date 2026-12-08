"""Gera a maquete 3D de um terreno a partir da ficha.

    python3 motor/gerar.py terrenos/<pasta-do-terreno>

Lê  terrenos/<pasta>/ficha.json (+ os KML que ela cita)
Grava dist/<pasta>/index.html, dist/<pasta>/assets/ e dist/<pasta>/relatorio.md

Precisa de internet só na primeira vez (relevo, satélite e OpenStreetMap ficam em cache em
terrenos/<pasta>/.cache/). Dependência: Pillow (pip install pillow).
"""
import json
import math
import os
import shutil
import sys

from PIL import Image, ImageFilter

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)

import casa as casa_mod            # noqa: E402
import custos as custos_mod        # noqa: E402
import fontes                      # noqa: E402
from geo import (Proj, area, centroide, densificar, dist_linha, ler_kml, perimetro, recortar_linha, r2)   # noqa: E402
from implantacao import Ctx, implantar   # noqa: E402

RAIZ = os.path.normpath(os.path.join(AQUI, '..'))
DIRS = ['norte', 'nordeste', 'leste', 'sudeste', 'sul', 'sudoeste', 'oeste', 'noroeste']
DIRS_CURTO = ['N', 'NE', 'L', 'SE', 'S', 'SO', 'O', 'NO']


def dir_nome(az):
    return DIRS[int(round(az / 45)) % 8]


def milhar(v):
    return f'{round(v):,}'.replace(',', '.')


def dec(v, n=1):
    return f'{v:.{n}f}'.replace('.', ',')


def erro(msg):
    raise SystemExit('ERRO: ' + msg)


def ler_ficha(pasta):
    f = os.path.join(pasta, 'ficha.json')
    if not os.path.exists(f):
        erro(f'não achei {f}. Copie terrenos/_modelo/ficha.json para a pasta do terreno e preencha.')
    with open(f, encoding='utf-8') as h:
        ficha = json.load(h)
    if not ficha.get('lotes'):
        erro('a ficha não tem nenhum lote em "lotes".')
    if 'cliente' not in ficha:
        erro('a ficha não tem o bloco "cliente" (perfil da casa).')
    return ficha


def sol_nascer_por(lat):
    """azimute do nascer e do pôr do sol no solstício de verão (21/dez)."""
    dec = math.radians(-23.44)
    c = max(-1, min(1, math.sin(dec) / math.cos(math.radians(lat))))
    A = math.degrees(math.acos(c))
    return A, 360 - A


def main(pasta):
    pasta = os.path.abspath(pasta)
    slug = os.path.basename(pasta.rstrip('/'))
    ficha = ler_ficha(pasta)
    cache = os.path.join(pasta, '.cache')
    avisos_gerais = []

    # ---------------------------------------------------------------- lotes (KML)
    lotes_ll = []
    for lt in ficha['lotes']:
        kml = os.path.join(pasta, lt['kml'])
        if not os.path.exists(kml):
            erro(f'KML não encontrado: {kml}')
        k = ler_kml(kml)
        if not k['poligonos']:
            erro(f'{lt["kml"]} não tem polígono. O lote precisa ser desenhado como POLÍGONO no Google Earth (não linha nem ponto).')
        nome_poly = lt.get('poligono')
        if nome_poly:
            pol = next((P for n, P in k['poligonos'] if n == nome_poly), None)
            if not pol:
                erro(f'polígono "{nome_poly}" não existe em {lt["kml"]}')
        else:
            pol = max(k['poligonos'], key=lambda t: len(t[1]))[1]
        lotes_ll.append(pol)
    todos = [p for P in lotes_ll for p in P]
    lon0 = (min(p[0] for p in todos) + max(p[0] for p in todos)) / 2
    lat0 = (min(p[1] for p in todos) + max(p[1] for p in todos)) / 2
    pj = Proj(lon0, lat0)
    lotes = [[pj.xy(*p) for p in P] for P in lotes_ll]
    ids = [str(lt['id']) for lt in ficha['lotes']]
    if len(set(ids)) != len(ids):
        erro('dois lotes com o mesmo "id" na ficha.')

    # linhas e pontos extras (estrada / rio / nascente desenhados no Google Earth)
    rios_x, estradas_x, nascentes, umidos = [], [], [], []
    for ex in ficha.get('extras_kml', []):
        k = ler_kml(os.path.join(pasta, ex))
        for nome, P in k['linhas']:
            n = nome.lower()
            if any(t in n for t in ('efêmer', 'efemer', 'drenagem')):
                continue     # só corre com chuva: não é APP e não é estrada
            if any(t in n for t in ('encharc', 'brejo', 'úmid', 'umid', 'alagad')):
                umidos.append([pj.xy(*p) for p in P])     # faixa encharcada sem APP: só folga técnica
                continue
            alvo = rios_x if any(t in n for t in ('rio', 'córrego', 'corrego', 'riacho', 'ribeirão', 'ribeirao', 'arroio', 'sanga', 'água', 'agua')) else estradas_x
            alvo.append([pj.xy(*p) for p in P])
        for nome, p in k['pontos']:
            if 'nascente' in nome.lower() or 'olho' in nome.lower():
                nascentes.append(pj.xy(*p))

    # ---------------------------------------------------------------- janela do terreno
    xs = [p[0] for P in lotes for p in P]; ys = [p[1] for P in lotes for p in P]
    M = 170
    X0, X1 = min(min(xs) - M, -260), max(max(xs) + M, 260)
    Y0, Y1 = min(min(ys) - M, -260), max(max(ys) + M, 260)
    step = max(4.0, math.sqrt((X1 - X0) * (Y1 - Y0) / 30000))
    step = round(step, 1)
    nx = int((X1 - X0) / step) + 1; ny = int((Y1 - Y0) / step) + 1
    r0 = min(-X0, X1, -Y0, Y1) - 15
    print(f'· janela {X1 - X0:.0f} × {Y1 - Y0:.0f} m, passo {step} m ({nx}×{ny})')

    # ---------------------------------------------------------------- relevo
    llA = pj.ll(X0 - 60, Y0 - 60); llB = pj.ll(X1 + 60, Y1 + 60)
    print('· baixando relevo…')
    rel_perto = fontes.Relevo(cache, 14, llA[0], llA[1], llB[0], llB[1])
    RMAX = 3700
    llC = pj.ll(-RMAX - 300, -RMAX - 300); llD = pj.ll(RMAX + 300, RMAX + 300)
    rel_longe = fontes.Relevo(cache, 12, llC[0], llC[1], llD[0], llD[1])

    def h(x, y):
        lon, lat = pj.ll(x, y)
        if X0 - 50 <= x <= X1 + 50 and Y0 - 50 <= y <= Y1 + 50:
            return rel_perto.alt(lon, lat)
        return rel_longe.alt(lon, lat)

    base = round(h(0, 0))

    # ---------------------------------------------------------------- satélite (máscara de mata)
    sat_v = str(ficha.get('satelite', fontes.SATELITE_PADRAO))
    if sat_v not in fontes.SATELITES:
        erro(f'"satelite" deve ser um de: {", ".join(fontes.SATELITES)}')
    if sat_v == '2023':
        avisos_gerais.append('Satélite 2023 (CC BY-NC-SA): só para testes, sem uso comercial. Para usar em venda, ponha "satelite": "2016" na ficha e gere de novo.')
    print(f'· baixando satélite {sat_v}…')
    sat_img, sat_meta = fontes.satelite(cache, 15, llA[0], llA[1], llB[0], llB[1], sat_v)
    sat_img = sat_img.filter(ImageFilter.GaussianBlur(1.0))
    sat_px = sat_img.load()

    def brilho(x, y):
        lon, lat = pj.ll(x, y)
        px, py = fontes.lonlat_px(lon, lat, sat_meta['z'])
        u, v = int(px - sat_meta['tx0'] * 256), int(py - sat_meta['ty0'] * 256)
        if not (0 <= u < sat_img.width and 0 <= v < sat_img.height):
            return 255
        r, g, b = sat_px[u, v]
        return (r + g + b) / 3

    # calibração: o limiar de "mata" é ajustado para bater com a área útil informada pelo corretor
    limiar = float(ficha.get('mata_limiar', fontes.SATELITES[sat_v]['limiar']))
    amostras, alvo_aberto = [], 0.0
    for P, lt in zip(lotes, ficha['lotes']):
        if lt.get('area_util_m2'):
            xs_ = [p[0] for p in P]; ys_ = [p[1] for p in P]
            yy = min(ys_)
            from geo import dentro
            while yy < max(ys_):
                xx = min(xs_)
                while xx < max(xs_):
                    if dentro(P, xx, yy):
                        amostras.append(brilho(xx, yy))
                    xx += 3
                yy += 3
            alvo_aberto += lt['area_util_m2']
    if amostras and 'mata_limiar' not in ficha:
        area_amostrada = len(amostras) * 9
        frac_mata = max(0.0, min(1.0, 1 - alvo_aberto / area_amostrada))
        s = sorted(amostras)
        t = s[min(len(s) - 1, int(frac_mata * len(s)))] if frac_mata > 0 else s[0] - 6
        lp = fontes.SATELITES[sat_v]['limiar']
        if abs(t - lp) > 25:
            avisos_gerais.append(f'A área útil informada não bate bem com o satélite (limiar calculado {t:.0f}, padrão {lp}). Usei o padrão; confira a mata na maquete.')
        else:
            limiar = t
    print(f'· limiar de mata no satélite: {limiar:.0f}')

    def mata(x, y):
        return max(0.0, min(1.0, (limiar + 5 - brilho(x, y)) / 10))

    # ---------------------------------------------------------------- OpenStreetMap
    print('· buscando estradas e rios no OpenStreetMap…')
    o = fontes.osm(cache, llA[0], llA[1], llB[0], llB[1])
    if not o['ok']:
        avisos_gerais.append('OpenStreetMap fora do ar: a maquete saiu sem estradas e rios do mapa. Rode de novo mais tarde para incluir.')
    estradas, rios = [], []
    for P in o['estradas']:
        estradas += recortar_linha([pj.xy(*p) for p in P], X0, Y0, X1, Y1)
    for P in o['rios']:
        rios += recortar_linha([pj.xy(*p) for p in P], X0, Y0, X1, Y1)
    estradas += estradas_x; rios += rios_x
    if not rios and not nascentes:
        avisos_gerais.append('Nenhum rio/córrego no OpenStreetMap nem na ficha. Se houver água no lote, desenhe no Google Earth (APP de 30 m depende disso).')

    app_m = float(ficha.get('app_m', 30))
    ctx = Ctx(h, mata, rios, estradas, app_m, nascentes, umidos=umidos, folga_umido=float(ficha.get('folga_umido_m', 10)))

    # ---------------------------------------------------------------- implantação por lote
    nascer, por = sol_nascer_por(lat0)
    lots_key, relat, outros = {}, [], []
    for P, lt, lid in zip(lotes, ficha['lotes'], ids):
        cli = {**ficha['cliente'], **(lt.get('cliente') or {})}
        infra = {**ficha.get('infra', {}), **(lt.get('infra') or {})}
        cs = casa_mod.montar(cli)
        fixo = None
        if lt.get('casa_local'):
            cl = lt['casa_local']
            fixo = (pj.xy(cl['lon'], cl['lat']), cl.get('frente_graus'))
        print(f'· lote {lid}: implantando {cs["estilo_nome"]} de {cs["area_fechada"]:.0f} m²…')
        imp, av = implantar(ctx, P, cs, cli, infra, fixo, outros)
        outros.append(tuple(imp['house_center']))
        cst = custos_mod.calcular(cs, imp, ficha, lt)

        # horizonte visto da casa
        hc = imp['house_center']; h0 = h(*hc) + 2
        hor = []
        for az in range(0, 360, 2):
            best = -5.0
            sa, ca = math.sin(math.radians(az)), math.cos(math.radians(az))
            for rr in list(range(20, 240, 10)) + list(range(250, 3600, 50)):
                best = max(best, math.degrees(math.atan2(h(hc[0] + rr * sa, hc[1] + rr * ca) - h0, rr)))
            hor.append(round(best, 2))
        imax = max(range(180), key=lambda i: hor[i])
        horiz = dict(az=imax * 2, elev=hor[imax])

        F = imp['F']; dF = dir_nome(F)
        nome = cli.get('nome_casa') or (f'Casa do lote {lid}' if len(ids) > 1 else 'A casa no terreno')
        n_cab = len(imp['site']['airbnb'])
        hor_por = max(hor[int(((por + d) % 360) // 2)] for d in (-6, 0, 6))
        hor_nas = max(hor[int(((nascer + d) % 360) // 2)] for d in (-6, 0, 6))
        frente_nasc = abs(((F - nascer + 540) % 360) - 180) < 60
        cap = dict(
            aerea=f'{nome}: a casa na parte aberta e mais alta do lote, de frente para o {dF}, com o sítio em volta.',
            gramado='A fachada da frente, o deck elevado e o gramado, vistos de baixo.',
            chegada=f'O carro entra pela estrada e percorre ~{imp["path_len"]} m até a garagem, sem passar pela frente da casa.',
            deck=f'A vista de quem está no deck, na frente da sala, olhando para o {dF}.',
            spa='Hidromassagem embutida no deck' + (', sauna em barril' if imp['sauna'] else '') + ' e a fogueira de pedra no gramado.',
            sitio=', '.join(x for x in (f'{len(imp["spots"])} frutíferas à frente do deck' if imp['spots'] else '',
                                        'a horta junto da cozinha' if imp['site']['horta'] else '',
                                        'o galinheiro' if imp['site']['galinheiro'] else '') if x).capitalize() + '.',
            cabanas=f'{n_cab} cabana{"s" if n_cab > 1 else ""} A-frame para Airbnb, afastada{"s" if n_cab > 1 else ""} da casa principal.',
            horizonte=(f'O relevo mais alto do entorno fica a {dir_nome(horiz["az"])}, {horiz["elev"]:.0f}° acima do horizonte.'
                       if horiz['elev'] > 2 else f'Horizonte aberto em volta: o ponto mais alto, a {dir_nome(horiz["az"])}, mal passa de {max(horiz["elev"], 0):.0f}°.'),
            horas={
                6: ['Amanhecer', ('O sol nasce de frente para o deck' if frente_nasc else f'O sol nasce a {dir_nome(nascer)}')
                    + (', depois de passar o morro.' if hor_nas > 3 else ', direto no horizonte.')],
                12: ['Meio-dia', 'Sol alto: o deck e os beirais fazem sombra; a madeira esquenta a casa.'],
                18: ['Fim de tarde', 'O sol já passou para trás do relevo a oeste; o terreno ainda brilha à frente da casa.' if hor_por > 3
                     else f'O sol se põe a {dir_nome(por)}, visível do lote, e doura a fachada.'],
                21.5: ['Noite', 'Casa acesa' + (', spa iluminado' if imp['tub'] else '') + ', fogueira e balizadores no caminho.'],
            })
        extras = [x for x, c in (('hidromassagem', imp['tub']), ('sauna', imp['sauna']), ('varanda gourmet', imp['gourmet']),
                                 ('lareira', imp['chimney']), ('garagem com telhado solar', imp['solar']), ('horta', imp['site']['horta']),
                                 (f'pomar ({len(imp["spots"])} pés)', imp['spots']), ('galinheiro', imp['site']['galinheiro']),
                                 (f'{n_cab} cabana{"s" if n_cab > 1 else ""} Airbnb', n_cab)) if c]
        info = dict(estilo=cs['estilo_nome'], area_casa=round(cs['area_fechada']), suites=cs['suites'], area_deck=round(cs['area_deck']),
                    extras=extras, area_lote=imp['area_lote'], area_util=lt.get('area_util_m2'), perimetro=imp['perimetro'],
                    frente=f'{dF} ({F:.0f}°)')
        imp.update(nome=nome, floor=round(imp['floor'] - base, 2), horizon=hor, horizonte=horiz, cap=cap, info=info, custos=cst)
        lots_key[lid] = imp
        relat.append((lid, nome, cs, imp, cst, av, horiz, hor_por))

    # ---------------------------------------------------------------- grade, anel distante, satélite distante
    print('· montando a grade do relevo…')
    gh = [round(h(X0 + i * step, Y0 + j * step) - base, 2) for j in range(ny) for i in range(nx)]
    # faixa encharcada: pré-calculada na grade (a página fica leve) — umidade 0..1 para colorir o solo,
    # e pouca mata em cima (pasto úmido com arbustos esparsos; o capim de brejo é desenhado pela maquete)
    gw = []
    def mata_grade(x, y):
        m = mata(x, y)
        d = min((dist_linha((x, y), U) for U in umidos), default=1e9)
        gw.append(round(max(0.0, min(1.0, (11 - d) / 9.5)), 2))
        return round(min(m, .25) if d < 7 else m, 2)
    gf = [mata_grade(X0 + i * step, Y0 + j * step) for j in range(ny) for i in range(nx)]
    RR = [r0 + 20, 350, 500, 700, 900, 1200, 1600, 2100, 2800, 3600]
    RR = sorted(set([RR[0]] + [r for r in RR[1:] if r > RR[0] + 40]))
    E = []
    for ai in range(36):
        az = math.radians(ai * 10)
        for r in RR:
            vals = [h(r * math.sin(az + d), r * math.cos(az + d)) for d in (-.03, 0, .03)]
            E.append(round(sum(vals) / 3 - base, 1))
    print('· baixando satélite do entorno…')
    far_img, far_meta = fontes.satelite(cache, 14, llC[0], llC[1], llD[0], llD[1], sat_v)

    # ---------------------------------------------------------------- dados da maquete
    lat_c, lon_c = lat0, lon0
    meta = dict(lat=round(lat_c, 6), lon=round(lon_c, 6), placa=ficha.get('placa', ficha.get('titulo', 'BEM-VINDOS')).upper(),
                regiao=ficha.get('regiao', ''), app=app_m, mata_limiar=round(limiar, 1), araucaria=bool(ficha.get('araucarias', True)),
                utc=float(ficha.get('fuso_utc', -3)), obs=ficha.get('observacoes_cliente', ''), mostrarLote=len(ids) > 1,
                credito_sat=fontes.SATELITES[sat_v]['credito'],
                estudo=os.path.basename(ficha['estudo_html']) if ficha.get('estudo_html') else None)
    D = dict(meta=meta, base=base, grid=dict(x0=round(X0, 2), y0=round(Y0, 2), step=step, nx=nx, ny=ny, h=gh, forest=gf, wet=gw if umidos else None),
             ring=dict(c=[0, 0], R=RR, AZ=10, E=E, r0=round(r0)), sat=dict(lon0=lon0, lat0=lat0, k=pj.k, far=far_meta),
             lots={i: [r2(p) for p in P] for i, P in zip(ids, lotes)}, lotIds=ids,
             streams=[[r2(p) for p in densificar(S, 6)] for S in rios], wet=[[r2(p) for p in densificar(U, 6)] for U in umidos], roads=[[r2(p) for p in S] for S in estradas],
             lots_key=lots_key)

    # ---------------------------------------------------------------- saída
    saida = os.path.join(RAIZ, 'dist', slug)
    if os.path.isdir(saida):
        shutil.rmtree(saida)
    os.makedirs(os.path.join(saida, 'assets', 'm'))
    for f in os.listdir(os.path.join(RAIZ, 'assets')):
        if f.endswith('.webp'):
            shutil.copy2(os.path.join(RAIZ, 'assets', f), os.path.join(saida, 'assets', f))
    for f in os.listdir(os.path.join(RAIZ, 'assets', 'm')):
        shutil.copy2(os.path.join(RAIZ, 'assets', 'm', f), os.path.join(saida, 'assets', 'm', f))
    far_img.save(os.path.join(saida, 'assets', 'sat_far.webp'), 'WEBP', quality=78, method=6)

    titulo = ficha.get('titulo') or f'Terreno {slug}'
    regiao = ficha.get('regiao', '')
    with open(os.path.join(AQUI, 'template', 'maquete.html'), encoding='utf-8') as fh:
        tpl = fh.read()
    desc = f'Maquete 3D interativa: {titulo}' + (f', {regiao}' if regiao else '') + '. Relevo real, sol em cada hora do dia e custos médios.'
    esc = lambda s: s.replace('&', '&amp;').replace('<', '&lt;').replace('"', '&quot;')
    html = (tpl.replace('__TITULO__', esc(f'{titulo} · Maquete 3D')).replace('__DESCRICAO__', esc(desc))
            .replace('__TITULO_CURTO__', esc(titulo)).replace('__EYEBROW__', esc('Maquete 3D' + (f' · {regiao}' if regiao else '')))
            .replace('__ARIA__', esc(f'Maquete 3D da casa no terreno {titulo}'))
            .replace('__DATA__', json.dumps(D, ensure_ascii=False, separators=(',', ':'))))
    with open(os.path.join(saida, 'index.html'), 'w', encoding='utf-8') as fh:
        fh.write(html)
    if ficha.get('estudo_html'):
        shutil.copy2(os.path.join(pasta, ficha['estudo_html']), os.path.join(saida, os.path.basename(ficha['estudo_html'])))

    # relatório para o corretor
    def mil(v):
        return f'R$ {v / 1000:.2f} mi'.replace('.', ',') if v >= 1000 else f'R$ {v:.0f} mil'
    L_ = [f'# {titulo} — relatório da maquete', '', f'Região: {regiao or "—"}  ', f'Gerado a partir de `terrenos/{slug}/ficha.json`.', '']
    if avisos_gerais:
        L_ += ['## ⚠️ Avisos gerais', ''] + [f'- {a}' for a in avisos_gerais] + ['']
    for lid, nome, cs, imp, cst, av, horiz, hor_por in relat:
        L_ += [f'## Lote {lid} — {nome}', '',
               f'- Lote: {milhar(imp["area_lote"])} m² (KML), perímetro {imp["perimetro"]} m',
               f'- Casa: {cs["estilo_nome"]}, {cs["area_fechada"]:.0f} m² fechados, {cs["suites"]} suíte{"s" if cs["suites"] > 1 else ""}, deck {cs["area_deck"]:.0f} m²',
               f'- Frente da casa voltada para {dir_nome(imp["F"])} ({imp["F"]:.0f}°); acesso de ~{imp["path_len"]} m',
               f'- Cabanas Airbnb implantadas: {len(imp["site"]["airbnb"])}',
               f'- Relevo mais alto em volta: {dir_nome(horiz["az"])}, {dec(horiz["elev"])}° · pôr do sol (21/dez) ' + ('escondido pelo relevo' if hor_por > 3 else 'visível'),
               '']
        if av:
            L_ += ['**Conferir:**', ''] + [f'- {a}' for a in av] + ['']
        L_ += ['| Item | Padrão bom | Padrão alto |', '|---|---:|---:|']
        L_ += [f'| {n} | {mil(lo)} | {mil(hi)} |' for n, d, lo, hi in cst['linhas']]
        L_ += [f'| **Construção e infraestrutura** | **{mil(cst["obra"][0])}** | **{mil(cst["obra"][1])}** |']
        if 'cabanas' in cst:
            c = cst['cabanas']
            L_ += [f'| {c["n"]} cabana(s) Airbnb | {mil(c["investimento"][0])} | {mil(c["investimento"][1])} |']
        if 'terreno' in cst:
            t = cst['terreno']
            L_ += [f'| Terreno + taxas de compra | {mil(t["preco"] + t["taxas"])} | {mil(t["preco"] + t["taxas"])} |']
        L_ += [f'| **Total** | **{mil(cst["total"][0])}** | **{mil(cst["total"][1])}** |', '']
        if 'cabanas' in cst:
            c = cst['cabanas']
            L_ += [f'Cabanas: diária média R$ {milhar(c["diaria"])}, ocupação ~{c["ocupacao"]}%, bruto R$ {milhar(c["bruto_mes"])}/mês, líquido antes do IR R$ {milhar(c["liquido_mes"])}/mês'
                   + (f', retorno em {dec(c["retorno_anos"][0])}–{dec(c["retorno_anos"][1])} anos.' if c['retorno_anos'] else '.'), '']
    tam = sum(os.path.getsize(os.path.join(dp, f)) for dp, _, fs in os.walk(saida) for f in fs)
    L_ += ['## Arquivos', '', f'- Página: `dist/{slug}/index.html` (+ `assets/`), {tam / 1e6:.1f} MB no total',
           '- No celular a página baixa só a versão leve (`assets/m/`), cerca de metade do peso.', '']
    with open(os.path.join(saida, 'relatorio.md'), 'w', encoding='utf-8') as fh:
        fh.write('\n'.join(L_))
    print('\n'.join(L_))
    print(f'\nOK → dist/{slug}/index.html')


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    main(sys.argv[1])
