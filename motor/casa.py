"""Perfil do cliente -> geometria da casa, no frame local da casa.

Frame da casa (metros):
  u = ao longo do comprimento da casa (0 = ponta das suítes)
  w = profundidade; w = 0 é a fachada da FRENTE (lado da vista), w > 0 vai para o fundo,
      w < 0 fica à frente da casa (deck, gramado, pomar).
Retângulos são (u0, w0, u1, w1).

Estilos (ver docs/estilos.md):
  celeiro        barra única, telhado de duas águas + empena de vidro cruzada na sala, varanda com beiral
  contemporanea  ala das suítes em duas águas + hall de vidro de laje plana + sala com empena de vidro
  moderna        volumes deslocados, todos de laje plana, panos de vidro inteiros
  chale          barra única com telhado bem inclinado (serra / frio)
  cabana         compacta (até ~120 m²), uma empena de vidro voltada para a vista
"""

ESTILOS = {
    'celeiro': 'casa-celeiro de madeira e vidro',
    'contemporanea': 'casa contemporânea de madeira, vidro e telhado metálico',
    'moderna': 'casa moderna de lajes planas e grandes panos de vidro',
    'chale': 'chalé de serra com telhado bem inclinado',
    'cabana': 'cabana compacta com empena de vidro',
}


def _area(rects):
    return sum((r[2] - r[0]) * (r[3] - r[1]) for r in rects)


def montar(cli):
    """cli: dict do perfil (ver terrenos/_modelo/ficha.json). Devolve dict com a geometria e as áreas."""
    estilo = cli.get('estilo', 'celeiro')
    if estilo not in ESTILOS:
        raise SystemExit(f'estilo desconhecido: {estilo!r}. Use um de: {", ".join(ESTILOS)}')
    A = float(cli.get('area_casa_m2', 200))
    S = max(1, int(cli.get('suites', 3)))
    spa = bool(cli.get('spa', True))
    sauna = bool(cli.get('sauna', spa))
    gourmet = bool(cli.get('gourmet', True))
    lareira = bool(cli.get('lareira', True))

    if estilo == 'cabana':
        A = min(A, 140)
    D = 9.0 if A >= 180 else 8.0 if A >= 110 else 7.0
    Lb = 6.4 + 3.8 * (S - 1)                    # ala das suítes (master + demais)
    Ls = max(9.0, A / D - Lb)                   # social (estar, jantar, cozinha, hall)
    out = dict(estilo=estilo, estilo_nome=ESTILOS[estilo], suites=S, beiral=None, chimney=None)

    if estilo in ('celeiro', 'chale'):
        L = Lb + Ls
        pitch = 40 if estilo == 'celeiro' else 55
        out['volumes'] = [(0, 0, L, D)]
        spec = [dict(v=[0, 0, L, D], roof='u', eave=3.0 if estilo == 'celeiro' else 2.7, pitch=pitch)]
        if estilo == 'celeiro':
            spec.append(dict(v=[Lb + 2, -0.01, L, D], roof='w', eave=3.3, pitch=45, glassGable=True, cross=True))
            out['beiral'] = [0, -2.5, Lb + 2]
            out['chimney'] = [Lb + 3.4, 3.2] if lareira else None
        else:
            out['chimney'] = [Lb + 2.4, 3.2] if lareira else None
        out['spec'] = spec
        out['glass'] = [((0.3, 0), (L, 0)), ((Lb, D), (Lb + 2, D)), ((L, 0), (L, 3))]
        out['entry'] = (Lb + 1, D)
        decks = [(0, -4.5, L + (6 if gourmet else 0), 0)]
        out['gourmet'] = (L, 0, L + 6, 7) if gourmet else None
        if spa:
            decks.append((-6, -4.5, 0, 2))
            out['tub'] = (-5.4, -3.9, -2.8, -1.3)
            out['sauna'] = (-6, -0.4, -3.6, 2) if sauna else None
        else:
            out['tub'] = None; out['sauna'] = None
        out['deck'] = decks
        Lmax = L + (6 if gourmet else 0)
        umin = -6 if spa else 0
    elif estilo in ('contemporanea', 'moderna'):
        H = 3.5                                     # hall de vidro
        Lsoc = max(9.0, Ls - H)
        a, b, c = Lb, Lb + H, Lb + H + Lsoc
        out['volumes'] = [(0, 0, a, D - 1), (a, 0, b, D - 1), (b, -1.5, c, D - 1.5)]
        if estilo == 'contemporanea':
            out['spec'] = [dict(v=[0, 0, a, D - 1], roof='u', eave=2.9, pitch=45), dict(v=[a, 0, b, D - 1], roof='flat', eave=3.0),
                           dict(v=[b, -1.5, c, D - 1.5], roof='w', eave=3.2, pitch=45, glassGable=True)]
            out['chimney'] = [b + 1.4, 3.2] if lareira else None
        else:
            out['spec'] = [dict(v=[0, 0, a, D - 1], roof='flat', eave=3.0), dict(v=[a, 0, b, D - 1], roof='flat', eave=3.0),
                           dict(v=[b, -1.5, c, D - 1.5], roof='flat', eave=3.6)]
            out['chimney'] = [b + 1.4, 3.6] if lareira else None
        out['glass'] = [((0.3, 0), (a, 0)), ((a, 0), (b, 0)), ((a, D - 1), (b, D - 1)), ((b, -1.5), (c, -1.5)), ((c, -1.5), (c, 1.5))]
        out['entry'] = ((a + b) / 2, D - 1)
        decks = [(min(6.4, a * .45), -4.5, b, 0), (b, -5.5, c, -1.5)]
        if gourmet or spa:
            decks.append((c, -5.5, c + 6, 1.5))
        out['deck'] = decks
        out['gourmet'] = (c, 1.5, c + 6, D - 1.5) if gourmet else None
        out['tub'] = (c + .8, -4.8, c + 3.4, -2.2) if spa else None
        out['sauna'] = (c + 3.8, -1.6, c + 6, 1.5) if (spa and sauna) else None
        L = c
        Lmax = c + (6 if (gourmet or spa) else 0)
        umin = 0
    else:   # cabana
        # A-frame: frente estreita (empena de vidro para a vista) e corpo comprido para o fundo
        L = 8.0 if A <= 100 else 9.0
        Dc = max(8.0, A / L)
        out['volumes'] = [(0, 0, L, Dc)]
        out['spec'] = [dict(v=[0, -0.01, L, Dc], roof='w', eave=2.4, pitch=58, glassGable=True)]
        out['glass'] = [((0.3, 0), (L, 0))]
        out['entry'] = (L / 2, Dc)
        out['deck'] = [(-2, -4, L + 2, 0)]
        out['gourmet'] = (L + 2, -4, L + 6, 1) if gourmet else None
        out['tub'] = (-1.6, -3.6, 1.0, -1.0) if spa else None
        out['sauna'] = (-5, -3.6, -2.6, -0.4) if (spa and sauna) else None
        if spa and sauna:
            out['deck'].append((-5.6, -4, -2, 0))
        out['chimney'] = [L * .7, 2.4] if lareira else None
        Lmax = L + (6 if gourmet else 2)
        umin = -5.6 if (spa and sauna) else -2

    D_ = max(v[3] for v in out['volumes'])
    out['L'] = L
    out['D'] = D_
    out['uc'] = (min(v[0] for v in out['volumes']) + max(v[2] for v in out['volumes'])) / 2
    out['extent'] = (umin, min(r[1] for r in out['deck']), Lmax, D_)
    # sítio, no frame da casa (implantacao.py confere se cabe no lote e descarta o que não cabe)
    out['site'] = dict(
        horta=(L - 7, D_ + 4, L, D_ + 11) if cli.get('horta', True) else None,
        galinheiro=(Lmax + 2, -30, Lmax + 11, -22) if cli.get('galinheiro', True) else None,
        raizes=(2, -36, 10, -30),
        fire=(L * .5, -14) if cli.get('fogueira', True) else None,
    )
    out['area_fechada'] = round(_area(out['volumes']), 1)
    out['area_deck'] = round(_area(out['deck']), 1)
    out['area_gourmet'] = round(_area([out['gourmet']]), 1) if out['gourmet'] else 0
    return out
