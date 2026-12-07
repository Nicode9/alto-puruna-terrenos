# Checklist do corretor — o que mandar para cada maquete

Mande o que tiver. Só o **bloco A (KML)** é obrigatório. O resto deixa a maquete mais fiel, e o que faltar
entra com um valor padrão, avisado no relatório.

---

## A. O terreno — obrigatório

1. **Contorno do lote em KML ou KMZ**, um por lote. Pode ser:
   - o arquivo do georreferenciamento (SIGEF/INCRA) ou o que o loteador fornece;
   - um desenho seu no **Google Earth** (computador): menu *Adicionar → Polígono*, contorne o lote, dê um
     nome (ex.: `03-A-04`) e depois *botão direito → Salvar lugar como… → KML*.
   - ⚠️ Tem que ser **polígono** (área fechada), não caminho nem alfinete.
2. **Identificação:** loteamento/empreendimento, cidade/UF e o código de cada lote.
3. **Área total e área útil (m²)** de cada lote. Área útil é a parte aberta, aproveitável (sem mata
   fechada). O gerador usa esse número para calibrar o que é mata no satélite.
4. **Preço** de cada lote.

## B. O que tem no terreno

5. **Água:** poço, nascente/captação ou rede?
6. **Energia:** tem rede elétrica até o lote? A que distância?
7. **Acesso:** asfalto até onde? Estrada de terra boa ou ruim na chuva?
8. **Cerca:** o lote já é cercado?
9. **Rio, córrego, nascente ou açude** no lote ou na divisa?
   - Se tiver, desenhe no Google Earth: o rio como **caminho** com nome `córrego` e a nascente como
     **alfinete** com nome `nascente`. Salve num KML separado (ex.: `agua.kml`).
   - Isso define a **APP**: 30 m de cada lado do córrego e 50 m em volta da nascente. A casa e as cabanas
     ficam fora dela.
   - Diga também se a água corre **o ano todo**, **só em parte do ano** ou **só quando chove**, e se tem
     **área encharcada**. Córrego que só corre com chuva não gera APP.
   - Mesmo sem nada a declarar, o Claude analisa a imagem de satélite e o relevo e mostra se há sinal de água
     que passou despercebido. Córrego pequeno no meio do lote é comum e pode tirar metade da área útil.
10. **Estrada de acesso:** se não aparecer no mapa (estrada interna nova, por exemplo), desenhe como
    **caminho** com nome `estrada` no mesmo KML do item 9.
11. **Regras do loteamento:** recuo mínimo, área máxima construída, padrão mínimo, e se **permite aluguel
    por temporada** (Airbnb). Isso muda o projeto.
12. **Fotos e vídeos de drone** (opcional): servem para conferir mata, relevo e vista. Não aparecem na
    maquete.

## C. O cliente — perfil (sem nome nem contato)

13. **Quem vai usar:** casal, família (quantas crianças?), aposentados, investidor.
14. **Uso:** fins de semana, moradia, aluguel, ou misto.
15. **Tamanho da casa:** em m², ou só o número de suítes (aí a área é sugerida).
16. **Estilo:** celeiro, contemporânea, moderna, chalé ou cabana. Mostre `docs/estilos.md` ao cliente.
17. **Itens:** deck, hidromassagem, sauna, varanda gourmet, lareira, garagem com placas solares, horta,
    pomar, galinheiro, fogueira.
18. **Cabanas para aluguel (Airbnb):** quantas (0 a 4)? Se souber, a **diária média** de cabanas parecidas
    na região.
19. **Energia que o cliente prefere:** só a rede, solar ligada à rede, ou solar que funciona sem a rede (off-grid).
20. **Orçamento aproximado** (opcional): não aparece na página. Serve para avisar se o projeto passou do que
    ele pode gastar.
21. **Nome da casa** (opcional): aparece como título (ex.: "Casa do Ipê").

## D. Região (o Claude pode pesquisar)

22. **Custo de obra da região** comparado com Curitiba. O Claude compara o CUB do estado (Sinduscon) com o
    do Paraná e ajusta. Também pode ser informado direto (ex.: "litoral de SC, uns 15% mais caro").
23. **Fuso horário**, se o terreno não estiver no horário de Brasília (AC, AM, RO, RR, MT, MS).
24. **Araucárias** na paisagem: sim no PR, SC e serras do RS/SP/MG; não no litoral, cerrado e Nordeste.

---

**Exemplo de mensagem do corretor para o Claude:**

> Novo terreno: Loteamento Vale Verde, Urubici/SC, lotes 12 e 13 (KML anexo). Lote 12: 18.400 m², útil
> uns 12 mil, R$ 420 mil. Lote 13: 21 mil m², útil 15 mil, R$ 480 mil. Poço, luz na estrada, estrada de
> terra boa, sem cerca. Tem um córrego no fundo do 13 (desenhei, KML anexo). Loteamento permite aluguel.
> Cliente: casal de SP com 2 filhos, fins de semana, quer casa de uns 180 m², 3 suítes, estilo chalé,
> spa e lareira, 2 cabanas pra alugar, solar com rede.
