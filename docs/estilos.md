# Estilos de casa

O estilo muda a **forma** da casa na maquete (volumes, telhados e vidros) e o **custo por m²**. O interior
não é modelado: o 3D mostra volumetria, implantação e luz, não layout de móveis.

Todos os estilos têm a frente envidraçada voltada para a vista, deck elevado e casa sobre pilares na
encosta, que é o que mais vende num terreno de campo.

| Estilo (`estilo`) | Como é | Para quem / onde | Faixa de custo (base) |
|---|---|---|---|
| `celeiro` | Barra única de madeira, telhado de duas águas, **empena de vidro na sala** cruzando o telhado e varanda coberta ao longo das suítes | Família, serra e campo. É o "clássico" do exemplo A4 | R$ 3,8–5,5 mil/m² |
| `contemporanea` | Ala das suítes em duas águas, **hall de vidro** de laje plana no meio e sala com empena de vidro, deslocada para a frente | Quem quer casa mais arquitetônica, com separação entre social e íntimo (exemplo A3) | R$ 3,8–5,5 mil/m² |
| `moderna` | Os mesmos três volumes, todos de **laje plana**, com panos de vidro inteiros | Cliente urbano, gosto minimalista, terreno com vista ampla | R$ 4,0–6,0 mil/m² |
| `chale` | Barra única com telhado **bem inclinado** (55°), beirais curtos | Serra, clima frio, imagem de "casa de montanha" | R$ 3,6–5,2 mil/m² |
| `cabana` | **A‑frame** compacta: frente estreita toda de vidro e corpo comprido para o fundo. Até ~140 m² | Casal, refúgio de fim de semana, primeira etapa antes da casa grande, ou investidor que quer alugar | R$ 4,2–5,8 mil/m² |

Os valores por m² ficam em `custos/custos.json`, na base de nov/2026 (Curitiba / Campos Gerais).

## Como a área vira casa

- **Suítes:** a master tem 6,4 m de frente e cada suíte a mais soma 3,8 m. É a ala íntima.
- **Social** (estar, jantar, cozinha, hall): o restante da área pedida, com no mínimo 9 m de frente.
- **Profundidade:** 9 m para casas a partir de 180 m², 8 m a partir de 110 m² e 7 m abaixo disso.
- A área final pode sair **alguns m² diferente** do pedido, por causa dos módulos. O relatório e o painel
  mostram a área real modelada.

## Itens opcionais (todos `true`/`false` na ficha)

`spa` (hidromassagem no deck) · `sauna` (barril a lenha) · `gourmet` (varanda com churrasqueira e forno) ·
`lareira` (chaminé) · `garagem_solar` (garagem para 2 carros + galpão com placas, voltada para o norte) ·
`horta` · `pomar` (até 13 frutíferas) · `galinheiro` · `fogueira` · `cabanas_airbnb` (número, 0–4).
