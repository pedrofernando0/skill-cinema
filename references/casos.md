# Casos medidos e caminho das pedras

Lições de mídias já assistidas, indexadas por traço mensurável (suporte de captação, proporção,
paleta, faixa dinâmica, estrutura de temporada), nunca por título. Antes de propor ajuste para
uma mídia nova, procure aqui o traço que ela compartilha com um caso medido.

---

## 1. Regras de padronização e ciclo de vida

- **Sem nome de obra na skill:** configurações, perfis, scripts e documentação descrevem
  categorias técnicas (codec, container, proporção, comportamento de streaming), nunca títulos.
- **Notas locais na pasta da mídia:** particularidades de uma temporada em andamento (IDs de
  faixa de legenda, janelas de recap/créditos daquele release, tempos gravados à mão) ficam em
  `<pasta_da_midia>/.notas-cinema.md` e desaparecem junto com a pasta quando a obra termina.
  O que generaliza vira um caso nesta página, descrito pelo traço.
- **Exclusão progressiva automática (`scripts/limpa-assistidos.py`):** o lançador `cinema` a
  inicia ao abrir uma fila com mais de um item. Quando o episódio `N` passa de **10 minutos
  (`time-pos >= 600 s`)**, os episódios anteriores (`< N`) da mesma temporada saem do qBittorrent
  (`torrents/delete` com `deleteFiles=true`, pareando torrent de episódio único por inode ou
  `SxxEyy`) e da pasta local (`.mkv`, legendas laterais, chave do `.vinhetas.json` e item anterior
  da playlist do mpv).

---

## 2. Método de medição de paleta

`scripts/palette.sh <arquivo> <ss> <dur> <rótulo>` roda `signalstats` em 10 bits (neutro de
croma 512).

- Amostre pelo menos 30 pontos ao longo da duração antes de propor intervenção de imagem.
  Comando pronto no Passo 3 da `SKILL.md`.
- Leitura: `U` abaixo de 512 puxa amarelo, acima puxa azul; `V` acima de 512 puxa vermelho,
  abaixo puxa verde. `SAT` está na escala de 1023, então 20 é pouquíssimo.
- O padrão de imagem é `cru` (sem shader de cor), salvo medição que comprove desvio
  sistemático e aprovação em teste A/B.

---

## 3. Casos medidos, por traço

### 3.1 Fotografia digital escura e quase sem cor (2160p SDR bt709, 3840×1920, 2:1)

Medido em 31/08/2026, 11 cenas de 3 episódios (`signalstats`, 10 bits):

| Canal | Faixa | Leitura |
|---|---|---|
| Y | 137 a 200 (13 a 20% da escala) | escuro do começo ao fim |
| U | 481 a 504, abaixo de 512 em todas as cenas | viés amarelo/âmbar |
| V | 504 a 530, acima de 512 em quase todas | viés vermelho |
| SAT | 11 a 37 de 1023 | quase sem cor |

Leitura: sombra verde-teal (concreto, aço) mais práticas de tungstênio âmbar, as duas com
saturação esmagada. **O palpite visual "frio e dessaturado" foi medido e refutado:** a média de
croma é âmbar, não teal. Lição: não descreva paleta de memória.

Os três perfis do eixo F1 nasceram deste caso: `cor-frio` (separa as duas famílias),
`cor-quente` (leva tudo para o âmbar, conforto de madrugada) e `cor-vivo` (vibrance com
proteção de pele). Condição da sessão: madrugada, sala totalmente escura, um espectador.
Em outra mídia, comece em `cru` até haver medição que justifique o tratamento.

Geometria do mesmo caso: 3840×1920 num painel 3840×2160 deixa 120 px de barra em cima e
embaixo. O usuário viu a tela preenchida (`video-aspect-override=16:9`, perfil `tela-cheia`,
item `16:9` do F3) e aprovou em 31/08/2026, sabendo que estica a imagem 12,5% na vertical.
A alternativa sem distorção seria `panscan=1`, que corta ~480 px de largura. Com barras, a
legenda cai dentro da barra preta e fica confortável.

### 3.2 Película 16/35 mm (grão analógico)

Medido em 01/09/2026: o `deband` **adiciona ~19% de ruído de alta frequência** (22% nas
sombras). Causa: `deband-grain` tem default 32 e injeta dither por projeto (`pesquisa.md`, 4.2).
Em película o grão já é o dither: desligue o deband com `b`. Em material digital ele fica ligado.

### 3.3 Mixagem teatral de streaming de prestígio (5.1 de nível baixo)

Medido com EBU R128 num trecho de 3 min: **−28,2 LUFS integrado**, LRA 10,6 LU, pico real
−6,0 dBFS; picos por canal FL −12,8 · FR −12,2 · **FC −6,0** · LFE −39,5 · SL −18,4 · SR −17,7.
Consequências: fone com ANC deixa de ser conforto e vira necessidade, e sobram 6 dB de folga
(daí o `volume=1.7dB` no fim das cadeias). O diálogo vive no FC: downmix ingênuo afunda a fala.

### 3.4 Mixagem de crest alto (fator de crista ~24 dB)

Perfil avulso `noite` (compressor leve antes do ganho final). Medido em 01/09/2026 num filme
com crest de 24,4 dB: média −31,9 → −25,9 dB, pico −5,9 dB (sem risco de clipping). Soa mais
alto de propósito e custa dinâmica. Para AC-3/E-AC-3 existe opção melhor ainda não adotada:
`--ad-lavc-o=heavy_compr=1`, a DRC autorada pelo mixador (`pesquisa.md`, 1.2).

### 3.5 Mixagem com LFE ativo e subgrave intenso

O downmix padrão descarta o LFE. Perfil avulso `surround-amplo-48k-lfe` soma `0.35*LFE` no
ramo seco. Medido em 29/10/2026: graves abaixo de 120 Hz +1,3 a +1,6 dB na média e até
+3,5 dB de pico, LUFS +0,2 a +0,4; ganho final 1.7 → 1.4 dB casa o nível com o padrão.

### 3.6 Arquivo HDR10 (PQ/BT.2020) numa TV que fica em SDR

Sem `wp_color_management_v1` no GNOME 46, o `gpu-next` faz o tone mapping sozinho para
BT.709 / gamma 2.2 / 203 nits (medido em 04/11/2026 via `video-target-params`), com 0 quadros
perdidos. Não precisa de ajuste, e forçar HDR na TV lava a imagem.

### 3.7 Material a 24,000 fps exatos

`r_frame_rate=24/1` não casa com 23,976 Hz: a TV salta 1 quadro a cada ~42 s. A 60 Hz o
pulldown 3:2 fica regular. Confira `r_frame_rate` antes de trocar a taxa (`diagnostico.md`, 26).

### 3.8 Material 16:9 nativo

Sem barras, a legenda no fundo absoluto encosta na borda e fica exposta ao overscan. Confira com
`calibrar 5`; se a moldura não aparecer inteira, desligue o overscan na TV ou use `sub-pos=95`
(`diagnostico.md`, 24).

---

## 4. Caminho das pedras por cenário

### Cenário A: download em lote no qBittorrent e pasta única
1. **Fila sequencial estrita (`scripts/qbit-fila.py`):**
   - Com a Web UI ativa em `127.0.0.1:8080` (`WebUI\LocalHostAuth=false`):
     ```bash
     python3 ~/.agents/skills/cinema/scripts/qbit-fila.py "<regex_da_obra>" --pasta-destino "<pasta_temporada>"
     ```
   - Liga `seq_dl` e `f_l_piece_prio`, mantém baixando só o menor episódio incompleto e pausa os
     seguintes, retenta travamento em 3 estágios (`reannounce` aos 45 s, pausa/retomada +
     `reannounce` aos 90 s e 150 s) e aborta com alerta (exit ≠ 0) se nada avançar aos 210 s ou
     se a mídia concluída falhar no `ffprobe`.
2. **Unificação por hardlink sem quebrar o seeding:**
   - Episódios soltos em `~/Downloads` ou espalhados em subpastas de tracker vão por hardlink
     (`ln`) para uma pasta única da temporada, com pontos trocados por espaço no nome para
     ordenar `SxxE01..SxxE99`. O `--pasta-destino` faz isso sozinho.
   - O lançador `cinema` ordena por `(temporada, episodio)` e ignora subpastas de extras
     (`Featurettes`, `Extras`, `Subs`, `Subtitles`, `Soundtrack`, `Sample`).

### Cenário B: legendas pt-BR sem falso positivo
1. **Faixas embutidas primeiro:**
   ```bash
   ffprobe -v error -select_streams s -show_entries stream=index,codec_name:stream_tags=language,title -of compact "<arquivo.mkv>"
   ```
   Releases WEB-DL costumam trazer duas faixas `por`: uma `Forced` (poucos cues) ou de Portugal,
   e outra brasileira completa. Extraia a brasileira completa para `<stem>.pt-BR.srt`.
   **Duas faixas `por` sem título** (pt-BR e pt-PT rotuladas igual): decida pelo vocabulário
   (`você`, `banheiro`, `celular` contra `estás`, `casa de banho`, `telemóvel`), como o
   `sincroniza-legendas.py` faz.
2. **Legendei.NET por CLI:**
   - Se o slug direto redirecionar para espanhol ou não existir, use a busca paginada
     `https://legendei.net/page/<N>/?s=<termo>` com `User-Agent: Mozilla/5.0`.
   - Descarte páginas `[PT]` / `-pt` quando houver versão brasileira (sem sufixo, `-pb` ou
     `_pob`) e confira as primeiras falas (`você`/`está` contra `tu`/`estás`/`contigo`).
   - Três padrões de link no HTML: `https://legendei.net/?dl_id=<n>` (`dl_id=`),
     `https://legendei.net/wp-content/themes/simple-grid/zip-attachments.php?post_id=<n>`
     (`postid-<n>`) e `<url_da_pagina>?download=<n>` (`wp-attachments`). A mesma temporada pode
     misturar os padrões entre episódios.
   - Confira o binário com `file -b` (srt solto, zip, rar ou zip aninhado: `7z x`), converta
     Windows-1252 / ISO-8859-1 para UTF-8 (tirando o BOM) e use `/usr/bin/grep` no texto cru.

### Cenário C: sincronia sub-milissegundo
1. **Referência por legenda embutida (`subrip` inglesa, sem `Forced`/`SDH`):** alinhe com
   `uvx ffsubsync en.srt -i "<arq>.pt-BR.srt" -o "<arq>.pt-BR.srt"`, meça a mediana de
   `(inicio_pt - inicio_en_mais_proximo)` com `|diff| < 3 s` e desloque tudo em `-mediana`.
   Isso tira o resíduo de ~100 ms do `ffsubsync` e crava **mediana = 0,000 s** em todos os blocos
   de 10 minutos. O `scripts/sincroniza-legendas.py` faz os dois passos.
2. **Deriva linear:** se a mediana muda ao longo do arquivo (exemplo medido: −0,2 s no início e
   +0,1 a +0,2 s no fim), um deslocamento único não resolve. Ajuste linear (`a·t + b`) nos
   tempos e depois o shift mediano; confira por bloco de 10 min.
3. **Referência por áudio (VAD) sem `subrip` embutida** (só `hdmv_pgs_subtitle` de BluRay REMUX,
   ou nenhuma):
   ```bash
   uvx ffsubsync "<video.mkv>" -i "<arq>.pt-BR.srt" -o "<arq>.pt-BR.srt" --start-seconds 60 --max-offset-seconds 30
   ```
   Em arquivo ainda baixando, rode sobre um WAV do trecho já gravado
   (`ffmpeg -t 1800 -i <mkv> -map 0:a:0 -ac 1 -ar 16000 a.wav`).

### Cenário D: recap, abertura e créditos (`.vinhetas.json`)
1. **Abertura (`scripts/vinhetas.py <pasta>`):** acha o tema por correlação espectral entre
   episódios e protege o diálogo: se a última fala da cena pré-abertura invade a música,
   `inicio = fim_da_fala + 0,5 s`; se há fala antes do fim, `fim = inicio_da_fala - 0,3 s`.
   Sem tema comum entre os episódios, nada é pulado no início.
2. **Créditos:**
   - Música de encerramento igual na temporada: `vinhetas.py` preenche `"creditos"`.
   - Música diferente por episódio (`vinhetas.py` mostra `créditos -`): o script cai no
     `blackdetect` só de keyframes nos 7 min finais (~40 a 80x tempo real):
     ```bash
     ffmpeg -threads 2 -skip_frame nokey -ss <dur-420> -i "<mkv>" -vf "scale=480:-2,blackdetect=d=8:pix_th=0.10" -an -f null -
     ```
     e fixa `creditos = round(max(inicio_maior_preto, fim_ultima_fala + 0.5), 1)`.
   - **Canção final com letra legendada em itálico sem `♪`:** conta como fala e empurra o ponto
     de créditos. O `vinhetas.py` descarta uma sequência final de 4 ou mais cues só em itálico;
     se ainda assim errar, grave à mão o primeiro preto longo depois da última fala real.
3. **Recapitulação (`scripts/recap.py <pasta> <ep_inicial>`):** acha falas repetidas de
   episódios anteriores nos primeiros 5 min e grava `"recap": [0.0, fim]`.
   - **E01 de temporada 2 em diante:** recapitula a temporada anterior, ausente da pasta, então
     a busca por repetição dá `0 falas repetidas`. O `recap.py` cai num marcador: cue com
     `Previously on` / `Anteriormente` nos primeiros 25 s, fim no primeiro silêncio de fala
     ≥ 5,5 s com a fala anterior terminando entre 35 e 115 s. Confira os 2 a 3 primeiros minutos da legenda e o corte preto.
   - Releases que abrem com 1 ou 2 falas antes da cartela "Anteriormente" continuam valendo:
     o recap começa em 0.

### Cenário E: reativar torrent depois de limpar o disco
- Com os arquivos apagados e o torrent ainda listado, o `.fastresume` guarda as peças como
  concluídas; `resume` direto cria arquivos esparsos zerados reportados em 100%.
- Remova o torrent junto com os arquivos (`deleteFiles=true`) ou rode `torrents/recheck`
  ("Forçar nova verificação") antes de retomar.
