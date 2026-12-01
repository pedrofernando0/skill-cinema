# Pesquisa: o que a comunidade usa, e o que disso serve aqui

Levantada em 01/09/2026 por um agente de pesquisa, a pedido do usuário. O ambiente foi
**verificado na máquina, não presumido**: mpv v0.41.0 · libplacebo v7.360.1 · FFmpeg n9.0.1
(Flatpak) · GNOME Shell **46.0** · PipeWire **1.0.5** · NVIDIA 595.84, dGPU de notebook 6 GB · TV em
`card2-HDMI-A-2` (**nvidia-drm**, não a Intel) · 3840×2160 @ 23,975 Hz · fone `intra` em LDAC.
Registro datado: as versões de hoje estão em `sistema.md` (o mpv flatpak já é v0.42.0).

Vários itens morreram por medição direta. Estão marcados.

Nota de nomes (01/09/2026): `largo48`→`surround-amplo-48k`, `largo`→`surround-amplo`,
`surround`→`surround-suave`, `cru`→`estereo`; shaders renomeados para `cor-*`. O texto abaixo
usa os nomes da época.

---

## 1. Diálogo e faixa dinâmica: o item de maior ganho

### 1.1 A alavanca que só este setup tem

A cadeia separa FL/FR/FC num ramo seco. Isso permite mexer **só no diálogo**, sem compressor
e sem tocar em dinâmica: a comunidade em geral não tem essa separação.

Os coeficientes `0.5*FL + 0.354*FC` são o downmix ITU-R BS.775 com −6 dB de headroom. A razão
C/L é `0.354/0.5 = 0.707` = **−3 dB, o padrão**. Ou seja: **não há realce de diálogo nenhum
hoje**, está no neutro de fábrica.

| Coef. FC | Diálogo relativo |
|---|---|
| **0.354 (atual)** | **0 dB (padrão ITU)** |
| 0.50 | **+3 dB** |
| 0.595 | +4,5 dB |
| 0.707 | +6 dB (equivale a "Dialogue Level máx." de AVR) |

Alternativa com melhor headroom: **baixar o ramo molhado em 3 dB** em vez de subir o FC.
Mesma razão, sem custo de margem.

É o que o "Center Level" de um receiver faz. Custo zero, reversível, sem processamento
dinâmico.

### 1.2 DRC do próprio stream: existe, mas depende do codec

Verificado nos decoders **deste** FFmpeg:

```
ffmpeg -h decoder=ac3   →  -drc_scale (default 1) | -heavy_compr (default false) | -target_level
ffmpeg -h decoder=aac   →  só -target_level (apenas xHE-AAC)   ← SEM drc_scale
```

- **AC-3 / E-AC-3**: o stream carrega DRC **autorada pelo mixador do filme**.
  `--ad-lavc-o=heavy_compr=1` liga o *heavy compression* da Dolby: o night mode oficial.
  Superior a qualquer compressor cego. Detalhe: o FFmpeg **já aplica `drc_scale=1` por padrão
  em AC-3**; para dinâmica cheia é `--ad-lavc-o=drc_scale=0`, o caminho inverso.
  → **Aplica-se a streams DDP/AC-3 5.1. Não se aplica a streams AAC.**
- **AAC 5.1**: **não há DRC metadata acessível.** Para AAC, filtro é a única saída.

### 1.3 Filtros: o que a comunidade estabeleceu

Referência: [issue #8418 do mpv](https://github.com/mpv-player/mpv/issues/8418), onde um
engenheiro de áudio testou em 20 filmes.

- **`acompressor` sozinho: rejeitado.** "Compressores precisam ser ajustados para o material
  individual (principalmente o `threshold`). Não há como ajustá-lo universalmente." O antigo
  perfil `noite` daqui (`threshold=0.15:ratio=2:makeup=2`) é **defensável** para os números do
  mixagens de crest ~24 dB (threshold −16,5 dBFS pega só os 5 dB de topo), mas é cego ao conteúdo.
- **`loudnorm` em tempo real: descartado** pelo autor: "a janela de análise é curta demais;
  você ouve o farfalhar de folhas altíssimo e o rugido do urso baixo". ⚠️ **Desacordo genuíno**:
  devs do mpv/FFmpeg recomendam na mesma thread.
- **`dynaudnorm`: a escolha da comunidade para tempo real.** "Rides the volume slider", não
  comprime por padrão. Ajuste validado em 20 filmes:
  ```
  af="lowshelf=frequency=100:gain=-2.5,dynaudnorm=compress=27.0:gausssize=53"
  ```
  `compress=27` quase transparente; `gausssize=53` faz a subida de ganho em ~10 s
  (o default 31 sobe rápido e distrai); o `lowshelf` vem **antes** porque grave excessivo
  mascara fala e infla a medida de loudness.
- **`speechnorm`**: feito para fala, mas sem uso maduro documentado em filme. **Experimental.**
- **`dialoguenhance`**: só aceita estéreo e **cria** um centro sintético. Aqui já há FC real.
  **Inútil.**

### 1.4 Ordem sugerida de teste

1. FC `0.354 → 0.50` (ou molhado −3 dB). Nada mais.
2. Se faltar: **EQ de presença só no FC**: `equalizer=f=2200:t=q:w=1.0:g=2.5` no ramo seco.
   Mexe na banda de inteligibilidade (o Speech Intelligibility Index pesa 1–4 kHz) sem embolar
   efeitos e música. Ninguém propõe isso na comunidade porque quase ninguém tem os canais
   separados.
3. `lowshelf=frequency=100:gain=-2.5` no barramento final.
4. Só então `dynaudnorm=compress=27.0:gausssize=53` como perfil "noite".

### 1.5 Protocolo A/B de diálogo: case o nível no trecho ALTO

O erro de 1,7 dB que já aconteceu aqui é **exatamente** o risco, porque a coisa que se muda
*é* nível.

1. Escolha dois trechos: `LOUD` (20–30 s de pico de ação) e `DIAL` (20–30 s de diálogo baixo).
2. **Case o nível no `LOUD`, não no `DIAL`.** Isso isola a *razão diálogo/efeitos* em vez de
   medir quem está mais alto.
   ```bash
   ffmpeg -ss <T_LOUD> -t 30 -i filme.mkv -map 0:a:0 \
     -af "<CADEIA>,ebur128=peak=true" -f null - 2>&1 | tail -20
   ```
   Acrescente `volume=<delta>dB` até os candidatos ficarem **dentro de 0,2 LU**.
3. **Métrica objetiva**: meça o que se quer encolher:
   ```bash
   ffmpeg -ss <T> -t 120 -i filme.mkv -map 0:a:0 \
     -af "<CADEIA>,ebur128=framelog=verbose:peak=true" -f null - 2>&1 \
     | grep -oP 'S:\s*\K-?[0-9.]+' > s.txt
   python3 -c "
   import statistics as st
   v=[float(x) for x in open('s.txt') if float(x)>-70]
   v.sort(); print('S max:',round(v[-1],1),'| S mediana:',round(st.median(v),1),
   '| gap:',round(v[-1]-st.median(v),1),'LU')"
   ```
   **O `gap` é o número.** Se não cai, a cadeia não fez o que promete.
4. **Cego**, com `--osd-level=0`, e **10+ s por candidato** (o `dynaudnorm` leva ~10 s para
   atingir o ganho alvo).

---

## 2. EQ de fone: hipótese correta, bloqueio duro

### 2.1 A evidência de que EQ pesa tanto quanto HRTF

- **Olive & Welti / Harman (AES 144, 2018)**: modelo que prevê preferência de fone **a partir
  da resposta em frequência sozinha**, com correlação de **0,86 a 0,99** entre fone virtual e
  real. Perceptualmente, a resposta em frequência *é* o fone.
  ([AES](https://aes2.org/publications/elibrary-page/?id=19436) ·
  [Acoustics Today](https://acousticstoday.org/wp-content/uploads/2022/03/The-Perception-and-Measurement-of-Headphone-Sound-Quality-What-Do-Listeners-Prefer-Sean-E.-Olive.pdf))
- **Compensação de fone afeta externalização, não só timbre.** Num estudo de preferência de
  HRTF, os HRTFs ouvidos num fone foram julgados "bem externalizados" mais vezes que noutro:
  atribuído à resposta em frequência do fone.
  ([generic headphone compensation](https://www.researchgate.net/publication/332158220_The_effect_of_generic_headphone_compensation_on_binaural_renderings) ·
  [Headphones on HRTF Preference](https://www.academia.edu/145423112/The_Effects_of_Headphones_on_Listener_HRTF_Preference))
- Toda a comunidade binaural trata HpCF como **passo 1**, depois da convolução
  ([ASH-Listening-Set](https://github.com/ShanonPearce/ASH-Listening-Set)).

**Veredito:** a suspeita se sustenta, e por motivo mais forte que "timbre": a resposta do
transdutor entra na mesma conta perceptual que o HRTF. Mas **não há estudo head-to-head**
medindo "EQ vs. troca de HRTF"; a evidência é forte e **indireta**.

### 2.2 O bloqueio: nenhum dos dois fones tem medição publicada

Verificado por listagem direta:

| Base | `supra` | `intra` |
|---|---|---|
| AutoEq, fonte de referência over-ear (522 modelos) | ❌ | - |
| AutoEq, Rtings, Crinacle + 13 fontes | ❌ | ❌ (só outro modelo da mesma linha) |
| ASH HpCFs (1279 modelos) | ❌ (só modelos vizinhos do fabricante) | ❌ |

O pedido de medição do `supra` no AutoEq é de 2022 e nunca foi atendido. **O caminho "baixa o
perfil e aplica" está fechado.**

*Atualização 10/09/2026:* o `supra` passou a usar, com ressalvas, a curva medida de um modelo
irmão do mesmo fabricante (com ANC e pressão maior), e o `intra` ganhou um preset de correção
do transdutor derivado das curvas da skill `musica`. Detalhes em `calibracao.md`, seção Áudio.

### 2.3 O que sobra

1. **O app do fabricante do `intra` tem EQ paramétrico de 10 bandas + personalização por teste
   de audição**, rodando **no fone, antes do DAC**: sem PipeWire, sem latência extra.
2. **`supra`**: o app do fabricante só tem 3 bandas. Sem medição, é chute.
3. ⚠️ **PipeWire aqui é 1.0.5**; o `module-parametric-equalizer` (lê arquivo AutoEq direto) só
   existe a partir do **1.0.6**. Alternativa: EasyEffects (lê presets APO) ou `filter-chain`
   com nós `bq_peaking`.
4. **Ordem**: EQ do fone corrige o transdutor → vai **por último**, no fim da cadeia binaural.
5. ⚠️ **O `intra` é intra-auricular.** As BRIRs do ASH são equalizadas para fone supra/circum-
   aural; há um `Compatibility_Filters` separado para in-ear que **não é opcional**.

---

## 3. HRTF: a maior lacuna conceitual deste setup

### 3.1 MIT KEMAR e SADIE II são **anecóicos**

Os dois são de câmara anecoica: **sem nenhuma reflexão de sala**. A consequência é conhecida:

> "Virtualizadores baseados exclusivamente numa HRTF normalmente **não atingem boa
> externalização nem percepção de distância**. O virtualizador precisa aplicar a reverberação
> da sala **além** das pistas do caminho direto da HRTF."
> Fonte: [Dolby, US20200162835A1](https://patents.google.com/patent/US20200162835A1/en)

**Trocar KEMAR por SADIE é rearranjar cadeiras.** O degrau real é **HRTF → BRIR** (Binaural
*Room* Impulse Response). É a mudança mais estruturante disponível no áudio depois do item 1.

### 3.2 ASH-Listening-Set: pronto, gratuito, Linux

[github.com/ShanonPearce/ASH-Listening-Set](https://github.com/ShanonPearce/ASH-Listening-Set): CC BY-NC-SA.

- `HeSuVi/hrir/` → **60 WAVs de 14 canais, 44,1 kHz** (7 alto-falantes × 2 orelhas), um por
  sala medida
- `HpCFs/` → FIR + Graphic EQ de 127 bandas, 1279+ modelos
- `Compatibility_Filters/` → o filtro para in-ear
- `Pipewire/` → configs de `filter-chain` prontas

### 3.3 Como plugar sem trocar de arquitetura: **testado nesta máquina**

O filtro `headphone` do FFmpeg (não o `sofalizer`) aceita IR multicanal. O agente **validou
que o grafo monta e roda** neste Flatpak, com IR a 44,1 kHz e áudio a 48 kHz:

```
--audio-channels=7.1
--af=lavfi=[amovie=/CAMINHO/ASH_sala.wav,aresample=48000[h];
  [aid1]pan=7.0|c0=c0+0.5*c3|c1=c1+0.5*c3|c2=c2|c3=c4|c4=c5|c5=c6|c6=c7[src];
  [src][h]headphone=map=FL|FR|FC|BL|BR|SL|SR:hrir=multich:gain=-6[out]]
```

Notas que custaram tempo ao agente:
- O filtro exige **≥ 2×N canais** no IR. Com IR de 14 canais dá para mapear no máximo **7**
  alto-falantes → **sem LFE no `map`**; por isso o `pan` dobra o LFE nos frontais a −6 dB.
  (Mapear 8 dá `Number of channels in HRIR stream must be >= 16`.)
- Ordem 7.1 do ffmpeg: `FL FR FC LFE BL BR SL SR`; 7.0: `FL FR FC BL BR SL SR`.
- **`gain=` é obrigatório na prática**: sem ele, `2048 of 2048 samples clipped`. Comece em −6.
- **A ordem de canais do HeSuVi não é a do `map`.** Remap validado:
  ```
  amovie=ASH.wav,pan=14c|c0=c0|c1=c1|c2=c8|c3=c7|c4=c6|c5=c13|c6=c4|c7=c5|c8=c12|c9=c11|c10=c2|c11=c3|c12=c10|c13=c9
  ```
  ([conversor de referência](https://gist.github.com/kode54/2519179722432fc00be57ffb5155715f))

Alternativa não testada: `libpipewire-module-filter-chain` com convolver, usando o diretório
`Pipewire/` do ASH: vale para o sistema inteiro, mas exige sink 7.1 virtual e perde o
controle por perfil.

### 3.4 ⚠️ Tensão de projeto: o FC seco

**Nenhum virtualizador maduro deixa o centro seco.** O preço do FC seco: incoerência tímbrica
(centro seco contra surrounds reverberantes), o diálogo fica **dentro da cabeça** enquanto o
resto sai, e a imagem frontal colapsa. O motivo de HeSuVi/ASH/Dolby manterem inteligibilidade
com o centro processado é justamente **BRIR equalizada em campo difuso + HpCF**.

**Mas o FC seco aqui não é acidente**: foi a resposta ao julgamento do usuário de que o HRTF
deixava o diálogo "afundado". Testar FC-pela-BRIR contra o split atual só faz sentido **depois**
que o item 1 tiver resolvido o nível de diálogo.

### 3.5 Personalização de HRTF: **folclore, para este caso**

- Contra a intuição: **"certos conjuntos de HRTF são preferidos de forma mais geral pelos
  sujeitos do que suas próprias medições individuais"**
  ([SADIE II, avaliação perceptual](https://www.researchgate.net/publication/328480841_A_Perceptual_Evaluation_of_Individual_and_Non-Individual_HRTFs_A_Case_Study_of_the_SADIE_II_Database))
- **Impulcifer** exige **alto-falantes reais + microfones binaurais in-ear**. **Não aplicável.**
- **Sonarworks SoundID** (fotogrametria de orelha) **não gera SOFA nem WAV** para ffmpeg.
  Não acionável no Linux.

### 3.6 Protocolo A/B de BRIR

- **Nivelamento obrigatório**: BRIR adiciona energia reverberante e soa mais alto por
  construção. Compense com `volume=` ou com o `gain=` do filtro até 0,2 LU.
- Teste **3–4 salas**, não uma: a quantidade de reverberação é a variável dominante.
- Trechos: fonte fora de quadro se movendo, e diálogo sobre música.
- Pontue separado: externalização · confusão frente/trás · inteligibilidade · timbre.
  **Nunca "qual é melhor".**

---

## 4. Cor, dithering e anti-banding

### 4.1 ❌ `target-colorspace-hint` é **inerte** nesta máquina

Do log do próprio mpv:
```
[vo/gpu-next/wayland] Compositor doesn't support the wp_color_manager_v1 protocol!
[vo/gpu-next/wayland] Compositor doesn't support the wp_content_type_manager_v1 protocol!
```
O `wp_color_management_v1` só entrou no Mutter no **GNOME 48**; aqui é **46**.
([Phoronix](https://www.phoronix.com/news/GNOME-wp_color_management_v1) ·
[MR !4291](https://gitlab.gnome.org/GNOME/mutter/-/merge_requests/4291))

O mpv fica em passthrough BT.709 e a TV aplica a própria EOTF, que é o certo. Pior: com o
hint ativo, um `--target-trc=bt.1886` explícito **silenciosamente vira `gamma2.2`**
([discussion #17389](https://github.com/mpv-player/mpv/discussions/17389)).

**`--target-trc`, `--target-prim`, `--gamut-mapping-mode`, `--icc-profile-auto`: não mexa.**
Perfil ICC exigiria colorímetro, e para TV o consenso é calibrar a TV, não o player.
**PLACEBO / footgun.**

### 4.2 O deband: a medição estava certa, o conserto é outro

`--deband-grain` tem **default 32** (= `deband_grain 4.0` na libplacebo). A doc é explícita:

> "**Adiciona algum ruído extra à imagem.** Isso ajuda significativamente a mascarar artefatos
> de quantização remanescentes." ([mpv options.rst](https://github.com/mpv-player/mpv/blob/master/DOCS/man/options.rst))

**Os ~19% de ruído HF medidos aqui em 01/09/2026 são exatamente esse parâmetro.** O deband não
estava falhando: estava injetando dither por projeto. Para material **digital**, o conserto
não é desligar:

```
deband=yes
deband-grain=0          # remove o ruído injetado, mantém o alisamento de gradiente
deband-threshold=35     # menos agressivo que o default 48
deband-iterations=1
```

**Em película, mantenha desligado, e agora se sabe por quê:** o grão fotográfico **já é o
dither**, quebra as bandas sozinho. Deband em cima é redundante ou empilha ruído sintético
sobre orgânico. ([doom9](https://forum.doom9.org/archive/index.php/t-182202.html))

**Não existe "anti-banding para material com grão"**: o problema não existe. Se um transfer de
16 mm banda, é porque foi *denoised* na masterização, e aí é deband normal com `grain=0`.

Custo medido nesta GPU: ≈ **0,28 ms/quadro** de 41,7 ms. Irrelevante.

### 4.3 ⚠️ Croma **É** reescalado, mesmo em 4K nativo

A conclusão "4K em painel 4K, sem reescala" vale para **luma** e é **falsa para croma**: vídeo
4:2:0 tem croma em 1920×1080, interpolado para 3840×2160 em **todo** quadro. É o único estágio
de reescala que existe aqui.

Medido nesta dGPU NVIDIA via `vo-passes`, fonte 4K 4:2:0, hwdec=vulkan:

| Upscaler de croma | ms/quadro | do orçamento de 41,7 ms |
|---|---|---|
| default (lanczos): **atual** | 1,58 | 3,8% |
| **CfL_Prediction_Lite** | **1,09** | 2,6%: **mais barato que o atual** |
| JointBilateral | 1,42 | 3,4% |
| CfL_Prediction (completo) | 3,27 | 7,8% |
| `cscale=ewa_lanczossharp` | 8,07 | 19,4% |

São **GLSL shaders**, então funcionam sob `hwdec=vulkan`.
```
glsl-shaders=~~/shaders/CfL_Prediction_Lite.glsl
```
[Artoriuz/glsl-chroma-from-luma-prediction](https://github.com/Artoriuz/glsl-chroma-from-luma-prediction)

⚠️ **Honestidade**: o próprio autor escreve *"eu não recomendaria gastar seus recursos nisso a
menos que você esteja tocando vídeo em resolução nativa e sua GPU não tenha nada melhor a
fazer"*, que é o caso aqui, mas o tom indica ganho pequeno.
([benchmark](https://artoriuz.github.io/blog/mpv_upscaling.html))

📌 **ArtCNN_*_Chroma não serve**: na release v1.6.2 (14/03/2026) os modelos de croma só saem
como **ONNX**, sem GLSL. Só os de luma têm `.glsl`, e luma não é escalado aqui.

### 4.4 `dither-depth`: risco real, não resolvido

A libplacebo escolheu `VK_FORMAT_A2R10G10B10_UNORM_PACK32`: o mpv está fazendo **dither para
10 bits**. Mas:
- O EDID da TV anuncia `DC_30bit`/`DC_36bit`, TMDS 600 MHz; 4K@23,976 RGB 10-bit precisa de
  ~371 MHz. **Cabe.**
- ❌ **Não foi possível verificar se o link HDMI está de fato a 10 bpc.** O conector nvidia-drm
  **não expõe** `max bpc` nem `Broadcast RGB` (o conector Intel expõe `max bpc = 12`).
- O Mutter 46 compõe em 8 bits salvo direct scanout.

**Se algo à jusante trunca 10→8 sem dither, há banding e o dither do mpv não ajudou**: o ruído
de 10 bits vale ¼ de LSB em 8 bits. `--dither-depth=8` é a escolha de risco baixo. ⚠️ Há
anecdotário conflitante.

**`dither=error-diffusion`/`sierra-lite`/`temporal-dither`: PLACEBO.** O `sierra-lite` já é o
default do `--error-diffusion`, ninguém publicou comparação perceptual, e `--temporal-dither`
tem aviso na doc de que **causa flicker em LCD**.

### 4.5 O maior risco de cor: **faixa RGB no HDMI**

O EDID diz `RGB quantization: Selectable (via AVI Q)`, mas várias TVs expõem override manual de
"HDMI Black Level". Se não bater com o que a NVIDIA sinaliza: **pretos esmagados** (fonte full,
TV limited) ou **lavados** (o inverso). É o problema clássico de HTPC e o único item de cor com
potencial de impacto grande.

No Wayland+NVIDIA **não há controle pelo lado do PC** (`Broadcast RGB` não existe no conector).
**O ajuste é na TV.**
([Ubuntu Discourse](https://discourse.ubuntu.com/t/wayland-hdmi-solve-crushed-blacks-change-color-range-to-limited/83744))

📌 **Aqui já existe padrão de teste pronto: `calibrar` → `01-pluge.mkv` e `02-branco.mkv`**
(ver `calibracao.md`). O agente não sabia disso e propôs gerar outro com `drawbox`: **use os
que existem**, que foram autorados em YUV 10-bit lossless e conferidos no round-trip.

### 4.6 Processamento da TV para película: consenso

Filmmaker/Movie · **toda** redução de ruído OFF (Noise Reduction, MPEG NR, "Digital Clean
View") · interpolação OFF · sharpness no **neutro do modelo** (não necessariamente 0: em
vários painéis o 0 borra; costuma ser 50).

> "Grão de película faz parte do filme; não faça nada que o suprima."
> Fonte: [AVS Forum](https://www.avsforum.com/threads/film-grain.3180637/)

MPEG NR é o inimigo específico de transfers de 16/35 mm: confunde grão com ruído de compressão
e produz "wax face".

---

## 5. ❌ Sincronia e cadência: **não mexa**

23,976 exato e sem judder já está. `video-sync=display-resample` seria **regressão de risco**:

- Bug aberto do Mutter: [vsync spikes and mistimed frames (#957)](https://gitlab.gnome.org/GNOME/mutter/-/work_items/957)
  (*"não ocorre com GNOME Xorg, Plasma Wayland ou Sway"*). É específico do Mutter.
- [mpv #10835](https://github.com/mpv-player/mpv/issues/10835) ·
  [#11647](https://github.com/mpv-player/mpv/issues/11647) ·
  [#8431](https://github.com/mpv-player/mpv/issues/8431)
- `interpolation`: seria desligada sozinha: `--interpolation-threshold` default 0,01 e a
  diferença taxa/refresh aqui é ~0,00004. **Inerte por construção.**
- `--vulkan-swap-mode`/`--swapchain-depth`: no Wayland o compositor impõe FIFO. Sem ganho.

**Zero ganho, risco não-nulo.**

---

## 6. Scripts que valeriam

**[thumbfast](https://github.com/po5/thumbfast)** (miniaturas na barra) ·
**[memo](https://github.com/po5/memo)** (histórico recente navegável) ·
**[mpv-sub-select](https://github.com/CogentRedTester/mpv-sub-select)** (regras de legenda mais
expressivas que `slang`+`sub-auto=fuzzy`). uosc/sponsorblock/autoload: irrelevantes aqui.

---

## 7. Lacunas declaradas pelo agente

### Não apurado com evidência decente
- **Profundidade real do link HDMI (8 vs 10 bpc)**: driver NVIDIA não expõe no conector DRM.
- **Se o Mutter 46 faz direct scanout do buffer 10-bit** ou compõe em 8.
- **Qual bit Q a NVIDIA sinaliza** e se casa com o ajuste da TV.
- **Nenhum head-to-head "EQ de fone vs. troca de HRTF"**: a evidência do §2 é indireta.
- **Ranking subjetivo das salas do ASH para cinema**: não existe dado, só anedota de fórum.

### Discutido pela comunidade sem dado, ou com desacordo real
- `dither=fruit` vs `error-diffusion`: folclore; à distância de TV, **placebo**.
- `--temporal-dither`: a doc avisa que causa flicker; **risco líquido negativo**.
- `--target-trc`/`--icc-profile`/`--gamut-mapping-mode` em TV: **placebo e footgun** aqui.
- **`loudnorm` em tempo real: desacordo genuíno**: um engenheiro de áudio chama de "lixo
  inútil" com argumento técnico; devs do mpv/FFmpeg recomendam. O agente pende para o primeiro
  porque o argumento é falsificável, mas registra a divergência.
- **Personalização de HRTF**: muito hype comercial, pouca evidência de ganho consistente.
- **Sharpening (CAS, adaptive-sharpen, KrigBilateral)** para live action em 4K nativo: sem
  reescala de luma, é *criação* de artefato. **Descartado.**

### Só se resolve testando aqui
1. Coeficiente de FC (0.354 → 0.50 vs 0.595), e se torna o compressor desnecessário.
2. `deband-grain=0` + `threshold=35`: **refaça a mesma medição de ruído HF/PSNR já feita**:
   o método existe e é objetivo.
3. `dither-depth=8` vs `auto` em gradiente escuro, no escuro.
4. PLUGE / black level da TV: **use `calibrar`**, não um gerador novo.
5. CfL_Prediction_Lite vs default: **objetivamente comparável**: `screenshot window` com e sem
   o shader no mesmo quadro dá dois PNGs diffáveis. Use quadro com neon ou texto saturado.
6. Qual sala do ASH, e FC-pela-BRIR vs FC-seco.
7. EQ do app do fabricante do `intra`, nivelada.

### Fora de escopo de propósito
Latência Bluetooth (refutada na prática) · posição de legenda/overscan (trivial) · HDR e tone
mapping (conteúdo SDR, e sem `wp_color_manager_v1` seria pior) · filtros lavfi de vídeo
(quebrados sob `hwdec=vulkan`) · upscalers de **luma** (não há reescala de luma) · Impulcifer
(exige caixas físicas) · ASH-Toolset (só binário Windows; o Listening-Set já traz tudo pronto).

---

## 8. Ranking do agente: ganho perceptual por esforço

| # | Ação | Esforço | Ganho | Confiança |
|---|---|---|---|---|
| 1 | **Coef. FC `0.354 → 0.50`** (ou molhado −3 dB) | 1 número | **Alto**: ataca o crest de 24,4 dB sem processar dinâmica | Alta |
| 2 | **`--ad-lavc-o=heavy_compr=1`** em perfil AC-3/E-AC-3 | 1 linha | Alto **nesse codec** | Alta: verificado no ffmpeg local |
| 3 | **BRIR do ASH** no lugar do HRTF anecóico | Baixar + reescrever a cadeia | **Alto**: o degrau que falta para externalização | Alta na mecânica, média no resultado |
| 4 | **`deband-grain=0` + `threshold=35`** em digital; OFF em película | 2 linhas | Médio-alto | Alta |
| 5 | **PLUGE / black level da TV** | 5 min | **0 ou muito alto**: binário | Alta no método |
| 6 | **EQ do app do fabricante do `intra`**, nivelada | 20 min | Médio-alto | Alta na teoria, **sem perfil medido** |
| 7 | **EQ de presença só no FC** | 1 linha | Médio: se o #1 não bastar | Média |
| 8 | **`CfL_Prediction_Lite.glsl`** | 1 arquivo | Baixo, mas **mais barato que o atual** | Alta no custo, baixa no ganho |
| 9 | **`lowshelf=100Hz:-2.5dB`** para sessão de manhã | 1 linha | Baixo-médio | Média |
| 10 | **`--dither-depth=8`** | 1 linha | Baixo ou nulo | Baixa |
| 11 | **`dynaudnorm=compress=27:gausssize=53`** como "noite" | 1 linha | Baixo *se* 1 e 2 funcionarem; plano B | Média-alta |
| - | video-sync/interpolation · target-*/ICC · error-diffusion · temporal-dither · HRTF individual | - | **Zero ou negativo** | Alta |

Sequência sugerida pelo agente: **1 → 4 → 5 → 2 → 6 → 3**, medir de novo, e só então decidir
7/9/11. Os itens 1, 4 e 5 são baratos, reversíveis e independentes; o 3 exige obra e deve vir
**depois** que o diálogo estiver resolvido, senão a BRIR é avaliada com o problema errado na
cabeça.

---

## 9. Leitura crítica do relatório (minha, 01/09/2026): onde eu divirjo

O ranking do §8 é do agente. Ele é bom, mas foi feito **sem saber o que já existe nesta casa**
e sem peso para o histórico de decisões do usuário. Quatro ajustes:

### O achado mais importante não está no topo do ranking dele

**Os dois HRTFs em uso são anecóicos.** Isso explica retroativamente por que toda discussão de
HRTF aqui girou em torno de *timbre* e nunca de *externalização*: com HRTF sem reflexão de
sala, externalização não acontece, e não havia o que ajustar. A escolha entre MIT KEMAR e
SADIE II (inclusive a de 01/09/2026) estava mexendo numa variável de segunda ordem. É uma
correção de modelo mental, mais valiosa que qualquer opção de configuração.

**Mas não conclua que BRIR é obviamente certo para o usuário.** Ele já disse, com todas as
letras, que prefere clareza de diálogo a espacialidade (*"o cru é o melhor perfil de todos"*).
BRIR compra externalização pagando em clareza, exatamente a moeda que ele recusou. Por isso:
**perfil paralelo novo, nunca substituindo o `largo48`**, e só depois de A/B cego e nivelado.
Se ele preferir o atual, isso é resultado válido, não fracasso.

### PLUGE deve ser o primeiro, não o quinto

O agente o colocou em #5 e propôs **gerar** um padrão com `drawbox`. **Aqui já existe
`~/calibracao-tv/01-pluge.mkv`**, autorado em YUV 10-bit lossless, bt709 range limitado, com os
níveis conferidos no round-trip (`calibracao.md`). O padrão do agente seria pior: passa por RGB e
`libx264 -crf 12`, e a quantização mexe justamente nos degraus que o teste existe para medir.

Suba para primeiro porque é o único item que pode estar **estragando todas as obras
silenciosamente**, custa 5 minutos, e a ferramenta já está pronta: `calibrar`.

### `deband-grain=0` merece subir

É o único item **objetivamente verificável sem julgamento subjetivo**: o método de medição de
ruído HF já existe e já foi usado. Fecha um loop que abrimos hoje. Custo 2 linhas, risco zero.
Prefira-o a qualquer item que dependa do ouvido, porque não consome a paciência do usuário.

### `heavy_compr` não é geral: é condicional por codec

O agente listou em #2 sem qualificar. **Não serve para AAC**; serve apenas para AC-3/E-AC-3. Se a próxima obra for AAC, o item é inútil. Deveria virar **perfil condicional
automático** por codec, não decisão manual a cada filme.

### Uma hipótese minha que caiu

Eu havia sugerido a EQ de fone como o maior ganho não explorado, imaginando AutoEq. **Nenhum
dos dois fones tem medição publicada em nenhuma base**: o caminho corretivo está fechado, e o
que sobra é o EQ por teste de audição do app do fabricante, que é preferência, não correção. O ganho
esperado é bem menor do que eu supunha. Rebaixe.

### Sequência que eu seguiria

1. **PLUGE / black level**: 5 min, ferramenta pronta, pode estar afetando tudo
2. **`deband-grain=0`**: verificável por medição, sem consumir julgamento do usuário
3. **Coef. FC `0.354 → 0.50`**: o maior ganho de áudio, 1 número, mas precisa do ouvido do usuário
4. **BRIR do ASH como perfil paralelo**: o degrau conceitual, sem substituir nada
5. CfL_Prediction_Lite junto de alguma outra mexida, nunca sozinho
6. Resto conforme o §8

Os itens 1 e 2 não pedem opinião do usuário: são medição. Faça-os primeiro para chegar no item 3
com o terreno limpo.

**Fechado com o usuário em 01/09/2026:** ele concordou com esta sequência exata (PLUGE →
`deband-grain` → coef. FC → BRIR) e topou **escuta cega longa**: 3–4 candidatos por
rodada, não só dois. Uma reordenação: o conserto do surround (armadilha 25) vem **antes
de tudo**: não faz sentido testar coeficiente de FC nem BRIR com o ramo molhado mudo.

---

## 10. Obtenção e sincronização de legendas externas por CLI

Pesquisado e testado em 07/09/2026 para automação de legendas em releases de alta definição.

### 10.1 Benchmark de fontes de download via automação (CLI)

| Plataforma | Viabilidade por CLI / Script | Comportamento Observado | Recomendação |
|---|---|---|---|
| **Legendei.NET** | **Alta (100% funcional)** | URLs com `?download=<id>` retornam o arquivo binário `.zip` diretamente sem desafio anti-bot quando chamadas com User-Agent padrão (`curl -s -L -A "Mozilla/5.0"`). Traz pacotes de grupos artísticos conceituados (*Art Subs*, etc.). | **Fonte primária para automação pt-BR**. |
| **SubDL** | Média (requer parsing de links dinâmicos) | Excelente banco de metadados para cruzar nomes de releases (distingue com precisão WEB-DL vs BluRay), mas seus botões de download utilizam scripts e tokens dinâmicos que quebram requisições puras de curl. | Usar para busca de metadados de release compatível. |
| **YIFY Subtitles** (`yifysubtitles.ch`) | **Baixa (Bloqueado por WAF)** | O endpoint `/subtitle/*.zip` ativa o desafio gerenciado do Cloudflare (`Just a moment...`), devolvendo uma página HTML com código 200 em vez do arquivo binário. | **Evitar via automação CLI**. |
| **OpenSubtitles API v1** | **Baixa sem credenciais** | Rejeita requisições REST com HTTP 403 ("You cannot consume this service") caso não receba um cabeçalho `Api-Key` previamente registrado e aprovado. | Não utilizar para scripts anônimos. |

### 10.2 Codificação de caracteres: armadilha de acentuação

A grande maioria dos arquivos `.srt` em repositórios em português é salva em codificação legada `Windows-1252` (ou `ISO-8859-1`). No mpv (configurado para UTF-8), qualquer caractere acentuado gera corrupção visual (``).

*Padrão obrigatório:*
```bash
iconv -f WINDOWS-1252 -t UTF-8 "<origem>.srt" > "<destino>.pt-BR.srt"
```

### 10.3 Sincronização automatizada via VAD (Voice Activity Detection)

Em vez de ajustar manualmente milissegundos ou tentar sincronizar pelo ouvido, a ferramenta de ponta da comunidade é o `ffsubsync` (executável sem instalação via `uvx ffsubsync`).

*Funcionamento técnico:*
1. Extrai a atividade vocal do áudio do filme usando detectores de voz WebRTC/Auditok (`pan=mono|c0=c2` para o canal central de diálogo).
2. Converte as linhas de texto da legenda em uma representação binária temporal (quando deveria haver fala).
3. Executa correlação cruzada acelerada por FFT entre os dois sinais para encontrar o deslocamento temporal (*offset*) exato e a razão de taxa de quadros (*framerate scale factor*).

*Armadilha observada:* Se o `ffsubsync` rodar a partir de `t=0`, longos períodos de silêncio inicial em vinhetas de distribuidoras podem induzir falsos picos de correlação ou fazer a busca colidir na borda da janela.
*Ajuste obrigatório:* usar `--start-seconds 60 --max-offset-seconds 30` em toda execução.
