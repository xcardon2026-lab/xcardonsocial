# Rotina de publicação do Instagram do XCardon

Esta rotina roda às 10:30, 12:30 e 18:30 (horário de Brasília). Cada execução cria e publica UM post
no Instagram @xcardon.oficial pelo Windsor.ai. Os posts saem automaticamente, sem aprovação prévia
(decisão do Jeff em 06/12/2026).

## Passo a passo de cada execução

1. Leia `base-conhecimento-xcardon.md`, `pautas.md`, `brand.json` e as últimas 30 linhas de `historico.jsonl`.
2. Descubra o horário atual em America/Sao_Paulo e escolha o formato do horário (tabela em `pautas.md`).
   Se rodar fora da janela (ex.: atraso), use o horário mais próximo.
   Se `historico.jsonl` já tiver um post com o mesmo `data` e `horario`, NÃO publique de novo: encerre.
3. Escolha o nicho do post pelo rodízio em `pautas.md` (cada post um nicho diferente, nunca o mesmo do post anterior) e uma pauta que NÃO tenha sido usada nos últimos 14 dias
   (compare com o campo `pauta` do histórico).
4. Crie a pasta `posts/AAAA-MM-DD-HHMM/` com:
   - 10:30 e 18:30: `post.json` com os slides (formato descrito no topo de `scripts/render.py`).
     Carrossel: 3 a 6 slides. Arte única: 1 slide. Use **trecho** para destacar palavras.
   - 12:30 (Reels, decisão do Jeff em 13/12/2026): `reel.json` com as cenas (formato no topo de
     `scripts/render_reel.py`; modelo em `posts/exemplo-reel/reel.json`). Sequência: `gancho` → `conversa`
     (2 a 4 mensagens curtas) → `texto` ou `lista` → `cta`. O vídeo deve ficar entre 20 e 35 segundos:
     se passar, encurte os textos.
   - `legenda.txt`: legenda pronta (regras abaixo).
5. Gere as artes:
   - Imagens: `python3 scripts/render.py posts/AAAA-MM-DD-HHMM/post.json`.
     Abra pelo menos o slide 1 com a ferramenta de leitura de imagem e confira se está legível e sem erro.
   - Reels: `python3 scripts/render_reel.py posts/AAAA-MM-DD-HHMM/reel.json` (gera `reel.mp4` e `capa.jpg`;
     leva cerca de 1 minuto). Abra `capa.jpg` e extraia 2 ou 3 quadros do meio do vídeo com
     `ffmpeg -ss <segundos> -i reel.mp4 -frames:v 1 quadro.jpg` (na pasta de rascunho, não no repositório)
     para conferir a conversa e o selo SIMULAÇÃO.
   Se der "texto demais" ou "máximo 60", encurte o texto e gere de novo.
6. `git add`, `git commit -m "post AAAA-MM-DD HH:MM"` e `git push` para a branch main.
   Pegue o SHA do commit (`git rev-parse HEAD`).
7. Monte as URLs públicas com o SHA (evita cache):
   `https://raw.githubusercontent.com/xcardon2026-lab/xcardonsocial/<SHA>/posts/AAAA-MM-DD-HHMM/slide-N.jpg`
   (Reels: `.../reel.mp4` e `.../capa.jpg`)
   Confirme que a primeira URL responde 200 antes de publicar (curl -sI). Se não responder, espere 30 s e tente de novo uma vez.
8. Publique pelo Windsor.ai (connector `instagram`, conta `17841428010658474`):
   - 2 ou mais slides: ação `create_carousel_post` com `image_urls` e `caption`.
   - 1 slide: ação `create_image_post` com `image_url` e `caption`.
   - Reels (12:30): ação `create_video_post` com `video_url` (reel.mp4), `cover_url` (capa.jpg),
     `share_to_feed: true` e `caption`.
9. Acrescente uma linha em `historico.jsonl`:
   `{"data":"AAAA-MM-DD","horario":"HH:MM","nicho":"...","pauta":"...","formato":"...","titulo":"...","media_id":"...","status":"publicado"}`
   e faça commit + push. No Reels, use `"formato":"reels 30s"` (com a duração real).
10. Se a publicação falhar, tente uma única vez mais. Se falhar de novo, registre `"status":"falhou","erro":"..."`
    no histórico e NÃO insista; avise no resumo final da execução.

## Regras de conteúdo (obrigatórias)
- Só prometa o que está em `base-conhecimento-xcardon.md`. Nada de funcionalidade, número de clientes,
  resultado ou depoimento inventado.
- Toda conversa mostrada na arte é marcada como SIMULAÇÃO (o modelo `conversa` já faz isso).
- Não use o nome nem o logo do WhatsApp/Meta de forma que pareça parceria oficial. Pode dizer "no seu WhatsApp".
- Não cite concorrentes.
- Português do Brasil, simples, de dono de negócio para dono de negócio. Dor primeiro, solução depois.
- Preços só como estão na base: Essencial R$ 97, Profissional R$ 197, Empresa R$ 397, sem fidelidade.

## Regras da legenda
- 400 a 1.200 caracteres. Primeira linha forte (gancho), parágrafos curtos.
- Termine com chamada: "Teste no xcardon.com.br" ou "Link na bio".
- 5 a 10 hashtags no final, misturando nicho (#barbearia #salaodebeleza ...) e tema (#atendimentowhatsapp #agendamentoonline #pequenosnegocios).
- Emojis com moderação (no máximo 3).
