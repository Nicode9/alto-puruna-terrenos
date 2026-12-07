"""Custos médios (R$ mil) a partir de custos/custos.json — faixa padrão bom × padrão alto."""
import json
import os

AQUI = os.path.dirname(os.path.abspath(__file__))


def tabela():
    with open(os.path.join(AQUI, '..', 'custos', 'custos.json'), encoding='utf-8') as f:
        return json.load(f)


def receita_cabana(T, diaria_media=None):
    """bruto e líquido mensais por cabana (R$). diaria_media escala as diárias do modelo para a região."""
    R = T['cabana_airbnb']['receita']
    temps = R['temporadas']
    noites = sum((R['noites_fds_mes'] * t['ocup_fds'] + R['noites_semana_mes'] * t['ocup_sem']) * t['meses'] for t in temps) / 12
    bruto = sum((R['noites_fds_mes'] * t['ocup_fds'] * t['diaria_fds'] + R['noites_semana_mes'] * t['ocup_sem'] * t['diaria_sem']) * t['meses']
                for t in temps) / 12
    if diaria_media:
        bruto = bruto * (diaria_media / (bruto / noites))
    liquido = bruto * (1 - R['custo_variavel_pct']) - R['custo_fixo_mes']
    return dict(noites=noites, bruto=bruto, liquido=liquido, liquido_ir=liquido * R['ir_fator'], diaria=bruto / noites)


def calcular(casa, imp, ficha, lote):
    """casa: casa.montar(); imp: implantacao do lote; ficha/lote: dicts da ficha."""
    T = tabela()
    cli = lote.get('cliente') or ficha['cliente']
    infra = {**ficha.get('infra', {}), **lote.get('infra', {})}
    aj = float(ficha.get('ajuste_custo', T['ajuste_regional']['padrao']))
    L = []

    def add(nome, det, lo, hi):
        L.append([nome, det, round(lo * aj, 1), round(hi * aj, 1)])

    m2 = T['casa_m2'][casa['estilo']]
    A = casa['area_fechada']
    add(casa['estilo_nome'].capitalize(), f'{A:.0f} m² × R$ {m2[0]:.1f} a {m2[1]:.1f} mil/m²'.replace('.', ','), A * m2[0], A * m2[1])
    d = casa['area_deck']
    add('Deck elevado de madeira', f'{d:.0f} m² × R$ {T["deck_m2"][0]*1000:.0f}–{T["deck_m2"][1]*1000:.0f}/m²', d * T['deck_m2'][0], d * T['deck_m2'][1])
    if casa['gourmet']:
        g = casa['area_gourmet']
        add('Varanda gourmet coberta', f'{g:.0f} m², churrasqueira + forno a lenha', g * T['gourmet_m2'][0], g * T['gourmet_m2'][1])
    if casa['tub']:
        add('Hidromassagem externa', 'spa de 6 lugares embutido no deck, aquecido', *T['spa'])
    if casa['sauna']:
        add('Sauna a lenha em barril', '', *T['sauna'])
    if imp.get('solar'):
        add('Garagem 2 carros + galpão (13 × 7 m)', 'estrutura de madeira, telhado que recebe as placas solares', *T['garagem_solar'])
    en = infra.get('energia', 'solar_offgrid')
    if en in T['energia']:
        add('Energia', *T['energia'][en])
    ag = infra.get('agua', 'poco')
    if ag in T['agua']:
        add('Água', *T['agua'][ag])
    pm = imp.get('path_len', 0)
    lo = max(T['acesso_m']['minimo'][0], pm * T['acesso_m']['faixa'][0])
    hi = max(T['acesso_m']['minimo'][1], pm * T['acesso_m']['faixa'][1])
    add('Acesso interno', f'~{pm:.0f} m de cascalho compactado com drenagem', lo, hi)
    add('Esgoto: fossa + filtro + zona de raízes', 'fora da APP, morro abaixo da casa', *T['esgoto'])
    if infra.get('cerca', 'sim') == 'sim':
        p = imp['perimetro']
        add('Cerca', f'{p:.0f} m de arame 4 fios', p * T['cerca_m'][0], p * T['cerca_m'][1])
    if any(cli.get(k, True) for k in ('horta', 'pomar', 'galinheiro')):
        add('Horta, pomar e galinheiro', 'mudas, canteiros elevados, galinheiro telado', *T['sitio']['faixa'])
    lo = sum(x[2] for x in L); hi = sum(x[3] for x in L)
    pp = T['projeto_pct']
    L.append(['Projeto, complementares, aprovação e licenças', f'≈ {pp[0]*100:.0f}–{pp[1]*100:.0f}% da obra', round(lo * pp[0], 1), round(hi * pp[1], 1)])
    obra = [round(sum(x[2] for x in L), 1), round(sum(x[3] for x in L), 1)]

    out = dict(linhas=L, obra=obra, data_base=T['data_base'], regiao_base=T['regiao_base'], ajuste=aj)
    n = len(imp['site'].get('airbnb', []))
    if n:
        c = T['cabana_airbnb']
        inv = [c['custo'][0] * aj * (1 + (1 - c['desconto_seguintes']) * (n - 1)), c['custo'][1] * aj * (1 + (1 - c['desconto_seguintes']) * (n - 1))]
        r = receita_cabana(T, cli.get('airbnb_diaria_media') or ficha.get('airbnb_diaria_media'))
        liq_ano = r['liquido'] * n * 12 / 1000
        out['cabanas'] = dict(n=n, investimento=[round(inv[0], 1), round(inv[1], 1)], diaria=round(r['diaria']),
                              ocupacao=round(r['noites'] / 30.4 * 100), bruto_mes=round(r['bruto'] * n), liquido_mes=round(r['liquido'] * n),
                              retorno_anos=[round(inv[0] / liq_ano, 1), round(inv[1] / liq_ano, 1)] if liq_ano > 0 else None)
    preco = lote.get('preco_brl')
    if preco:
        tx = T['compra_pct']['valor']
        out['terreno'] = dict(preco=round(preco / 1000, 1), taxas=round(preco * tx / 1000, 1), pct=tx)
    tot = list(obra)
    if 'cabanas' in out:
        tot = [tot[0] + out['cabanas']['investimento'][0], tot[1] + out['cabanas']['investimento'][1]]
    if 'terreno' in out:
        t = out['terreno']['preco'] + out['terreno']['taxas']
        tot = [tot[0] + t, tot[1] + t]
    out['total'] = [round(tot[0], 1), round(tot[1], 1)]
    return out
