# O sistema

Levantado em 30/08/2026 e conferido em 01/12/2026. Confira antes de propor mudanças: várias
soluções óbvias não se aplicam nesta máquina.

## Máquina

Notebook com iGPU Intel + dGPU NVIDIA (PRIME), Ubuntu 24.04, GNOME 46 sobre **Wayland**,
PipeWire 1.0.5 / WirePlumber 0.4.17, BlueZ 5.72.

| | |
|---|---|
| iGPU | Intel, PCI `0000:00:02.0`, `renderD128`, `card1`. **Compõe a sessão.** |
| dGPU | NVIDIA de notebook, 6 GB, PCI `0000:01:00.0`, `renderD129`, `card2`, driver 595.84 |
| PRIME | `on-demand` |
| Saída HDMI | pertence à **NVIDIA** (`card2-HDMI-A-2`, exposta ao GNOME como `HDMI-2`) |

Essa divisão é a origem dos problemas de imagem: quem desenha e quem exibe são chips diferentes.

## TV

TV 4K de 60 Hz. EDID decodificado: **3840×2160@60**, HDMI 2.0 (600 MHz TMDS), 10-bit deep
color, **HDR10 + HLG**, BT.2020, ~55", fabricação 2019. Aceita bitstream E-AC3 5.1 e TrueHD
7.1; os alto-falantes próprios são estéreo. Taxas anunciadas em 4K: 60 · 59,94 · 50 · 29,97 ·
25 · 23,976 Hz (sem 24,000).

**A TV é HDR10, mas fica em SDR.** Forçar HDR lava a imagem. Não ligue.
Arquivo HDR10 (PQ/BT.2020) não muda isso: sem `wp_color_management_v1` no GNOME 46, o
`gpu-next` faz o tone mapping sozinho para BT.709 / gamma2.2 / 203 nits (medido em 04/11/2026
via `video-target-params`), com 0 quadros perdidos. Não precisa de ajuste.

**Limite de banda:** 600 MHz de character rate (HDMI 2.0), conector com `max bpc = 12`.
A 60 Hz o driver usa 8 bits / 4:2:0 ou 4:4:4. Em 06/09/2026 o usuário fixou **60 Hz como
padrão para todos os filmes** pela fluidez de movimento no painel (23,976 Hz segue como
alternativa na tecla F4 ou `hz 24`). Ver `calibracao.md`, item 13.

**Faixa RGB:** `Broadcast RGB = Automatic`, e o EDID diz `RGB quantization: Selectable
(via AVI Q)`. Não há descasamento; não mexa.

**Ferramentas instaladas em 31/08/2026:** `edid-decode` e `drm_info`. Use-as em vez de
adivinhar o que a saída está fazendo.

**`flatpak-spawn` liberado:** `flatpak override --user --talk-name=org.freedesktop.Flatpak io.mpv.Mpv`
foi aplicado, então o mpv alcança o host e a tecla do eixo TV (F4) chama o `hz`. Uma instância
aberta antes do override não herda a permissão: só vale a partir do próximo `cinema`.

## Fones

Dois fones Bluetooth em uso, identificados por função. Os MACs ficam fora do repositório, em
`~/.config/musica/fones.conf` (`FONE_INTRA_MAC`, `FONE_SUPRA_MAC`; modelo em
`sistema/.config/musica/fones.conf.example`). A cadeia de áudio do mpv é **independente do
fone**: recebe 6 canais e entrega estéreo. O que muda é o codec, a latência e o preset do
JamesDSP que o `cinema` carrega (`Cinema_Intra` ou `Cinema_Supra`).

Para os comandos abaixo, carregue os nomes de dispositivo uma vez:

```bash
. ~/.config/musica/fones.conf
INTRA=${FONE_INTRA_MAC//:/_}; SUPRA=${FONE_SUPRA_MAC//:/_}
```

### `supra`: fone Bluetooth fechado sobre a orelha, aptX

Codecs oferecidos aqui: SBC, SBC-XQ, **aptX** (prioridade 21, o padrão) e **aptX-LL**
(prioridade 17). Sem LDAC.

Combina melhor com HRTF que um intra-auricular: a espacialização binaural pressupõe que o som
chegue ao ouvido por um caminho parecido com o que a resposta de impulso mediu, e um fone sobre
a orelha aproxima mais disso.

**aptX-LL foi testado e NÃO funciona aqui; não recomende de novo.** Em 31/08/2026 a troca para
`a2dp-sink-aptx_ll` negociou corretamente (`api.bluez5.codec = "aptx_ll"`, 48 kHz, o mpv seguiu
para o sink novo), mas **o áudio não saiu**. Voltar para `a2dp-sink` resolveu na hora. A
promessa era real (mesmo codec com buffer menor, ~40 ms contra ~150 ms); na prática o perfil
sobe, o sink existe e nada toca. Fique no **aptX comum**.

```bash
pactl set-card-profile bluez_card.$SUPRA a2dp-sink         # aptX: o que funciona
pactl set-card-profile bluez_card.$SUPRA a2dp-sink-aptx_ll  # NAO USE: negocia mas fica mudo
```

Não há medição pública deste modelo. O preset `Cinema_Supra` e o perfil `surround-amplo-48k-eq`
usam a curva medida de um modelo irmão do mesmo fabricante (com ANC e pressão maior); detalhes
e ressalvas em `calibracao.md`, seção Áudio.

### `intra`: fone TWS intra-auricular com ANC, LDAC

Roda em **LDAC a 96 kHz**, o melhor transporte disponível nesta máquina. A latência alta
(~200 ms) é compensada pelo próprio PipeWire: verificado com o usuário em 01/09/2026 que
`audio-delay=0` não deixa delay perceptível (armadilha 23). Nunca troque de codec para
"resolver" latência.

Em mixagens teatrais (−28,2 LUFS), o ANC deixa de ser conforto e vira necessidade: sem ele o
ruído da sala engole a faixa baixa da dinâmica.

O preset `Cinema_Intra` é a mediana ponto a ponto das 5 curvas musicais distintas da skill
`musica` para este fone, ou seja, só a correção do transdutor: −3,8 dB em 196 Hz e −6,0 dB em
7,7 kHz, puramente atenuadora (−1,6 dB LUFS em ruído rosa), com crossfeed, válvula, convolução
e reverb desligados. Criado em 23/11/2026.

### Armadilha ao trocar de fone

**Confira o destino padrão.** Ao desconectar um fone, o GNOME costuma promover a HDMI a padrão.
O PipeWire arrasta o fluxo que já toca, então o player parece bem, mas tudo que começar depois
(reiniciar o mpv, um vídeo no navegador) vai para os alto-falantes da TV.

```bash
pactl get-default-sink
pactl set-default-sink jamesdsp_sink   # com fone: o JamesDSP encaminha para o fone ativo
```

Conferir codec e taxa em uso:
```bash
LC_ALL=C pactl list sinks | sed -n '/bluez_output/,/^$/p' | grep -iE "Sample Specification|api.bluez5.codec"
```

**Sincronia labial não é problema aqui** (verificado com o usuário em 01/09/2026, armadilha 23):
com `audio-delay=0` não há delay perceptível em nenhum dos dois transportes. Não recalibre ao
trocar de fone; só mexa em `audio-delay` (`Ctrl+←/→`, 25 ms por passo) se o usuário reclamar.

## Comandos e scripts

Tudo que vive fora da pasta da skill está espelhado em `sistema/` no mesmo caminho relativo à
home, e o `instalar.sh` liga cada arquivo no lugar.

| Comando | Fonte no repositório | O que faz |
|---|---|---|
| `cinema` | `sistema/.local/bin/cinema` | O comando real. Arquivo ou pasta (fila ordenada por `SxxEyy`), perfil de áudio, carrega o preset do fone, desliga a ociosidade do GNOME e restaura ao sair via `trap`, inicia o `limpa-assistidos.py` em fila com mais de um item. Socket `/tmp/mpv-cinema.sock`, log `/tmp/mpv-cinema.log`. `cinema help` lista tudo. |
| `cinema-perfil` | `sistema/.local/bin/cinema-perfil` | Sem argumento, lista os perfis e o estado do player em execução. Com um perfil, aplica ao vivo; com `<propriedade> <valor>`, ajusta qualquer propriedade. `cor-cru` limpa os shaders. |
| `tv-modo` | `sistema/.local/bin/tv-modo` | Configuração de telas por DBus com o Mutter: `status`, `cinema` (notebook 1080p + TV 4K estendida), `so-tv`, `so-tv-24`, `espelho`, `notebook`. `--salvar` torna persistente; sem isso a mudança é temporária e reverte sozinha se algo quebrar. |
| `hz` | `sistema/.local/bin/hz` | Só a taxa da TV em 4K: `hz` (mostra), `hz 24`, `hz 50`, `hz 60`. |
| `calibrar` | `sistema/.local/bin/calibrar` | Toca `~/calibracao-tv/` pelo `cinema`, zerando antes o equalizador do mpv. `calibrar 5` começa no quinto padrão. |
| `autoeq` | `sistema/.local/bin/autoeq` | Wrapper do AutoEq (via `uv`, Python 3.11) para calcular curvas de compensação de fone. |

Scripts da skill, rodados no lugar (`~/.agents/skills/cinema/scripts/`):

- **`qbit-fila.py <regex> [--pasta-destino <dir>] [--api <url>] [--sock <socket>]`**: fila
  sequencial no qBittorrent pela Web UI (`127.0.0.1:8080`, requer `LocalHostAuth=false`). Liga
  `seq_dl` e primeira/última peça, baixa um episódio por vez em ordem, retenta travamento até 3
  vezes, valida a mídia concluída com `ffprobe` (e decodifica o áudio inteiro quando há
  `--pasta-destino`), faz hardlink normalizado na pasta de destino, roda
  `sincroniza-legendas.py`, `vinhetas.py` e `recap.py` e anexa ao mpv ao vivo
  (`loadfile … append`).
- **`limpa-assistidos.py [--sock] [--api] [--min-sec 600]`**: exclusão pós-reprodução aos 10 min
  do episódio seguinte (`casos.md`, seção 1). Sai sozinho com o socket ausente por mais de 10 min.
- **`sincroniza-legendas.py <arquivo|pasta>`**: extrai a faixa brasileira embutida se faltar
  `.pt-BR.srt`, converte para UTF-8 e alinha contra a `subrip` inglesa embutida (`ffsubsync` +
  shift para mediana `0,000 s`), com fallback para VAD por áudio.
- **`vinhetas.py <pasta>`** e **`recap.py <pasta> [ep_inicial]`**: gravam abertura, créditos e
  recap em `<pasta>/.vinhetas.json`. O `vinhetas.py` precisa de `numpy` (shebang
  `/usr/bin/python3`).
- **`palette.sh <arquivo> <ss> <dur> <rótulo>`**: paleta média de um trecho (`casos.md`, seção 2).
- **`gen_padroes.py [pasta]`**: gera os 8 padrões de calibração em YUV 10-bit cru (README).

**`ffsubsync` (via `uvx ffsubsync`)**: sincronizador de legendas por detecção de atividade de
voz (VAD) e correlação cruzada FFT.

**Ferramentas de áudio no sistema (PipeWire):**
- `JamesDSP` (`me.timschneeberger.jdsp4linux`): DSP entre o mpv e o fone, com equalização
  corretiva. A unit `~/.config/systemd/user/jamesdsp.service` (`Restart=always`) e a regra
  por dispositivo (`preset_rules.json`, neutra na conexão) pertencem à skill `musica`; o
  `cinema` só carrega `Cinema_Intra` ou `Cinema_Supra` com `flatpak run … --load-preset`.
  Efeitos espaciais (crossfeed, reverb, spatializer) ficam desligados no modo cinema para não
  brigar em fase com o HRTF do mpv.

**Atenção:** scripts que falam DBus com o Mutter precisam do shebang `#!/usr/bin/python3`. O
`mise` instala um Python próprio no PATH que não tem o módulo `gi` (nem `numpy`).

## Configuração do mpv

- `~/.var/app/io.mpv.Mpv/config/mpv/mpv.conf`: vale para **tudo** que o mpv abrir. No
  repositório é um modelo com `@HOME@` no caminho do SOFA; o `instalar.sh` grava a cópia com o
  `$HOME` real (lavfi não expande `~`, armadilha 1). Edite no repositório e rode o
  `instalar.sh` de novo.
- `~/.var/app/io.mpv.Mpv/config/mpv/input.conf`: ajuste fino e utilidades. Os ciclos F1 a F4
  vivem em `scripts/ciclos.lua`, nesta mesma pasta do mpv.
- `~/.var/app/io.mpv.Mpv/config/mpv/scripts/`: `ciclos.lua` (eixos F1 a F4), `pula-recap.lua`
  e `pula-vinhetas.lua` (leem o `.vinhetas.json` da pasta do episódio).
- `~/.var/app/io.mpv.Mpv/config/mpv/shaders/`: `CAS.glsl` (nitidez, tecla `n`), `FSR.glsl`
  (sem uso na configuração atual) e os perfis de cor `frio.glsl`, `quente.glsl`, `vivo.glsl`.
  Referenciados como `~~/shaders/…`.
- HRTF em `~/.config/mpv/hrtf/` (`sadie2_D2_kemar_48k.sofa` e `mit_kemar_normal_pinna.sofa`).

O mpv é flatpak (`io.mpv.Mpv`), com `filesystems=host:ro`: lê a home inteira (inclusive os
symlinks para `~/.agents`) e não escreve fora de `~/.var/app/io.mpv.Mpv`. Logs vão para `/tmp`.

## Espelhamento é o inimigo

O padrão do GNOME ao plugar a TV é espelhar, o que trava tudo na resolução do painel do
notebook: 1080p numa TV 4K, quatro vezes menos pixels. `tv-modo so-tv` resolve e ainda tira o
painel da conta do compositor.
