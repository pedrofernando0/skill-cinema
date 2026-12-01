# Armadilhas conhecidas

Cada uma custou tempo real nesta máquina em 30/08/2026. Organizadas por sintoma, porque é assim que o problema chega.

## "Sem som nenhum. Zero."

### 1. Caminho com `~~/` dentro de um filtro lavfi

**Sintoma:** silêncio absoluto, `pactl list sink-inputs short | wc -l` retorna 0. O sink Bluetooth está conectado, não-mudo e com volume normal. Um tom de teste toca normalmente.

**Causa:** `~~/` é expansão de caminho **do mpv**, aplicada às opções dele. Dentro de `--af=lavfi=[...]` a string vai crua para o libavfilter, que tenta abrir um arquivo literalmente chamado `~~/hrtf/arquivo.sofa`. O grafo falha, e quando um filtro de áudio não constrói o mpv **desabilita a faixa inteira** sem alarde: nenhum erro salta aos olhos no terminal.

**Conserto:** caminho absoluto dentro de lavfi, sem exceção: `$HOME/.config/mpv/hrtf/mit_kemar_normal_pinna.sofa` escrito por extenso. Por isso o `mpv.conf` do repositório traz `@HOME@` nesses caminhos e o `instalar.sh` grava a cópia com o `$HOME` real em vez de criar um symlink.

**Como confirmar rápido:** troque o perfil para `estereo` (`F2` até o fim do ciclo, ou `cinema-perfil estereo`). Se o som voltar, é o grafo de filtros.

### 2. `audio-channels=5.1` com sink Bluetooth

**Sintoma:** o log do mpv mostra `[ao] dropping frame due to pin disconnect`. O stream chega a `state=streaming` e morre.

**Causa:** o fone é estéreo. Pedir 5.1 ao PipeWire faz o link ser derrubado.

**Conserto:** `audio-channels=stereo`. Isso não prejudica a cadeia binaural: os filtros do usuário rodam sobre o áudio decodificado, **antes** da conversão para o formato de saída, então o `pan` e o `sofalizer` continuam recebendo os seis canais reais.

### 3. Editou a configuração mas o player já estava aberto

**Sintoma:** a correção "não funcionou".

**Causa:** o mpv lê `mpv.conf` só na inicialização.

**Conserto:** comparar `ps -o lstart= -p <pid>` com `stat -c '%y' mpv.conf` antes de qualquer outra hipótese. Se o arquivo é mais novo, reinicie e pare de investigar.

## "A imagem está travando / caindo FPS"

### 4. Cópia de quadro entre GPUs (PRIME)

**Sintoma:** nas estatísticas (`i`): `Dropped Frames: 0` mas `Delayed` na casa dos milhares, `Refresh Rate` estimado bem abaixo do nominal (44 Hz medidos contra 60 Hz), `VSync Jitter` acima de 0,5.

**Leitura correta:** nada sendo descartado com muita coisa atrasada não é falta de potência nem falha de decodificação. É o caminho até a tela que não vaza rápido o bastante.

**Causa:** a HDMI pertence à NVIDIA, mas o GNOME compõe na Intel. Cada quadro 4K atravessa o PCIe entre as duas.

**Conserto da época:** `vo=dmabuf-wayland,gpu-next`, em que o mpv para de renderizar e entrega o quadro decodificado direto ao compositor, que pode mandá-lo ao scanout. Somado a `tv-modo so-tv`, que tira o painel do notebook da conta. **Substituído depois** por `vo=gpu-next` com `blend-subtitles=yes` (armadilha 6): o dmabuf causava o piscar da legenda.

**Se ainda assim não resolver:** `sudo prime-select nvidia` + logout faz a NVIDIA comandar a sessão inteira e elimina a cópia. Custa bateria e exige encerrar a sessão: é decisão do usuário, não faça sem perguntar.

### 5. Forçar render na NVIDIA "porque a HDMI é dela"

**Erro que eu cometi:** exportar `__NV_PRIME_RENDER_OFFLOAD=1` no launcher parece certo, já que a saída física é da NVIDIA. Na prática piora: o mpv renderiza na NVIDIA, o compositor está na Intel, e o quadro passa a fazer o caminho de ida e volta. Não use.

## "A tela fica saindo e voltando, tipo um F11 involuntário"

### 6. Subsuperfície da legenda alternando o scanout direto  ← CAUSA REAL

**Sintoma:** a imagem some e volta durante a série, de forma irregular, acompanhando o ritmo dos diálogos.

**Causa:** com `vo=dmabuf-wayland`, o mpv desenha a legenda numa **subsuperfície separada** da do vídeo. Quando uma legenda aparece ou some, a janela deixa de ser elegível para *scanout direto* e o compositor troca de caminho de apresentação. Cada troca é um piscar. Numa série com diálogo constante, isso acontece o tempo todo.

**Teste decisivo, 30 segundos:** desligue a legenda (`v`, ou `sub-visibility=false` pelo socket) e assista dois minutos. Se o piscar parar, é isto. Esse teste vale mais que qualquer análise de log: foi assim que se descobriu, depois de duas hipóteses erradas.

**Conserto:** `vo=gpu-next` com `blend-subtitles=yes`. Superfície única, legenda desenhada dentro do próprio quadro de vídeo, nada para o compositor alternar. Medido depois da troca: **0 quadros descartados e 0 atrasados em 20 s**, contra 2594 atrasados antes.

**Custo:** o mpv volta a renderizar o quadro em vez de entregá-lo pronto. Nesta máquina isso não custou nada, porque o vídeo é 3840×1920 num painel 3840×2160: não há reescala. Em conteúdo que exija reescala pesada, reavalie.

### 6b. Ociosidade do GNOME derrubando a HDMI  (hipótese que NÃO era a causa aqui)

Investigada primeiro e descartada: desligar `idle-delay`, `idle-dim` e `idle-activation-enabled` não parou o piscar. Ainda assim vale manter desligado durante a reprodução, porque o mpv no flatpak/Wayland de fato **não** registra inibidor (`GetInhibitors` volta vazio) e num filme longo sem toque no teclado a tela apagaria de verdade.

O `cinema` já cuida disso: desliga ao começar, restaura ao sair via `trap`. Os valores originais ficam em `~/.config/cinema-idle-backup` (`300 / true / true`). Se mexer neles ao vivo, atualize o arquivo também: senão o script "restaura" os valores desligados e a máquina fica assim de vez. `lock-enabled` permanece ligado e não deve ser tocado.

**Lição de método:** o intervalo distingue as duas causas. Regular de ~5 min aponta para temporizador de ociosidade. Irregular e acompanhando os diálogos aponta para a legenda.

### 6c. Energia da dGPU  (também descartada)

A NVIDIA está com `DynamicPowerManagement: 2` e é dona da HDMI, então suspender o chip derrubaria o link. Mas `runtime_suspended_time` ficou fixo em 0 em duas amostras: ela não suspende. Verificar assim antes de acusar:
```bash
P=/sys/bus/pci/devices/0000:01:00.0/power
cat $P/runtime_status; cat $P/runtime_suspended_time; sleep 6; cat $P/runtime_suspended_time
```

## "As assertivas do GNOME no journal"

### 7. `meta_display_get_monitor_in_fullscreen: assertion failed`

Aparece quando o mpv pede tela cheia num índice de monitor que não existe, tipicamente por `--fs-screen-name` apontando para uma saída que não está ativa naquele momento. O lançador atual não passa esse argumento: o mpv abre em tela cheia no monitor onde a janela nasce, o que basta. Se a assertiva voltar, procure quem reintroduziu o `--fs-screen-name`.

## "A legenda não aparece"

### 8. Release 4K só tem legenda em inglês

Quando o release 4K não traz legenda em português mas existe um release 1080p com faixa `Brazilian` embutida, extraia-a e grave ao lado de cada `.mkv` 4K com sufixo `.pt-BR.srt`. O `sub-auto=fuzzy` as encontra pelo nome e o `slang=pt-BR,pt,por,eng` faz elas ganharem das duas faixas em inglês embutidas.

Se um episódio novo aparecer sem legenda, extraia com o mesmo padrão:
```bash
ffprobe -v error -select_streams s -show_entries stream=index:stream_tags=language,title \
  -of csv=p=0 "<arquivo-1080p>" | grep -i brasileiro     # descobre o índice
ffmpeg -i "<arquivo-1080p>" -map 0:<idx> -c:s srt "<arquivo-4k-sem-extensao>.pt-BR.srt"
```

**Verificar ao vivo:** consultar `track-list` pelo socket e conferir `selected=True` na faixa `pt-BR`.

## Ambiente

### 9. O `python3` do PATH não tem `gi`

O `mise` instala um Python próprio que sombreia o do sistema. Scripts que falam DBus com o Mutter (como o `tv-modo`) precisam do shebang `#!/usr/bin/python3` explícito.

### 10. O flatpak monta a home como somente-leitura

`filesystems=host:ro`. O mpv lê os vídeos e o SOFA sem problema, mas **não consegue escrever** em `$HOME`. Logs vão para `/tmp`. O `XDG_CACHE_HOME` também é redirecionado para `~/.var/app/io.mpv.Mpv/cache/`, então um `--log-file=$HOME/.cache/algo.log` some sem erro.

### 11. O "retomar depois" restaurando faixa e visibilidade de legenda

**Sintoma:** você reinicia o player e a legenda volta em inglês, ou invisível, apesar da configuração correta.

**Causa:** `save-position-on-quit` salva muito mais que a posição: inclui `sid`, `sub-visibility`, `aid` e até `af`. Se a sessão anterior terminou com a legenda desligada (por exemplo, durante um teste de diagnóstico), esse estado volta e vence a configuração.

**Conserto:** `watch-later-options-remove=sub-visibility,sid,aid,vid,af`. Estados já contaminados ficam em `~/.var/app/io.mpv.Mpv/.local/state/mpv/watch_later/` (um arquivo por mídia, nome = MD5 do caminho; ver armadilha 22): apague o da mídia afetada.

### 12. `pan=5.1` em mídia estéreo

Em mídias variadas: a cadeia binaural referencia FC, LFE, SL e SR, que não existem num arquivo estéreo. Prefixar `aformat=channel_layouts=5.1` é inofensivo em 5.1 real e evita o grafo quebrado, que produziria de novo o silêncio total da armadilha 1.

### 13. `pkill -f mpv-bin` mata o próprio shell

A linha de comando do bash que executa o `pkill` contém a string procurada. Use `pkill -o -x mpv-bin` ou mate por PID.

### 14. Trocar perfil de codec Bluetooth e o mpv "ficar mudo"

Ao trocar o perfil de um card Bluetooth (`pactl set-card-profile`), o sink é **destruído e recriado com índice novo**. O PipeWire arrasta o fluxo do mpv para o sink novo (isso funciona) mas duas coisas merecem checagem antes de concluir que o codec é o culpado:

**O mpv pode ter sido pausado.** Aconteceu de fato: o áudio sumiu, o player foi pausado, e depois de reverter o codec continuava sem som porque estava parado. `pause` diz a verdade, e a prova real é comparar `time-pos` com 5 segundos de intervalo. Se não avançou, não é áudio, é reprodução.

```bash
S=/tmp/mpv-cinema.sock
echo '{"command":["get_property","pause"]}' | socat - $S
echo '{"command":["set_property","pause",false]}' | socat - $S
pactl list sinks short | grep bluez   # RUNNING = audio fluindo; SUSPENDED = nada saindo
```

**O destino padrão pode ter migrado para a HDMI** quando o sink antigo morreu. Ver armadilha 15.

O sinal de saúde é o par: sink em `RUNNING` **e** `time-pos` avançando na mesma proporção do tempo real.

### 15. `keybind` via IPC com um grafo lavfi inline

**Sintoma:** as teclas de perfil param de responder. Uma delas funciona (a que não tem grafo), as outras não fazem nada.

**Causa:** o mpv usa `;` para separar comandos, e um grafo lavfi com `asplit`/`amix` **contém `;`** entre os ramos. `keybind <tecla> "set af lavfi=[...;...;...]"` vira vários comandos truncados.

**Agravante:** o `keybind` responde `success` mesmo assim. Ele confirma que a tecla foi vinculada, não que o comando vinculado faz sentido. Nunca aceite `success` como prova de que funcionou: teste o efeito.

**Conserto:** não vincule grafos inline. Grave o perfil no `mpv.conf` e reinicie. Se precisar mesmo de um grafo com espaços, troque `weights=1 0.5` do `amix` por `volume=0.5` no ramo molhado: mesmo efeito, sem espaço. O `;` não tem contorno.

**Como verificar de verdade que um perfil funciona:**
```bash
S=/tmp/mpv-cinema.sock
for p in surround-amplo-48k noite estereo; do
  echo "{\"command\":[\"apply-profile\",\"$p\"]}" | socat - $S >/dev/null; sleep 1
  echo -n "$p -> "; echo '{"command":["get_property","af"]}' | socat - $S
done
```
`apply-profile` é exatamente o que as teclas disparam. Se ele funciona, a tecla funciona.

### 16. Viés de volume ao comparar cadeias de áudio

Uma cadeia 4 dB mais alta soa melhor num A/B **toda vez**, independente de qualidade. Antes de pedir julgamento ao usuário, case o nível médio com a referência:

```bash
ffmpeg -nostats -ss 1200 -t 25 -i "$F" -map 0:a:0 -filter_complex "<cadeia>,volumedetect[o]" -map "[o]" -f null - 2>&1 | grep -E "mean_volume|max_volume"
```
Ajuste com `volume=<n>dB` no fim até a diferença ficar abaixo de 0,5 dB. Só então peça a opinião.

Cuidado: o downmix padrão do mpv é **normalizado**, e somar `FL+0.707*FC` na mão dá ~4 dB a mais que o downmix nativo. Os coeficientes fiéis são `0.5*FL+0.354*FC`.

### 17. Filtro de vídeo `lavfi` não funciona sob `hwdec=vulkan`, e falha em silêncio

**Esta é a armadilha mais cara do catálogo, porque tudo indica sucesso.**

Descoberto em 31/08/2026 ao tentar montar perfis de cor com `colorbalance` / `vibrance`. O que se vê de fora:

- `vf set lavfi=[...]` pelo socket responde `{"error":"success"}`;
- a propriedade `vf` lista o filtro com `"enabled":true`;
- `frame-drop-count` e `decoder-frame-drop-count` seguem em **0**;
- e a imagem **não muda absolutamente nada**.

O que está no log:

```
[v][vf] [lavfi] 3840x1920 vulkan[p010] bt.709/.../limited/display ...
[f][lavfi] failed to configure the filter graph
[e][vf] Disabling filter lavfi.00 because it has failed.
```

O decodificador entrega quadros `vulkan[p010]` que vivem na GPU; o libavfilter só trabalha com quadros na memória do sistema. O grafo não configura, o mpv **desabilita o filtro e continua tocando**: sem OSD, sem erro no socket, sem quadro perdido.

**Consequência prática:** todo filtro de vídeo lavfi está fora nesta máquina. Para mexer em cor ou imagem sobram dois caminhos, ambos na GPU e ambos de graça:

1. **Equalizador embutido**: `gamma`, `brightness`, `contrast`, `saturation`, `hue`. É o que o perfil `img-cru` usa.
2. **Shader GLSL de usuário**: `glsl-shaders`, roda no `gpu-next` via libplacebo. É o que os perfis de cor `cor-*` usam.

**Como verificar um shader de verdade** (o retorno do socket não serve, ver acima). Olhe o log:

```bash
L=$(wc -l < /tmp/mpv-cinema.log)
echo '{"command":["set_property","glsl-shaders","/caminho/x.glsl"]}' | socat - /tmp/mpv-cinema.sock
sleep 2
tail -n +$((L+1)) /tmp/mpv-cinema.log | grep -E "Loaded user shader|compile status|^\[[^]]*\]\[(e|f)\]"
```

Quer dizer que carregou: `Loaded user shader` mais `shaderc compile status 'success' (0 errors, 0 warnings)`, e **nenhuma** linha de nível `[e]` ou `[f]`.

### 18. `screenshot-to-file` volta preto sob `hwdec=vulkan`

Corolário da 17, e atrapalha justamente quem está tentando verificar a 17. Com o decodificador em vulkan, `screenshot-to-file <arquivo> video` grava um PNG do tamanho certo e **quase todo preto**: a leitura de volta da GPU não acontece. Dois screenshots tirados com e sem filtro saem idênticos, o que parece provar que o filtro não fez nada, quando na verdade não prova nada.

Para comparar pixel a pixel, use `ffmpeg` sobre o arquivo, fora do player. Para verificar o que o player está fazendo, use o log.

### 19. Um perfil com `glsl-shaders=` não limpa a lista

Medido em 31/08/2026 numa instância headless. Um perfil assim:

```
[cor-cru]
glsl-shaders=
```

deixa a propriedade em `[""]` (uma lista com uma string vazia), não em `[]`. O jeito que zera de verdade é o comando, não o perfil:

```
change-list glsl-shaders clr ""
```

É por isso que **o item `cru` do eixo imagem limpa o shader com `change-list`**, não com `apply-profile`, e por isso `cinema-perfil cor-cru` trata esse caso à parte.

**Como testar mudança de configuração sem tocar na sessão em uso:** suba uma instância headless com a mesma configuração, teste ali e mate.

```bash
SOCK=/tmp/mpv-teste.sock; rm -f $SOCK
flatpak run io.mpv.Mpv --idle=yes --vo=null --ao=null --really-quiet --input-ipc-server=$SOCK &
# ... apply-profile, get_property ...
echo '{"command":["quit"]}' | socat - $SOCK
```

Vale para qualquer dúvida de parsing de configuração ou de perfil. Não substitui o reinício quando a pergunta é sobre o que está tocando na TV.

### 20. Screenshot 4K aparece com 0 bytes: não falhou, está escrevendo

Medido em 01/09/2026. `screenshot` num quadro 4K gera um PNG **rgba64 de ~40 MB**, e o mpv
leva **~7 segundos** para terminar de escrever. Nesse intervalo o arquivo já existe com
tamanho zero, e um `ls` logo depois do comando parece dizer que o screenshot falhou.

```bash
# errado: le antes de terminar
echo '{"command":["screenshot","subtitles"]}' | socat - $S; ls -la "$DIR"

# certo: espera o arquivo parar de crescer
until [ -s "$OUT" ] && ! fuser "$OUT" 2>/dev/null; do sleep 1; done
```

Use `screenshot subtitles` (ou `window`) quando quiser medir o que o **VO** produziu:
`deband`, `glsl-shaders`, equalizador. `screenshot video` pega o quadro decodificado antes
do VO e não mostra nada disso.

### 21. Outro player no mesmo fone

Em 01/09/2026 havia um **VLC aberto no mesmo arquivo**, com um sink-input 5.1 apontando
para o mesmo destino Bluetooth do mpv. Os dois teriam tocado somados, e o sintoma ("som
estranho", "eco") não parece nada com a causa.

```bash
pactl list sink-inputs | grep -E "Entrada do destino|application.name"
```

Mais de um `application.name` no mesmo destino é a resposta. **Não mate o processo do usuário
sem perguntar**: pode ser algo deixado aberto de propósito.

### 22. `panscan` sobrevive no `watch_later`

O `watch-later-options-remove` do `mpv.conf` limpa `sub-visibility,sid,aid,vid,af`, mas
**não** limpa `panscan`. Um `panscan=0.1` residual num arquivo de retomada corta ~5% das
bordas em silêncio, e o sintoma ("está cortando a imagem") não aponta para o watch_later.
Se aparecer corte inexplicado, leia o arquivo de retomada antes de investigar geometria:

```bash
cat ~/.var/app/io.mpv.Mpv/.local/state/mpv/watch_later/$(printf '%s' "$ARQ" | md5sum | cut -d' ' -f1 | tr 'a-f' 'A-F')
```

### 23. Sincronia labial: NÃO invente problema

**Verificado com o usuário em 01/09/2026, assistindo: com `audio-delay=0` não há delay
perceptível** neste caminho (mpv flatpak → PipeWire → LDAC). A afirmação antiga de que o
resíduo típico ficava entre 0,15 e 0,25 s **não se sustentou**: o PipeWire compensa a
latência do Bluetooth sozinho.

Fatos que continuam valendo, sem a conclusão errada em cima deles: o `watch_later` não
guarda `audio-delay`, e o sink reporta `Latência: 0 useg`. **Nada disso é sintoma.** Só
mexa em `audio-delay` se **o usuário** disser que está fora de sincronia; a correção é
`Ctrl+←/→`, 25 ms por passo.

Lição mais geral, que já custou tempo aqui: **um valor em zero não é um defeito por si
só.** O usuário reclamou de "perder tempo com esse tipo de coisa trivial", e estava certo.

### 24. `sub-pos=100` encosta a legenda na borda

O padrão daqui é `sub-pos` no fundo absoluto. Em material **com barras** (2:1 ou 2,39:1) a
legenda cai dentro da barra preta e fica confortável. Em material **16:9 nativo**
não há barra: a legenda encosta na borda da imagem e fica exposta ao overscan da TV, que pode
comê-la.

Confira o overscan com o padrão `05-geometria.mkv` (`calibrar 5`): a moldura branca fina tem
de aparecer inteira nos quatro lados. Se não aparecer, ou desligue o overscan na TV, ou suba
a legenda:

```bash
echo '{"command":["set_property","sub-pos",95]}' | socat - /tmp/mpv-cinema.sock
```

### 25. 🔴 `pan` com nomes `SL`/`SR` depois de `aformat=channel_layouts=5.1` = SILÊNCIO

**Descoberto em 01/09/2026. Estava ativo desde que a cadeia foi escrita, e invalidou meses
de conclusões.**

No ffmpeg, o layout **`5.1` nomeia os traseiros `BL`/`BR`** (back); é o **`5.1(side)`** que os
chama de `SL`/`SR`. O ramo molhado da cadeia fazia:

```
aformat=channel_layouts=5.1,...,pan=5.1|...|c4=SL|c5=SR
```

`SL` e `SR` **não existem** no layout `5.1` → o `pan` entrega silêncio, **sem erro nenhum**.
O `sofalizer` convolve silêncio, o `amix` soma silêncio, e o player toca normalmente.

Medido, renderizando 20 s e subtraindo em numpy:

| | contribuição do ramo molhado |
|---|---|
| `c4=SL\|c5=SR` (como estava) | **−85,0 dB: 54 dB abaixo do sinal, inaudível** |
| `c4=c4\|c5=c5` (índices) | −60,6 dB: 29,7 dB abaixo, audível |

**Consequência:** `surround`, `largo` e `largo48` entregavam o downmix seco + ganho. Nunca
houve surround binaural.

**Isso explica retroativamente todas as anomalias que a skill tinha registrado com a
explicação errada:**

| Observação | Explicação que estava escrita | Explicação real |
|---|---|---|
| "`largo` sem o ganho final = −30,7 dB = igual ao `cru`" | "SL/SR são baixos, somá-los quase não muda a média" | **É** o `cru` |
| "`largo` e `largo48` dão os dois −29,0 dB" | "níveis casados, a diferença é timbre" | São o mesmo sinal |
| O usuário escolheu `largo` sobre `cru` (31/08) | preferiu a espacialidade | preferiu **1,7 dB a mais** |
| O usuário escolheu `largo48` sobre `largo` (01/09) | preferiu o HRTF sem reamostragem | escolheu entre **arquivos idênticos** |

**Conserto APLICADO em 01/09/2026** (aprovado pelo usuário): trocar os nomes por índices nas
**quatro** ocorrências do `mpv.conf` (o `af=` global + os três perfis). Verificado por
medição: o ramo molhado saiu da assinatura de silêncio (−91 dB) para ~−55 dB, e o nível
global não mudou: A/B honesto sem recasar. Na mesma medição apareceu a **armadilha 27**
(ganhos de SOFA). Junto, os perfis foram renomeados: `largo48`→`surround-amplo-48k`,
`largo`→`surround-amplo`, `surround`→`surround-suave`, `cru`→`estereo`.

```
pan=5.1|c0=0*c0|c1=0*c1|c2=0*c2|c3=0*c3|c4=c4|c5=c5
```

Os níveis globais RMS são praticamente iguais (−30,93 vs −30,92 dB), então **o A/B é honesto
sem recasar nível**: a diferença é espacialidade pura.

**A lição que generaliza:** um filtro que recebe canal inexistente **não avisa**. Toda vez que
mexer em `pan`, meça o ramo isolado com `volumedetect`. `mean = max = −91,0 dB` é a assinatura
de silêncio digital, e foi o que denunciou isto.

### 26. Material a 24,000 fps exatos não casa com 23,976 Hz

`r_frame_rate=24/1` (24,000) é diferente de `24000/1001` (23,976). A diferença é 0,1%: a TV
descarta ou repete **1 quadro a cada ~42 s**, e isso aparece em panorâmica.

Esta TV **não tem 24,000 Hz**: só 60 · 59,94 · 50 · 29,97 · 25 · 23,976. As opções, nenhuma
grátis:

| | Custo |
|---|---|
| 23,976 Hz | 1 salto a cada ~42 s |
| 60 Hz | 24,000 divide 60 exatamente → pulldown 3:2 **regular**, judder constante mas previsível |

Confira com `ffprobe ... -show_entries stream=r_frame_rate` antes de escolher a taxa.
**Não presuma 23,976 só porque é cinema.**

### 27. SOFAs diferentes têm ganhos muito diferentes, e nada avisa

Descoberto em 01/09/2026, mensurável só depois do conserto da armadilha 25 (antes, o ramo
molhado estava mudo). Mesmo trecho de referência (1200 s, 25 s), ramo molhado sozinho,
`volume=0.7`:

| SOFA | mean do ramo molhado |
|---|---|
| MIT KEMAR | −54,9 dB |
| SADIE II KEMAR | **−30,9 dB: 24 dB mais alto** |

Na cadeia completa a diferença encolhe (o ramo seco domina), mas segue inaceitável:
−28,8 dB (MIT) vs −24,4 dB (SADIE): muito além do viés de 0,5 dB da armadilha 16.

**Conserto aplicado:** `gain=-20` no `sofalizer` do perfil SADIE. É o piso do filtro
(faixa −20 a +40 dB), então sobram ~4 dB que aparecem como um surround ligeiramente mais
largo; o nível final casou em −28,4 vs −28,8 dB.

**A lição:** ao trocar de SOFA, meça o ramo molhado sozinho com `volumedetect` ANTES de
pedir opinião: ganho diferente entre arquivos é regra, não exceção, e o mais alto vence
o A/B ("soa melhor").

### 28. Reprodução de 4K HEVC 10-bit em player genérico (VLC) com FPS derrapando a cada 1–2s

**Sintoma:** O vídeo parece fluir por algumas centenas de milissegundos, mas sofre micro-travamentos e quedas bruscas de FPS a cada 1 a 2 segundos de forma periódica ("derrapando").

**Causa:** No VLC 3.0 sob Wayland com arquitetura híbrida PRIME (Intel compõe a sessão e NVIDIA controla a HDMI física), a decodificação de 4K HEVC 10-bit (`yuv420p10le`) cai para a CPU em software (com 0% de uso de GPU no `nvidia-smi`). O VLC 3.0 não sincroniza a apresentação de quadros com o scanout do compositor Wayland (`presentation-time` / `video-sync=audio`). Os quadros decodificados em rajada acumulam no buffer de vídeo e, quando há o menor desvio em relação ao relógio de áudio do PipeWire/Bluetooth, o player descarta vários quadros de uma só vez para recuperar a sincronia.

**Diagnóstico rápido:**
1. Conferir quem está tocando a mídia:
   ```bash
   ps -ef | grep -E "vlc|mpv"
   ```
2. Confirmar ausência de hardware offload no VLC (`nvidia-smi` com 0% GPU para o processo).

**Conserto:**
1. Resgatar a posição exata de reprodução no VLC antes de fechá-lo (via DBus MPRIS, em microssegundos):
   ```bash
   POS_US=$(gdbus call --session --dest org.mpris.MediaPlayer2.vlc --object-path /org/mpris/MediaPlayer2 --method org.freedesktop.DBus.Properties.Get org.mpris.MediaPlayer2.Player Position | grep -o '[0-9]\+')
   POS_S=$((POS_US / 1000000))
   ```
2. Encerrar o VLC: `pkill -x vlc` ou `kill -TERM <pid>`.
3. Abrir a mídia pelo launcher otimizado do setup:
   ```bash
   cinema "<pasta_ou_arquivo>"
   ```
4. Pular imediatamente para o timestamp resgatado via socket:
   ```bash
   echo "{\"command\":[\"seek\",$POS_S,\"absolute\"]}" | socat - /tmp/mpv-cinema.sock
   ```
5. Conferir que o mpv está rodando com `hwdec-current=vulkan`, `frame-drop-count=0`, `decoder-frame-drop-count=0`, `vo-delayed-frame-count=0` e áudio binaural ativo.

### 29. Dessincronia sistemática entre legenda externa e o release de vídeo

**Sintoma:** O diálogo dos atores começa e a legenda surge segundos antes ou depois, mantendo o descompasso constante ao longo de todo o filme ou episódio.

**Causa:** Diferença de cortes de montagem ou duração das vinhetas de distribuidora entre a fonte da legenda (ex: WEB-DL de streaming) e o release de vídeo em reprodução (ex: master físico BluRay ou rip remasterizado com introdução expandida).

**Procedimento de sincronização automática via VAD (Voice Activity Detection):**
Em vez de adivinhar o atraso manualmente ou fazer tentativa e erro, utilize alinhamento acústico automatizado correlacionando as falas da legenda contra o canal de voz do áudio da mídia:
```bash
uvx ffsubsync "<video.mkv>" -i "<legenda.srt>" -o "<legenda_sincronizada.srt>" --start-seconds 60 --max-offset-seconds 30
```
- `--start-seconds 60`: ignora vinhetas e logotipos mudos iniciais, evitando que a correlação trave na borda do silêncio inicial.
- `--max-offset-seconds 30`: permite buscar e compensar desvios de até ±30 segundos decorrentes de vinhetas ausentes ou inseridas.

**Recarregar no player ao vivo sem reiniciar:**
```bash
echo '{"command":["set_property","sub-delay",0.0]}' | socat - /tmp/mpv-cinema.sock
echo '{"command":["sub-reload"]}' | socat - /tmp/mpv-cinema.sock
```

### 30. Armadilhas na obtenção automatizada de legendas por CLI

**Sintoma:** O comando `curl` baixa um arquivo `.zip` corrompido que não descompacta, a API rejeita a requisição com código 403, ou os acentos na tela viram caracteres ilegíveis (``).

**Causas e diagnósticos por plataforma:**
1. **YIFY Subtitles (Cloudflare Managed Challenge):**
   - *Problema:* O endpoint de download direto de arquivos `.zip` é protegido por WAF do Cloudflare, devolvendo um HTML de desafio anti-bot (`Just a moment...`) de código 200 em vez do binário ZIP.
   - *Regra:* Não utilize requisições automatizadas sem browser headless para este domínio; o `unzip` falhará com erro de assinatura de diretório central.
2. **OpenSubtitles API v1 (403 Forbidden):**
   - *Problema:* Endpoints públicos da API REST bloqueiam qualquer consumo de serviço sem cabeçalho de aplicação (`Api-Key`).
   - *Regra:* Não utilize para automação anônima sem credenciais registradas.
3. **Legendei.NET (Funcionamento consistente via CLI):**
   - *Funcionamento:* Páginas de download com URLs do tipo `?download=<id>` entregam o arquivo ZIP diretamente via `curl -s -L -A "Mozilla/5.0"`, com legendas fiéis de grupos conceituados (ex: Art Subs).
4. **Codificação Legacy (Windows-1252 / ISO-8859-1):**
   - *Problema:* Repositórios de legendas em português frequentemente armazenam os arquivos em codificação Windows-1252. No mpv configurado para UTF-8, caracteres como "ç", "ã", "é" quebram.
   - *Regra:* Executar obrigatoriamente `iconv -f WINDOWS-1252 -t UTF-8` antes de mover o arquivo para a pasta da mídia.



### 31. Som volta para os alto-falantes do notebook mesmo com o fone conectado (30/10/2026)

**Sintoma:** o mpv toca em `jamesdsp_sink`, mas o som sai no notebook. Religar à mão com `pw-link` resolve por pouco tempo, e o som volta a cair depois de uma pausa ou de uma troca de faixa.

**Causa:** o JamesDSP recria a saída a cada vez que o fluxo retoma, usando o `AudioOutputDevice` do `application.conf`. Se ele subiu com o Bluetooth desligado, esse campo ficou com o ALSA do notebook. Quem deveria trocar o campo é o `musica-bluetooth-watcher`, mas o `case` dele procurava `sink` e `card` na saída do `pactl subscribe`, e em pt-BR o `pactl` escreve `destino` e `placa`. O vigia nunca disparou.

**Conserto:** `LC_ALL=C pactl subscribe` no vigia. Para resolver na hora: `musica sync`, que regrava o `AudioOutputDevice` e reinicia o JamesDSP.

**Teste:** com o filme tocando, a saída do JamesDSP foi religada à força no ALSA e o volume do fone foi tocado para gerar um evento. Em menos de 8 s o vigia devolveu a saída para `bluez_output.<MAC do intra>.1`.

### 32. Áudio pela TV: mudo com a HDMI como destino padrão (06/11/2026)

**Sintoma:** com o fone desligado, o `cinema` abre o vídeo sem som na TV. O sink da HDMI fica em `SUSPENDED` e o `jamesdsp_sink` em `RUNNING`.

**Causa:** o `cinema` só prevê som no fone. Ele define `jamesdsp_sink` como padrão, e o JamesDSP captura todo fluxo novo do mpv mesmo com `audio-device` e destino padrão na HDMI. A saída do JamesDSP segue presa ao `AudioOutputDevice`, um Bluetooth desligado, e o som morre ali. O perfil padrão também é binaural; para os alto-falantes da TV, use `estereo`.

**Conserto:** `pactl move-sink-input <id> alsa_output.pci-0000_01_00.1.hdmi-stereo`. A mudança cai toda vez que o mpv reabre o áudio, então a sessão precisa de um vigia com `LC_ALL=C pactl subscribe` que refaça a mudança.

**Teste:** `ao-reload` com o vigia ativo. O fluxo voltou à HDMI e o monitor dela mediu pico de -8,1 dB. Sem o vigia, o mesmo comando deixou a TV muda.

**Estado atual (12/11/2026):** o `cinema` trata esse caso sozinho. Sem `bluez_output` e com um
sink HDMI presente, ele troca o perfil padrão para `estereo` (a menos que um perfil tenha sido
pedido), define o sink da HDMI como padrão, não carrega preset no JamesDSP e passa
`--audio-device=pipewire/<sink HDMI>` explícito, porque o WirePlumber lembra o último destino do
mpv. O vigia acima só faz falta para um mpv aberto fora do lançador.
