# Alto Purunã · Terrenos

Maquetes **3D interativas** de terrenos de campo para mostrar a clientes no celular. Cada maquete tem:

- o lote no **relevo real**, com a mata vista do satélite;
- uma **casa desenhada para o perfil do cliente**: tamanho, estilo, suítes, spa, cabanas de aluguel;
- o **sol de verdade** em cada hora e época, com a sombra dos morros;
- os **custos médios** de construção e a receita estimada das cabanas de aluguel.

## Como usar (corretor)

O passo a passo completo, com instalação, está em [`docs/passo-a-passo-corretor.pdf`](docs/passo-a-passo-corretor.pdf).

1. Abra esta pasta no **Claude Code**.
2. Digite `/novo-terreno` e mande o que tiver: KML do lote, área, preço e o perfil do cliente. O Claude pede
   o que faltar. A lista completa está em [`docs/checklist-corretor.md`](docs/checklist-corretor.md).
3. O Claude gera a maquete, confere, publica e devolve um **link**.
4. Abra o link, toque em **Compartilhar**, libere o acesso por link e mande ao cliente.

Os estilos de casa que dá para oferecer estão em [`docs/estilos.md`](docs/estilos.md).

## Exemplo

`terrenos/exemplo-slp-a3-a4/` traz os lotes A3 e A4 de São Luiz do Purunã: duas casas (contemporânea e
celeiro), sítio, três cabanas por lote e o estudo completo com plantas e fachadas. Para gerar:

```bash
pip3 install -r requirements.txt
python3 motor/gerar.py terrenos/exemplo-slp-a3-a4
cd dist && python3 -m http.server 8765     # abrir http://localhost:8765/exemplo-slp-a3-a4/
```

## Para quem mexe no código

- [`CLAUDE.md`](CLAUDE.md): regras e fluxo, escritos para o Claude, mas também servem para gente.
- [`docs/como-funciona.md`](docs/como-funciona.md): fontes de dados, critérios de implantação, otimização
  para celular e limitações.

## Créditos e licenças

Relevo: AWS Terrain Tiles (SRTM/ASTER) · Satélite: Sentinel‑2 cloudless by EOX IT Services GmbH (contém
dados modificados do Copernicus Sentinel): versão 2023 (padrão, fase de testes) CC BY‑NC‑SA 4.0, **sem uso
comercial**; versão 2016 CC BY 4.0, para uso comercial (`"satelite": "2016"` na ficha) · Mapas: © colaboradores do OpenStreetMap,
ODbL · Céus HDR, texturas e modelos de árvores: Poly Haven e ambientCG, CC0 · 3D: three.js (MIT).
