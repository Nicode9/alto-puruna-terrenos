# Alto Purunã · Terrenos — maquetes 3D de terrenos para clientes

## O que é

Gerador de **maquetes 3D interativas** de terrenos rurais e de campo. Cada maquete mostra:

- o lote no **relevo real**, com a mata vista do satélite;
- uma **casa desenhada para o perfil do cliente** (tamanho, estilo, suítes, spa, cabanas de aluguel…);
- o **sol de verdade** em cada hora e época do ano, com a sombra do relevo em volta;
- os **custos médios** de construção e, quando há cabanas, a receita estimada de aluguel por temporada.

O corretor manda os dados do terreno e do cliente. Você (Claude) monta a ficha, gera a página, confere e
publica. O cliente abre um link no celular.

Este repositório é **autocontido**: tudo de que você precisa está aqui. Não dependa de nenhum arquivo, conversa
ou memória de fora dele.

**Trabalho local.** O corretor baixa (clona) este repositório público e trabalha **só na máquina dele**:
as fichas, os KML e as maquetes ficam no computador dele. **Não faça commit nem push** e não crie
repositório. Para atualizar o gerador quando houver versão nova: `git pull` (as pastas de terreno do
corretor não são afetadas, porque não fazem parte do repositório; se o `git pull` reclamar de conflito,
pare e explique ao corretor antes de mexer).

## Fluxo de trabalho (sempre este)

Quando o corretor pedir uma maquete nova, ou mandar KML/fotos de um terreno, rode o comando
**`/novo-terreno`** (`.claude/commands/novo-terreno.md`). Ele tem o roteiro completo, que você segue em ordem:

1. **Entrada:** pedir o checklist (`docs/checklist-corretor.md`), em blocos curtos, sem despejar as 25 perguntas de uma vez.
2. **Ficha:** criar `terrenos/<pasta>/ficha.json` a partir de `terrenos/_modelo/ficha.json` e copiar os KML para a pasta.
3. **Análise de água (obrigatória):** `python3 motor/analise_agua.py terrenos/<pasta>`. Ver a seção "Análise de água".
4. **Gerar:** `python3 motor/gerar.py terrenos/<pasta>`.
5. **Conferir:** ler `dist/<pasta>/relatorio.md`, resolver os avisos e abrir a página (ver "Conferência visual").
6. **Publicar:** como artefato do Claude (ver "Publicar") e entregar o link ao corretor.

Mudou só o cliente (outro perfil no mesmo terreno)? Copie a pasta do terreno com outro nome
(ex.: `slp-a4-familia` → `slp-a4-investidor`), troque o bloco `cliente` e gere de novo.

## Regras

- **Nunca inventar dado do terreno.** Área, preço, água, luz, APP e restrições do loteamento vêm do corretor.
  O que faltar fica fora da ficha (o gerador usa o padrão) e você **avisa** o que ficou presumido.
- **Dados pessoais do cliente:** a ficha guarda o *perfil* ("casal com 2 filhos, fins de semana"), não
  nome, telefone, CPF ou e-mail. Isso porque a maquete publicada mostra o que está na ficha, e o link é
  repassado. O nome da casa é livre ("Casa do Ipê").
- **Custos são estimativa de ordem de grandeza**, e a página diz isso. Não chame de orçamento. Quando o
  terreno for de região com custo de obra muito diferente da base (Curitiba/Campos Gerais), ajuste
  `ajuste_custo` na ficha (ver checklist, bloco D) e diga ao corretor de onde veio o número.
- **Cabanas de aluguel:** pergunte sempre se o loteamento **permite** aluguel por temporada. Se não permitir,
  `cabanas_airbnb: 0`.
- **Não alterar `custos/custos.json` sem o corretor pedir.** É a tabela de todas as maquetes. Se ele quiser
  atualizar preço, mostre o antes e o depois e só então grave.
- **Licença do satélite — fase de testes.** O padrão é o Sentinel‑2 cloudless **2023** (imagem mais recente),
  licença CC BY‑NC‑SA 4.0, que **não permite uso comercial**. Hoje o projeto está em **fase de testes, sem uso
  comercial**: essa é uma decisão do dono do projeto, tomada por conta e risco dele. Quando as maquetes
  passarem a ser usadas para vender, ponha `"satelite": "2016"` na ficha (CC BY 4.0, que permite uso
  comercial) e gere de novo, ou troque `SATELITE_PADRAO` em `motor/fontes.py`. O relatório lembra disso a
  cada geração. Não troque por conta própria; avise o corretor.
- **Não remova os créditos da legenda** da maquete (OpenStreetMap, EOX, Poly Haven): são exigência das licenças.

## Análise de água (obrigatória, antes de gerar)

O relevo usado na maquete (~30 m) **não enxerga córrego pequeno**, e o OpenStreetMap quase nunca tem os
fios d'água de dentro de um lote. Mesmo assim, um córrego pequeno no meio do lote pode tirar **metade da área
útil** em APP e muda toda a implantação. Isso aconteceu no lote A4 do exemplo: um córrego vindo do A3 corta o
miolo do lote, e só foi visto na visita ao terreno. A análise abaixo o encontra pela imagem e pelo relevo.

1. Rode `python3 motor/analise_agua.py terrenos/<pasta>`. A análise gera em `terrenos/<pasta>/analise/`:
   - `agua.jpg`: satélite de alta resolução (~0,5 m) com divisas, água conhecida e APP, **drenagens pelo
     relevo** em roxo e grade de coordenadas;
   - `agua_limpa.jpg`: a mesma imagem sem desenhos;
   - `resumo.md`: APP e drenagens por lote.
2. **Olhe as duas imagens** (e as fotos/vídeos de drone, se houver). Sinais de água:
   - faixa estreita de arbustos ou árvores cortando pasto aberto;
   - linha de capim mais escuro;
   - palmeiras ou taboas em linha;
   - brejo.
   
   Quando um sinal cai sobre uma drenagem roxa, a chance de ser córrego é alta.
3. Achou algo? **Mostre a imagem ao corretor e pergunte:**
   - existe água ali?
   - corre **o ano todo**, **só em parte do ano** ou **só quando chove**?
   - de onde vem (nascente no lote ou no vizinho)?
   - tem área encharcada?
4. Trace a linha lida na grade: `python3 motor/analise_agua.py terrenos/<pasta> --tracar "x,y x,y …"`. Isso
   gera `agua-estimada.kml` e mostra a APP resultante por lote. Repita até a linha bater com a imagem.
5. **O regime decide a APP** (Código Florestal, art. 4º):
   - **perene ou intermitente** → APP de 30 m: inclua `agua-estimada.kml` em `extras_kml`;
   - **efêmero** (só com chuva) → sem APP: renomeie a linha para `drenagem efêmera`, e o gerador a ignora;
   - **ninguém sabe** → trate como intermitente (lado seguro) e diga isso ao corretor.
   - **o corretor confirma que não há restrição ambiental** (comum em faixa encharcada) → nomeie a linha
     `faixa encharcada` (ou `brejo`): o gerador não cria APP, só mantém uma folga técnica de 10 m
     (`folga_umido_m` na ficha) para casa, cabanas e esgoto, e desenha uma linha de arbustos. Anote no
     relatório que a ausência de restrição é informação do corretor.
   - **faixa encharcada sem leito aberto** (a água só aparece ao pisar; é comum, e a vegetação marca a linha) →
     zona cinzenta na lei: pode ser curso intermitente, área úmida (art. 3º, XXV, sem APP automática) ou
     olho d'água difuso (APP de 50 m em volta do afloramento). Planeje com a APP de 30 m (lado seguro), nunca
     ponha casa, fossa ou sumidouro sobre ela, e recomende laudo técnico ou consulta ao órgão ambiental antes
     da compra.
   
   Nascente no lote: ponto `nascente` (APP de 50 m).
6. Sempre diga ao corretor quanto a APP tira de cada lote e que a confirmação final é da prefeitura ou do órgão
   ambiental estadual.

A imagem de alta resolução é da **Esri World Imagery** e serve **só para análise interna**: nunca publique,
nunca mande ao cliente, nunca ponha na maquete. Por isso a pasta `analise/` fica fora do git.

## Como rodar

```bash
pip3 install -r requirements.txt          # só Pillow
python3 motor/gerar.py terrenos/exemplo-slp-a3-a4
```

- **Windows:** use `python` (ou `py`) no lugar de `python3`, e `pip` no lugar de `pip3`.
- Precisa de internet na primeira vez para cada terreno: relevo, satélite e OpenStreetMap ficam em cache em
  `terrenos/<pasta>/.cache/`, que fica fora do git.
- Leva de 1 a 2 minutos por terreno.
- Saída em `dist/<pasta>/`: `index.html` + `assets/` + `relatorio.md`. A pasta `dist/` fica fora do git
  porque é sempre regenerável.
- Se o OpenStreetMap estiver fora do ar, a maquete sai sem estradas e rios, com aviso no relatório. É só
  rodar de novo mais tarde.

## Conferência visual (obrigatória antes de publicar)

Sirva a pasta e abra no navegador, nas duas qualidades:

```bash
cd dist && python3 -m http.server 8765
# desktop:  http://localhost:8765/<pasta>/index.html?q=alta
# celular:  http://localhost:8765/<pasta>/index.html?q=leve
```

Abrindo direto o arquivo (`file://`), a página **não funciona**: ela carrega texturas via `fetch`.

O que conferir:
- a casa está **dentro do lote**, sobre terreno aberto e fora da faixa do córrego;
- a frente olha para a vista;
- garagem, caminho, pomar e cabanas fazem sentido;
- o painel "Projeto e custos" abre e os números batem com o relatório;
- o canto inferior direito não mostra erro em vermelho. Para ver mais detalhe, abra com `?debug`.

Sem navegador disponível, um print em modo headless serve:
`"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new --use-angle=swiftshader --enable-unsafe-swiftshader --window-size=1440,900 --virtual-time-budget=90000 --screenshot=/tmp/m.png "http://localhost:8765/<pasta>/index.html"`

Se a implantação automática ficou ruim (casa no lugar errado, de costas para a vista), pergunte ao corretor
onde ele quer a casa: um ponto no Google Earth (lat/lon) e para onde a frente deve olhar. Grave em
`lotes[].casa_local` e gere de novo.

## Publicar (artefato do Claude)

A maquete é publicada como **artefato** na conta claude.ai do corretor, um artefato por pasta de terreno:

- Use a ferramenta de publicar arquivos do servidor de artefatos (`publish_files`), enviando **todos** os
  arquivos de `dist/<pasta>/`, com o caminho relativo de cada um como `as`:
  - `index.html`
  - `assets/*.webp` (desktop)
  - `assets/m/*.webp` (celular)
  - `assets/sat_far.webp`
  - o `estudo.html`, se existir
  
  São ~75 arquivos e ~20 MB, dentro do limite (256 arquivos e 64 MB por envio). Não envie `relatorio.md`.
- Título do artefato: o mesmo `<title>` da página (`<titulo> · Maquete 3D`).
- Para **atualizar** uma maquete já publicada, republique no mesmo artefato (mesmo slug), não crie outro.
  Guarde o slug e o link em `terrenos/<pasta>/publicado.json` (`{"slug": "...", "url": "..."}`).
- O artefato nasce **privado**. Diga ao corretor para abrir o link, tocar em **Compartilhar** e liberar o
  acesso por link antes de mandar ao cliente. Você não consegue mudar o compartilhamento.
- Sem ferramenta de artefatos nesta sessão: diga isso ao corretor e entregue o caminho de `dist/<pasta>/`.
  Não invente outra hospedagem sem ele pedir.

## Mapa do repositório

| Caminho | O que é |
|---|---|
| `.claude/commands/novo-terreno.md` | Roteiro do atendimento (entrada → ficha → gerar → conferir → publicar) |
| `docs/checklist-corretor.md` | O que pedir ao corretor, bloco a bloco (também serve para ele imprimir) |
| `docs/estilos.md` | Os 5 estilos de casa, para mostrar ao cliente |
| `docs/como-funciona.md` | Como o gerador decide implantação, mata, horizonte e custos; limitações |
| `terrenos/_modelo/ficha.json` | Modelo da ficha, com explicação de cada campo |
| `terrenos/exemplo-slp-a3-a4/` | Exemplo completo: 2 lotes, casa fixada num deles, estudo anexo |
| `motor/gerar.py` | Ponto de entrada |
| `motor/analise_agua.py` | Análise de água: imagem de alta resolução + drenagens pelo relevo + APP por lote |
| `motor/casa.py` | Perfil do cliente → geometria da casa, por estilo |
| `motor/implantacao.py` | Onde ficam casa, garagem, caminho, pomar, cabanas |
| `motor/custos.py` + `custos/custos.json` | Custos médios e receita das cabanas |
| `motor/fontes.py` | Download de relevo, satélite e OpenStreetMap (com cache) |
| `motor/template/maquete.html` | A página 3D (three.js), que recebe os dados em `__DATA__` |
| `motor/otimizar_assets.py` | Gera `assets/m/` (versão leve para celular). Rodar só se trocar um asset |
| `assets/` | Texturas, árvores e céus compartilhados por todas as maquetes |

## Ao mexer no código

- A maquete é testada em celular: mantenha `LITE` (menos árvores, sombra menor, sem AO, `assets/m/`) e a
  qualidade adaptativa (`adapt()`), que reduz a resolução se o aparelho não sustenta ~30 fps.
- Depois de mudar `motor/` ou o template, gere de novo o `exemplo-slp-a3-a4` e confira nas duas qualidades.
- Coordenadas: no Python, `x` = leste, `y` = norte, em metros. No three.js, `V(x, y, h)` = `(x, h, -y)`.
  No frame da casa, `w < 0` é a frente (deck e vista).
