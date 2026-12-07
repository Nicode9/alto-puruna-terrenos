# Como o gerador funciona

## Dados de entrada (todos abertos)

| Dado | Fonte | Resolução | Licença |
|---|---|---|---|
| Contorno dos lotes | KML/KMZ do corretor | o do arquivo | do corretor |
| Relevo | AWS Terrain Tiles (Terrarium; SRTM/ASTER no Brasil) | ~30 m de origem; zoom 14 perto, 12 no entorno de 3,6 km | uso livre com atribuição |
| Satélite (mata e entorno) | Sentinel‑2 cloudless **2023** (EOX), ou **2016** com `"satelite": "2016"` | 10 m de origem; zoom 15 perto, 14 no entorno | 2023: **CC BY‑NC‑SA 4.0, sem uso comercial** (fase de testes) · 2016: CC BY 4.0 |
| Estradas e cursos d'água | OpenStreetMap via Overpass API | variável | ODbL (atribuição na legenda) |
| Céus HDR, texturas, árvores | Poly Haven / ambientCG | — | CC0 |
| Biblioteca 3D | three.js 0.170 (CDN jsDelivr) | — | MIT |

O download fica em cache em `terrenos/<pasta>/.cache/`, então rodar de novo não baixa de novo.

## Etapas (`motor/gerar.py`)

1. **Projeção local:** o centro dos lotes vira a origem (x = leste, y = norte, em metros).
2. **Janela do terreno:** os lotes mais 170 m de margem, com no mínimo 520 × 520 m. Grade de relevo com
   passo de 4 m (maior em terrenos muito grandes, para a página continuar leve).
3. **Mata:** o brilho do satélite vira uma máscara 0–1. O limiar é **calibrado pela área útil**
   informada, de modo que a área aberta prevista dentro dos lotes bata com a do corretor. Sem área útil,
   vale o limiar padrão.
4. **APP:** 30 m de cada lado dos cursos d'água (OSM + KML extra) e 50 m em volta das nascentes. Casa,
   cabanas, horta e garagem nunca entram nela.
5. **Casa** (`casa.py`): o perfil vira volumes, telhados, vidros, deck, spa e varanda no frame da casa.
6. **Implantação** (`implantacao.py`). Pontos candidatos a cada 6 m dentro do lote, pontuados por:
   - terreno aberto (peso maior, para não derrubar mata);
   - altura relativa no lote (vista);
   - pouco desnível sob a casa;
   - folga das divisas e proximidade do acesso.
   
   A frente olha **morro abaixo**, puxada até 35% para o norte quando a vista permite (sol de inverno). O
   corretor pode fixar ponto e direção em `casa_local`.
7. **Sítio:** garagem solar atrás da casa, alinhada ao norte. Caminho da estrada até a garagem, contornando
   a ponta da casa quando a reta passaria pela frente. Pomar em leque à frente do deck. Horta e galinheiro
   deslocados até caberem. Cabanas em área aberta, a 50 m ou mais da casa e a 30 m ou mais entre si, com
   declive abaixo de 35%.
8. **Horizonte:** a elevação do relevo em volta, de 2 em 2°, até 3,6 km da casa. Serve para a sombra do
   morro, o aviso "sol atrás do morro" e as legendas de nascer e pôr do sol.
9. **Custos** (`custos.py` + `custos/custos.json`): áreas modeladas × faixas por m², itens fixos, acesso pelo
   comprimento do caminho, cerca pelo perímetro, projeto em % da obra, cabanas com 10% de desconto a partir
   da segunda, e receita sazonal das cabanas.
10. **Página:** os dados entram em `motor/template/maquete.html` (no lugar de `__DATA__`), junto com os assets.

## Análise de água (`motor/analise_agua.py`)

Roda antes da maquete e serve para achar córregos pequenos que o mapa e o relevo de 30 m não mostram.

- **Imagem:** Esri World Imagery (~0,5 m/pixel), só para uso interno e fora do git.
- **Drenagens pelo relevo:** direção de escoamento D8 numa grade de 8 m, marcando as células com 1 ha ou mais
  de área de contribuição. Mostra os fundos de vale.
- **Traçado:** feito por quem confere a imagem (`--tracar`, coordenadas da grade). Vira `agua-estimada.kml`,
  com a APP calculada por lote.
- **Regime:** perene ou intermitente gera APP; efêmero (linha com nome `drenagem efêmera`) não gera.
- **Validação:** no exemplo A3/A4, as drenagens calculadas pelo relevo acharam sozinhas o córrego que corta o
  A4, depois confirmado na visita ao terreno, na imagem e no drone.

## Celular

- A página detecta celular/tablet (ou `?q=leve`) e usa `assets/m/`, que tem texturas e céus com metade da
  resolução (cerca de metade do download).
- No celular também: menos árvores e capim, sombra 2048, sem oclusão de ambiente e resolução de tela limitada.
- **Qualidade adaptativa:** nos primeiros segundos ela mede os quadros por segundo e, abaixo de ~28 fps,
  desliga a oclusão de ambiente e depois baixa a resolução, em etapas.
- Os céus HDR são carregados sob demanda, um por momento do dia.
- `?q=alta` força a qualidade de desktop (para apresentar numa TV ou num notebook bom).

## Limitações conhecidas (dizer ao corretor quando importar)

- **O relevo de ~30 m não enxerga detalhe fino:** grota estreita, barranco, platô pequeno. A implantação é
  um estudo, não substitui topografia.
- **O satélite (2023, ou 2016 se escolhido) pode estar desatualizado:** mata derrubada ou plantada depois disso não aparece. A
  calibração pela área útil compensa em parte. Fotos de drone servem para conferir.
- **Rios fora do OpenStreetMap não aparecem** se não forem desenhados no KML extra, e aí a APP fica de fora.
- **Lagos e açudes** ainda não são desenhados como água (o terreno aparece seco).
- **Interiores** não são modelados: a casa mostra volume, vidros e luz acesa à noite.
- **Custos** valem para a região base (Curitiba/Campos Gerais, nov/2026) × `ajuste_custo`.

## Parâmetros úteis na URL da maquete

| Parâmetro | Efeito |
|---|---|
| `?lot=A4` | abre no lote A4 |
| `?v=deck` (ou `#deck`) | abre numa vista: `aerea`, `gramado`, `chegada`, `deck`, `spa`, `sitio`, `cabanas`, `horizonte` |
| `?h=6.5` | hora do dia (4,5 a 23) |
| `?d=jun` | época: `dez` (verão), `jun` (inverno), `hoje` |
| `?q=alta` / `?q=leve` | força qualidade desktop / celular |
| `?custos` | abre já com o painel "Projeto e custos" |
| `?debug` | mostra avisos e erros na tela |
