# cinema

Skill de agente (Claude Code e similares) com os scripts e as configurações de um home theater
no Linux: mpv em flatpak tocando numa TV 4K via HDMI, áudio binaural (HRTF) em fone Bluetooth
ou estéreo pela própria TV, calibração da TV, legenda pt-BR sincronizada abaixo de 1 ms, pulo
automático de recapitulação, abertura e créditos, fila sequencial no qBittorrent e exclusão
automática de episódios já assistidos.

O `SKILL.md` é o manual do agente. Este README é para quem instala e usa.

## O que faz

- **`cinema <arquivo|pasta>`** abre um arquivo ou uma temporada inteira como fila, ordenada por
  `SxxEyy`, ignorando pastas de extras. Desliga a proteção de tela do GNOME durante a sessão e
  devolve os valores ao sair.
- **Áudio binaural:** o diálogo (canal central) passa seco; só os canais traseiros vão pelo HRTF
  (`sofalizer` do FFmpeg com SOFA da SADIE II ou do MIT KEMAR). Nível casado entre perfis.
- **Fone ou TV:** com fone Bluetooth conectado, o som vai pelo JamesDSP com o preset de correção
  daquele fone (`Cinema_Intra` ou `Cinema_Supra`). Sem fone, sai estéreo direto pela HDMI.
- **Teclas cíclicas:** uma tecla por eixo (imagem, áudio, geometria, taxa da TV), com o OSD
  dizendo onde você está.
- **Séries:** `vinhetas.py` e `recap.py` acham abertura, créditos e recapitulação; os scripts Lua
  do mpv pulam sozinhos e abrem o próximo episódio nos créditos.
- **Legendas:** `sincroniza-legendas.py` extrai a faixa brasileira embutida, converte para UTF-8 e
  alinha contra a legenda inglesa embutida até mediana 0,000 s.
- **Downloads:** `qbit-fila.py` baixa um episódio por vez, na ordem, valida cada arquivo e o põe
  na fila do player; `limpa-assistidos.py` apaga do disco e do qBittorrent o episódio anterior
  quando o seguinte passa de 10 minutos.
- **Calibração:** `calibrar` toca oito padrões de teste (PLUGE, branco, rampa, barras,
  geometria, nitidez, cinza, preto) com o equalizador do mpv zerado.

## Requisitos

| Item | Para quê |
|---|---|
| Linux com GNOME sobre Wayland | `tv-modo` e `hz` falam com o Mutter por DBus; `cinema` usa `gsettings` |
| PipeWire + WirePlumber (`pactl`, `pw-link`) | roteamento de áudio e detecção do fone |
| mpv em flatpak (`io.mpv.Mpv`) | o player; precisa de `filesystems=host:ro` (padrão do pacote) |
| `flatpak override --user --talk-name=org.freedesktop.Flatpak io.mpv.Mpv` | a tecla F4 chamar o `hz` no host |
| `ffmpeg` e `ffprobe` | inspeção, paleta, vinhetas, recap, padrões de teste |
| `socat` | controle do player pelo socket `/tmp/mpv-cinema.sock` |
| `uv` / `uvx` | `uvx ffsubsync` na sincronia de legendas; `autoeq` via `uv` |
| `/usr/bin/python3` com `gi` (`python3-gi`) e `numpy` | `tv-modo`, `hz` (DBus) e `vinhetas.py`, `gen_padroes.py` (numpy). Um Python de gerenciador de versões no PATH costuma não ter esses módulos |
| `7z`, `iconv`, `file` | legendas baixadas (zip/rar aninhado, Windows-1252) |
| qBittorrent com Web UI em `127.0.0.1:8080` e "Ignorar autenticação para clientes em localhost" (`WebUI\LocalHostAuth=false`) | opcional: fila sequencial e exclusão automática |
| JamesDSP em flatpak (`me.timschneeberger.jdsp4linux`) e, de preferência, a skill `musica` | opcional: DSP dos fones. A `musica` mantém a regra neutra por dispositivo e o vigia do Bluetooth; sem ela o `cinema` toca do mesmo jeito, só sem preset de fone |
| `edid-decode`, `drm_info` | opcional: diagnóstico de HDMI |

## Instalação

```bash
git clone https://github.com/pedrofernando0/skill-cinema.git ~/.agents/skills/cinema
cd ~/.agents/skills/cinema
./instalar.sh --dry-run     # mostra o que vai fazer
./instalar.sh
ln -s ~/.agents/skills/cinema ~/.claude/skills/cinema   # para o Claude Code achar a skill
```

Clone exatamente em `~/.agents/skills/cinema`: o comando `cinema` chama
`~/.agents/skills/cinema/scripts/limpa-assistidos.py` por esse caminho.

O `instalar.sh` percorre `sistema/` (espelho da home) e põe cada arquivo no mesmo caminho dentro
de `$HOME`. Pode rodar de novo quando quiser: o que já está certo fica como está.

- **link (padrão):** symlink para o repositório. Editou no repositório, valeu.
- **cópia:** presets do JamesDSP. O flatpak dele não enxerga a home, então um symlink para fora
  da pasta dele quebraria. Editou no repositório, rode o `instalar.sh` de novo.
- **modelo:** o `mpv.conf` traz `@HOME@` no caminho dos arquivos SOFA, porque dentro de um grafo
  `lavfi` o caminho vai cru para o FFmpeg, sem expansão de `~`. O `instalar.sh` grava a cópia com
  o `$HOME` real. Editou no repositório, rode o `instalar.sh` de novo.
- **`*.example`:** só é copiado (sem o sufixo) se o arquivo real ainda não existir.
- **Backup:** um arquivo comum no destino que difere do repositório vira `<arquivo>.bak-<data>`
  antes de ser substituído. Dentro de `scripts/` do mpv o backup ganha um ponto na frente
  (`.<arquivo>.bak-<data>`), porque o mpv tenta carregar todo arquivo visível dessa pasta.
- No fim, o script confere se os arquivos SOFA, os padrões de teste e os comandos necessários
  existem, e avisa o que faltar.

### Fones (`~/.config/musica/fones.conf`)

Os MACs ficam fora do repositório. Na primeira instalação o `instalar.sh` copia o modelo;
preencha com `bluetoothctl devices`:

```
FONE_INTRA_MAC=XX:XX:XX:XX:XX:XX    # TWS intra-auricular (LDAC)  -> preset Cinema_Intra
FONE_SUPRA_MAC=XX:XX:XX:XX:XX:XX    # fone sobre a orelha (aptX)  -> preset Cinema_Supra
```

O mesmo arquivo é lido pela skill `musica`. Os dois presets do repositório são curvas dos fones
usados aqui (`references/calibracao.md`, seção Áudio); para outro fone, troque o `graphiceq_param`
dos arquivos `Cinema_*.conf` pela curva certa (o AutoEq gera esse formato).

### HRTF (arquivos SOFA)

Não vêm no repositório. Baixe para `~/.config/mpv/hrtf/` com os nomes que o `mpv.conf` espera:

```bash
mkdir -p ~/.config/mpv/hrtf && cd ~/.config/mpv/hrtf
curl -L -o sadie2_D2_kemar_48k.sofa https://sofacoustics.org/data/database/sadie/D2_48K_24bit_256tap_FIR_SOFA.sofa
curl -L -o mit_kemar_normal_pinna.sofa https://sofacoustics.org/data/database/mit/mit_kemar_normal_pinna.sofa
md5sum *.sofa
```

| Arquivo local | Origem | Tamanho | MD5 | Licença |
|---|---|---|---|---|
| `sadie2_D2_kemar_48k.sofa` | SADIE II, sujeito D2 (KEMAR), 48 kHz, 256 taps, Universidade de York | 36.591.729 bytes | `4090fd8fa2ef8b3a205652038ba2e1e4` | Apache 2.0 |
| `mit_kemar_normal_pinna.sofa` | MIT KEMAR, pinna normal (Gardner e Martin, 1995), MIT Media Lab | 1.171.764 bytes | `0999a5f5219d4da08b28aca7188b3539` | MIT Media Lab |

Página do projeto SADIE II: <https://www.york.ac.uk/sadie-project/database.html>. Os dois
arquivos e o checksum foram conferidos contra os links acima em 01/12/2026.

### Padrões de teste da TV

Também não vêm no repositório. O `calibrar` toca `~/calibracao-tv/*.mkv`. Para gerar (o
`gen_padroes.py` escreve um quadro YUV 10-bit cru por padrão; o `ffmpeg` codifica em HEVC sem
perda, mantendo os níveis exatos):

```bash
mkdir -p ~/calibracao-tv && cd ~/calibracao-tv
/usr/bin/python3 ~/.agents/skills/cinema/scripts/gen_padroes.py .
for f in *.raw; do
  ffmpeg -nostdin -v error -f rawvideo -pix_fmt yuv420p10le -s 3840x2160 -framerate 24 \
    -stream_loop -1 -i "$f" -t 12 -c:v libx265 -x265-params lossless=1:log-level=error \
    -pix_fmt yuv420p10le -color_range tv -colorspace bt709 -color_primaries bt709 \
    -color_trc bt709 "${f%.raw}.mkv" && rm "$f"
done
```

Não troque `lossless=1` por CRF: a quantização mexe nos degraus que os padrões existem para medir.

## Como usar

```bash
tv-modo so-tv                          # só a TV, em 4K (status | cinema | so-tv | so-tv-24 | espelho | notebook)
cinema ~/Downloads/Serie\ S01          # temporada inteira em fila
cinema ~/Downloads/Serie\ S01 5        # a partir do 5º episódio
cinema filme.mkv noite                 # escolhendo o perfil de áudio
cinema help                            # referência rápida
cinema-perfil                          # perfis e estado do player em execução
cinema-perfil surround-amplo           # troca o perfil sem parar o filme
hz 24 | hz 60                          # taxa da TV (60 Hz é o padrão)
calibrar                               # padrões de calibração, do primeiro em diante
```

Scripts da skill, rodados no lugar:

```bash
S=~/.agents/skills/cinema/scripts
$S/sincroniza-legendas.py "<arquivo|pasta>"                      # .pt-BR.srt alinhado a 0,000 s
$S/vinhetas.py "<pasta>"; $S/recap.py "<pasta>" 1                 # grava .vinhetas.json
$S/qbit-fila.py "<regex>" --pasta-destino "<pasta>"               # um episódio por vez
$S/palette.sh "<arquivo>" <segundo> 12 "<rótulo>"                 # paleta média de um trecho
```

### Controles no player

| Tecla | O que faz |
|---|---|
| `F1` | imagem: `cru` → `frio` → `quente` → `vivo` |
| `F2` | áudio: `surround-amplo-48k` → `surround-amplo-48k-eq` → `surround-amplo` → `surround-suave` → `estereo` |
| `F3` | geometria: `original` → `16:9` (estica 12,5% para tirar as barras de 2:1) |
| `F4` | taxa da TV: `60 Hz` → `23,976 Hz` |
| `Shift+F1..F4` | mesmo eixo, no sentido inverso |
| `n` | nitidez CAS liga/desliga (abre ligada) |
| `Alt+↑` / `Alt+↓` | gamma ±2 |
| `Ctrl+←` / `Ctrl+→` | atraso de áudio ±25 ms |
| `b` | deband liga/desliga (desligue em material de película) |
| `v` | mostra/esconde a legenda |
| `>` / `<` | próximo / anterior na fila |
| `i` | estatísticas |
| `Ctrl+c` | ignorada de propósito |

Perfis fora do ciclo: `noite` (compressão leve para volume baixo) e `surround-amplo-48k-lfe`
(devolve o LFE ao downmix), pelo `cinema-perfil`.

## Estrutura

```
SKILL.md              manual do agente
README.md             este arquivo
instalar.sh           liga sistema/ no $HOME (--dry-run para simular)
references/           documentação técnica (diagnóstico, áudio, calibração, casos, pesquisa, sistema)
scripts/              scripts da skill, rodados no lugar
  sincroniza-legendas.py  vinhetas.py  recap.py  qbit-fila.py  limpa-assistidos.py
  palette.sh  gen_padroes.py
sistema/              tudo que vai para fora da pasta, no caminho relativo à home
  .local/bin/         cinema  cinema-perfil  tv-modo  hz  calibrar  autoeq
  .var/app/io.mpv.Mpv/config/mpv/
                      mpv.conf (modelo)  input.conf  scripts/*.lua  shaders/*.glsl
  .var/app/me.timschneeberger.jdsp4linux/config/jamesdsp/presets/
                      Cinema_Intra.conf  Cinema_Supra.conf
  .config/musica/fones.conf.example
```

Fora do repositório e ignorados pelo git: `~/.config/musica/fones.conf`, os arquivos SOFA, os
padrões de teste, backups `*.bak*` e as notas locais `<pasta da série>/.notas-cinema.md`.

## Limitações

- Feito para uma máquina: GNOME/Mutter (troca de tela por DBus), PipeWire, mpv em flatpak, TV
  4K (`hz` e `tv-modo` procuram 3840×2160) e saída HDMI detectada pelo nome do sink
  (`alsa_output.*hdmi-*`).
- Filtros de vídeo `lavfi` não funcionam com decodificação por hardware em Vulkan; cor e imagem
  só por shader GLSL ou pelo equalizador do mpv (`references/diagnostico.md`, armadilha 17).
- A Web UI do qBittorrent é usada sem autenticação, só em `127.0.0.1`.
- Mensagens, nomes de perfil e documentação em português.

## Licença

MIT, ver `LICENSE`. `CAS.glsl` e `FSR.glsl` são ports para mpv do AMD FidelityFX (licença MIT da
AMD, cabeçalhos mantidos nos arquivos). Os arquivos SOFA têm licença própria (tabela acima) e
não são distribuídos aqui.
