---
description: Atender um pedido de maquete 3D — pedir os dados ao corretor, montar a ficha, gerar, conferir e publicar
argument-hint: "[o que o corretor já mandou: texto, KML, fotos]"
---

Você vai produzir a maquete 3D de um terreno para o corretor mostrar a um cliente. Siga as etapas **em
ordem**. Releia `CLAUDE.md` se ainda não leu nesta sessão.

O que o corretor já mandou: $ARGUMENTS

## 1. Entrada — o que falta

Compare o que já veio com `docs/checklist-corretor.md` e peça **só o que falta**, em mensagens curtas, de
no máximo ~6 perguntas por vez, nesta ordem de prioridade:

1. **KML de cada lote** (obrigatório). Sem ele, pare e explique como exportar do Google Earth (checklist, item 1).
2. Identificação, área total, área útil e preço.
3. Água, energia, acesso, cerca, rio/nascente, regras do loteamento (principalmente **aluguel por temporada**).
4. Perfil do cliente: quem usa, uso, tamanho/suítes, estilo, itens, cabanas, energia preferida.

Regras da conversa:
- Quando o corretor não souber, siga com o padrão e anote como **presumido**, para listar no fim.
- Para o estilo, ofereça os 5 de `docs/estilos.md` numa linha cada, e recomende um a partir do perfil
  (casal → `cabana` ou `chale`; família → `celeiro` ou `contemporanea`; cliente urbano/minimalista → `moderna`).
- Tamanho sem número? Sugira a partir das suítes: 1 suíte ~90 m², 2 ~150 m², 3 ~220 m², 4 ~280 m².
- Não grave nome, telefone ou e-mail do cliente na ficha (o link da maquete é repassado). Só o perfil.
- Região fora do PR? Pesquise o CUB R8‑N do estado no Sinduscon local e calcule `ajuste_custo` =
  CUB do estado ÷ CUB‑PR. Na falta de dado, use 1.0 e avise.
- Diária de cabana: se o corretor não souber e você tiver busca na web, pesquise 3–5 cabanas de casal com
  hidro na região, use a mediana em `airbnb_diaria_media` e cite as fontes para ele.

## 2. Ficha

- Pasta: `terrenos/<cidade>-<loteamento>-<lotes>` em minúsculas, sem acento nem espaço
  (ex.: `urubici-vale-verde-12-13`). O nome da pasta vira o endereço da maquete.
- Copie `terrenos/_modelo/ficha.json` para a pasta e preencha. Apague as chaves `_ajuda` da cópia.
- Copie para a pasta os KML/KMZ recebidos. Linhas de rio/estrada e pontos de nascente vão em `extras_kml`.
- Vários lotes do **mesmo** loteamento, vistos juntos pelo cliente, vão na **mesma** ficha (até ~6). O
  cliente alterna entre eles na maquete. Casa diferente por lote: use `lotes[].cliente` para sobrescrever.
- Fotos e vídeos: guarde em `terrenos/<pasta>/privado/` (fora do git). Use para conferir e descreva ao
  corretor o que viu.

## 3. Análise de água — obrigatória

Siga a seção "Análise de água" do `CLAUDE.md`:

1. rode `python3 motor/analise_agua.py terrenos/<pasta>`;
2. olhe `analise/agua.jpg` e `analise/agua_limpa.jpg` (e o drone);
3. mostre ao corretor o que encontrou e pergunte o regime da água;
4. trace com `--tracar` e ponha o KML em `extras_kml` conforme a resposta.

Não gere a maquete antes de fechar este passo. Se o corretor não souber o regime, siga como intermitente e
liste como **presumido**.

## 4. Gerar

```bash
python3 motor/gerar.py terrenos/<pasta>
```

Erro de KML ("não tem polígono")? Explique ao corretor como redesenhar como polígono.

## 5. Conferir

- Leia `dist/<pasta>/relatorio.md`. Cada aviso tem que ser resolvido ou explicado ao corretor.
- Faça a conferência visual de `CLAUDE.md`: desktop (`?q=alta`) e celular (`?q=leve`), vista aérea e "Do deck".
- Casa mal posicionada? Pergunte ao corretor o ponto e a direção, grave em `lotes[].casa_local` e gere de novo.
- Custos: confira se o total faz sentido para o padrão do cliente. Se ele deu orçamento, compare e avise se passou.

## 6. Publicar e entregar

- Publique `dist/<pasta>/` como artefato (instruções em `CLAUDE.md`, seção "Publicar"). Já existe
  `terrenos/<pasta>/publicado.json`? Republique no mesmo slug.
- Grave/atualize `terrenos/<pasta>/publicado.json`.
- **Não faça commit nem push.** Tudo fica só na máquina do corretor.
- Responda ao corretor em poucas linhas:
  1. o **link**, com o lembrete de liberar o compartilhamento por link antes de mandar ao cliente;
  2. o resumo de cada lote: casa, frente para onde, **água encontrada e quanto de APP**, total de custo (faixa) e cabanas, se houver;
  3. a lista do que foi **presumido**, para ele confirmar;
  4. dica de uso: no celular, **▶ Tour** faz o passeio sozinho, e "Projeto e custos" abre a ficha com os números.
