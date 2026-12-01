---
name: cinema
description: "Use when setting up, running or troubleshooting a Linux home theater on mpv (flatpak): 4K TV over HDMI at 60 Hz (optional 23.976 Hz), binaural HRTF audio on Bluetooth headphones or stereo through the TV, TV picture calibration, sub-millisecond pt-BR subtitle sync, intro/recap/credits auto-skip, sequential qBittorrent episode queue and automatic deletion of watched episodes. | pt-BR: modo cinema, mpv, TV 4K HDMI 60 Hz, áudio binaural HRTF, fone Bluetooth, som pela TV, calibrar TV, sincronizar legenda pt-BR, pular abertura, recapitulação e créditos, fila sequencial qBittorrent, excluir episódio assistido."
---

# Modo Cinema

Manual do agente para o setup de cinema: notebook com iGPU Intel + dGPU NVIDIA (PRIME), vídeo
numa TV 4K de 60 Hz via HDMI e áudio binaural via PipeWire/mpv em dois fones Bluetooth
(`intra`: TWS intra-auricular em LDAC; `supra`: fone sobre a orelha em aptX), ou estéreo pela
TV quando nenhum fone está conectado. Requisitos e instalação: `README.md`. Tudo que a skill
instala fora da própria pasta está espelhado em `sistema/` e é ligado no `$HOME` pelo
`instalar.sh`.

---

## 1. Princípios operacionais

1. **Consulte o usuário:**
   - **Antes de qualquer alteração perceptível** (shader, perfil de áudio, taxa de atualização,
     saída de som, reinício do player), avise em uma linha antes de executar.
   - **Antes de calibrar**, pergunte as condições da sessão (iluminação da sala, hora, filme ou
     série, sozinho ou acompanhado) e entregue os parâmetros recomendados (`references/calibracao.md`).
   - **Antes de alterar o que está funcionando**, proponha teste A/B com níveis casados.
   - **Fone no ouvido:** nunca reproduza sinal de teste (ruído, varredura, tom) no fone; meça
     offline, em arquivo. Quando um teste audível for inevitável, avise antes e comece em nível
     baixo. Motivo: pedido do usuário (23/11/2026).
2. **Decisões baseadas em medição:**
   - Meça a paleta antes de propor tratamento de cor (`scripts/palette.sh`).
   - Meça o nível (`volumedetect`) ao comparar cadeias de áudio, para evitar viés de ganho.
   - Confira o efeito real no quadro, no log ou no fluxo de áudio, nunca só o `success` de um
     socket ou comando.
3. **Zero citações nominais:**
   - A skill inteira (`SKILL.md`, `references/`, `scripts/`, `sistema/`) não nomeia obras,
     modelos de fone ou de TV nem pessoas. Fones são `intra` e `supra`; os MACs ficam em
     `~/.config/musica/fones.conf`, fora do repositório.
   - Particularidades de uma série em andamento (IDs de faixa, janelas daquele release) ficam só
     em `<pasta_da_serie>/.notas-cinema.md` e desaparecem com a mídia. Lição que generaliza vai
     para `references/casos.md`, descrita pelo traço (película/digital, proporção, paleta, faixa
     dinâmica, estrutura de temporada).
4. **TV em 60 Hz por padrão:**
   - Fixado em 06/09/2026: **60 Hz para todos os filmes**, pela fluidez contínua no painel. A
     cadência de 23,976 Hz fica disponível no ciclo `F4` ou no terminal (`hz 24`).
5. **Exclusão automática pós-reprodução (10 min do episódio seguinte):**
   - `scripts/limpa-assistidos.py` é iniciado pelo lançador `cinema` quando a fila tem mais de
     um item e nenhuma instância está rodando (também roda avulso via
     `systemd-run --user --unit=cinema-limpa-assistidos`).
   - Quando o episódio `N` passa de **10 minutos (`time-pos >= 600 s`)**, os episódios anteriores
     (`< N`) da mesma temporada saem do qBittorrent (`torrents/delete` com `deleteFiles=true`,
     torrent de episódio único pareado por inode ou `SxxEyy`) e da pasta local (vídeo, legendas
     laterais, chave no `.vinhetas.json` e item anterior da playlist do mpv). Motivo: regra do
     usuário (16/11/2026).
   - Ao citar mídia no disco, confira se o arquivo existe; artefato órfão vira proposta de remoção.
6. **Play em mídia ainda baixando é consciente:**
   - Quando o usuário pede play num arquivo com download em andamento, prepare e dê play direto.
     Não espere o download terminar, não pergunte e não avise sobre o download incompleto.
     Motivo: regra do usuário; ele sabe que está baixando.
   - Para sincronizar a legenda nesse caso, rode o `ffsubsync` sobre um WAV do trecho já baixado
     (`ffmpeg -t 1800 -i <mkv> -map 0:a:0 -ac 1 -ar 16000 a.wav`), nunca sobre o mkv inteiro.
7. **Séries: temporada engatilhada e pipeline de precisão:**
   - Antes do play (ou em segundo plano para os episódios seguintes enquanto o E01 toca):
     legendas pt-BR de todos os episódios alinhadas com desvio mediano = 0,000 s contra a
     legenda inglesa embutida, `scripts/vinhetas.py <pasta>` e `scripts/recap.py <pasta> <n>`
     rodados, créditos conferidos (`blackdetect -skip_frame nokey` nos 7 min finais quando a
     música final varia por episódio) e a pasta aberta como fila (`cinema <pasta> <n>`), que
     ordena por `(temporada, episodio)` e ignora subpastas de extras (`Featurettes`, `Extras`,
     `Subs`, `Subtitles`, `Soundtrack`, `Sample`). Motivo: regra do usuário (05/11/2026 e
     16/11/2026).
   - No player: recap (`"recap": [0, fim]`) pulado por `pula-recap.lua`; abertura
     (`"abertura": [ini, fim]`) pulada por `pula-vinhetas.lua`; créditos (`"creditos": t`)
     abrem o próximo episódio, exceto no último da fila. Os dois scripts ficam em
     `sistema/.var/app/io.mpv.Mpv/config/mpv/scripts/`.
   - **E01 de temporada nova (`S02E01` em diante):** recapitula a temporada anterior, ausente da
     pasta, então a busca por falas repetidas dá `0`. O `recap.py` cai num marcador
     (`Previously on` / `Anteriormente` nos primeiros 25 s); confira os 2 a 3 primeiros minutos
     da legenda e o corte preto, e grave `"recap": [0.0, fim]` à mão se precisar.
   - Antes de confiar em abertura e créditos, cruze cada janela com as falas (sem `♪`) da
     legenda embutida: nenhuma fala dentro da abertura (`inicio >= fim_fala_anterior + 0,5 s`)
     nem depois do ponto de créditos (`creditos >= fim_ultima_fala + 0,5 s`).
   - Episódio que chega com a fila aberta entra pelo mesmo pipeline, em ordem: integridade
     (decodificar o áudio inteiro), legenda ajustada à inglesa + shift mediano para 0,000 s,
     abertura, créditos e recap, e só então `loadfile … append`. Motivo: regra do usuário
     (15/11/2026).
8. **Sem fone conectado, som pela TV:**
   - Sem `bluez_output` e com a TV na HDMI, o som sai pela TV: perfil `estereo`, direto no sink
     HDMI da NVIDIA, sem JamesDSP. O lançador `cinema` faz isso sozinho e passa
     `--audio-device` explícito, porque o WirePlumber lembra o último destino do mpv. Motivo:
     regra do usuário (12/11/2026).
9. **Download em lote no qBittorrent (um episódio por vez, na sequência):**
   - Com vários episódios baixando ao mesmo tempo, ligue o modo sequencial em todos e baixe
     **apenas um por vez, na ordem** (`S01E01`, `S01E02`, ...), com
     `scripts/qbit-fila.py "<regex_da_obra>" [--pasta-destino "<pasta>"]`. Motivo: regra do
     usuário (16/11/2026).
   - Pré-requisito: Web UI do qBittorrent em `127.0.0.1:8080` com "Ignorar autenticação para
     clientes em localhost" marcada (`WebUI\LocalHostAuth=false`).
   - O script liga `seq_dl` e `f_l_piece_prio`, mantém ativo só o menor episódio incompleto e
     pausa os demais, retenta travamento até 3 vezes (`reannounce` + pausa/retomada) e **avisa na
     hora (exit ≠ 0)** se um arquivo não baixar ou falhar no `ffprobe`, para o usuário trocar o
     release.
   - Com `--pasta-destino`, cada episódio validado ganha um hardlink na pasta única da temporada
     (o seeding original segue intacto até a exclusão automática da regra 5).
10. **Onde editar:** a fonte de verdade é o repositório. `mpv.conf` e os presets do JamesDSP
    são cópias geradas: depois de editá-los em `sistema/`, rode `~/.agents/skills/cinema/instalar.sh`.
    Os demais arquivos instalados são symlinks e valem direto. Mudança de configuração do mpv só
    entra num player reiniciado (combine o reinício com o usuário).

---

## 2. Mapa de referências

Cada arquivo em `references/` é a autoridade do seu domínio:

| Arquivo | Conteúdo |
|---|---|
| [`references/diagnostico.md`](references/diagnostico.md) | Armadilhas numeradas por sintoma: áudio mudo, travamento, tela piscando, legenda, GPU, Bluetooth, com causa, conserto e teste. |
| [`references/audio.md`](references/audio.md) | Cadeias de som: frente seca, traseiros convolvidos via HRTF SOFA, ganhos dos perfis, perfil `noite`, escolha do SOFA. |
| [`references/calibracao.md`](references/calibracao.md) | Calibração da TV com os padrões de `~/calibracao-tv/`, configurações em ordem de impacto, banda HDMI por taxa, EQ dos fones. |
| [`references/casos.md`](references/casos.md) | Casos medidos por traço (paletas, mixagens, geometria, HDR, 24 fps) e caminho das pedras para fila, legendas, sincronia e vinhetas. |
| [`references/pesquisa.md`](references/pesquisa.md) | Pesquisa datada: diálogo e DRC, EQ de fone, HRTF vs. BRIR, cor e deband, cadência, legendas por CLI, protocolos A/B. |
| [`references/sistema.md`](references/sistema.md) | Hardware, TV, fones `intra`/`supra`, comandos instalados, scripts da skill, JamesDSP e arquivos de configuração do mpv. |

---

## 3. Roteiro de uma sessão

### Passo 1: inspeção técnica da mídia
```bash
ffprobe -v error -show_entries stream=codec_type,codec_name,width,height,r_frame_rate,sample_rate,channels -of default=noprint_wrappers=1 "<arquivo>"
ffprobe -v error -show_entries format=duration -of csv=p=0 "<arquivo>"
```
- **Proporção:** 16:9 nativo dispensa barras. Scope (2.35:1 a 2.40:1) ou 2:1 tem barras pretas
  horizontais (o F3 alterna para `16:9` esticado).
- **Áudio:** fonte a 48 kHz usa `surround-amplo-48k` (o padrão, sem reamostragem); fonte a
  44,1 kHz combina com `surround-amplo`.
- **Película vs. digital:** película 35 mm/16 mm pede **deband desligado (`b`)** para manter o
  grão; mídia digital mantém o deband ligado.
- **Taxa:** `r_frame_rate=24/1` (24,000 exatos) não casa com 23,976 Hz (`diagnostico.md`, 26).

### Passo 2: legendas (obter, verificar, sincronizar)

**1. Fontes, faixas embutidas e viabilidade por CLI:**
- **Faixas embutidas primeiro:** liste as `subrip` do container (`ffprobe -select_streams s`).
  WEB-DL costuma trazer duas faixas `por` (brasileira completa vs. `Forced` ou de Portugal).
  Extraia a brasileira completa (mais cues, sem `Forced`) para `<arquivo-sem-extensao>.pt-BR.srt`.
- **Legendei.NET (recomendado por CLI):** download direto sem bloqueio com `User-Agent:
  Mozilla/5.0`. Se o slug redirecionar para outro idioma, use a busca paginada
  (`https://legendei.net/page/<N>/?s=<termo>`), filtre o tipo de release (WEB-DL vs. BluRay) e
  descarte páginas `[PT]` / `-pt` quando houver versão brasileira (sem sufixo, `-pb` ou `_pob`),
  conferindo as primeiras falas. A página do episódio usa um de três links: `?dl_id=<n>`,
  `zip-attachments.php?post_id=<n>` ou `<url_da_pagina>?download=<n>` (detalhes em
  `references/casos.md`, Cenário B). O arquivo vem como zip, rar, zip aninhado (`7z x`) ou srt
  solto: confira com `file -b`.
- **Armadilha do `grep`:** o `grep` do shell do Claude Code é um wrapper que pula arquivos com
  bytes 0x85 (o "…" em Windows-1252). Para validar srt cru, use `/usr/bin/grep`.
- **SubDL:** bom catálogo para achar o release compatível, mas os links finais têm tokens dinâmicos.
- **YIFY Subtitles (evitar por CLI):** o `.zip` cai num desafio anti-bot do Cloudflare (HTML no
  lugar do arquivo).
- **OpenSubtitles API v1 (evitar sem API key):** rejeita requisição anônima com HTTP 403.

**2. Codificação (UTF-8 obrigatório):** legendas brasileiras costumam vir em Windows-1252 /
ISO-8859-1.
```bash
file -bi "<arquivo>.srt"
iconv -f WINDOWS-1252 -t UTF-8 "<arquivo>.srt" > "<arquivo>.pt-BR.srt"
```

**3. Alinhamento sub-milissegundo (`scripts/sincroniza-legendas.py`):**
```bash
~/.agents/skills/cinema/scripts/sincroniza-legendas.py "<arquivo_ou_pasta>"
```
- Extrai a faixa brasileira embutida se ainda não houver `.pt-BR.srt` (decide entre faixas `por`
  sem título por vocabulário), converte Windows-1252 para UTF-8, roda `uvx ffsubsync` contra a
  `subrip` inglesa embutida (pulando `Forced`/`SDH`) e desloca tudo em `-mediana`, cravando
  **desvio mediano = 0,000 s**.
- Sem `subrip` embutida (só `hdmv_pgs_subtitle` de BluRay REMUX), cai para alinhamento pelo
  áudio (`--start-seconds 60 --max-offset-seconds 30`).
- Recarregar no player sem reiniciar:
```bash
echo '{"command":["set_property","sub-delay",0.0]}' | socat - /tmp/mpv-cinema.sock
echo '{"command":["sub-reload"]}' | socat - /tmp/mpv-cinema.sock
```

### Passo 3: paleta
Antes de sugerir ajuste de imagem, procure em `references/casos.md` um caso com o mesmo traço.
Sem caso parecido, meça 30 ou mais amostras ao longo da duração:
```bash
F="<arquivo>"; P=~/.agents/skills/cinema/scripts/palette.sh
for t in $(seq 120 210 $(ffprobe -v error -show_entries format=duration -of csv=p=0 "$F" | cut -d. -f1)); do echo "$t"; done | xargs -P 6 -I{} $P "$F" {} 6 "t{}" | sort -t= -k2 -n
```
*O padrão de cor é `cru` (sem shader de cor), salvo medição que comprove necessidade.*

### Passo 4: roteamento do áudio Bluetooth
Com fone conectado, o destino padrão precisa ser **`jamesdsp_sink`**, senão a correção do fone é
ignorada. O JamesDSP encaminha para o fone ativo:
```bash
pactl get-default-sink
pactl set-default-sink jamesdsp_sink
LC_ALL=C pactl list sink-inputs | grep -E "Sink:|application.name"
```
> [!NOTE]
> Ao conectar um fone, o JamesDSP fica neutro (`preset_rules.json` → `Neutro_Bypass`, regra da
> skill `musica`). O lançador `cinema` identifica o fone pelo MAC lido de
> `~/.config/musica/fones.conf` e carrega `Cinema_Supra` (curva medida de um modelo irmão do
> mesmo fabricante) para o `supra` ou `Cinema_Intra` (só a correção do transdutor: −3,8 dB em
> 196 Hz, −6,0 dB em 7,7 kHz, puramente atenuadora) para o `intra`. Crossfeed, válvula,
> convolução e reverb ficam desligados nos dois. Sem `fones.conf`, nenhum preset é carregado.

### Passo 5: tela
```bash
tv-modo so-tv       # só a TV, 4K a 60 Hz (tela do notebook desligada)
hz                  # confirma a taxa ativa e lista as disponíveis
```

### Passo 6: reprodução
```bash
cinema "<arquivo_ou_pasta>" [n_inicial] [perfil_audio]   # cinema help: referência rápida
```
- Disparado por um agente, abra como serviço do systemd:
  `systemd-run --user --unit=cinema-<rotulo> --collect -E PATH -E WAYLAND_DISPLAY -E DISPLAY -E XDG_RUNTIME_DIR -E DBUS_SESSION_BUS_ADDRESS ~/.local/bin/cinema ...`.
- Player fechando sozinho com `quit code=4` no `/tmp/mpv-cinema.log` é SIGTERM vindo de fora,
  não tecla. Em 15/11/2026 era o `musica-bluetooth-watcher` (skill `musica`) reiniciando o
  JamesDSP a cada pausa com `pkill -f "jamesdsp"`, que casava com
  `--audio-device=pipewire/jamesdsp_sink` na linha de comando do mpv. Corrigido para `pkill -x`
  e sem reinício quando o `jamesdsp_sink` não está RUNNING. Processo nunca se procura com `-f`
  por nome de sink.

### Passo 7: validação ao vivo
```bash
S=/tmp/mpv-cinema.sock
echo '{"command":["get_property","af"]}' | socat - $S | grep -o 'sofa=[^:]*'
cinema-perfil       # perfis disponíveis + gamma, deband, HRTF e shader de cor em uso
```

### Passo 8: registro
Lição que generaliza (paleta medida, condição da sessão, escolha validada) vai para
`references/casos.md`, descrita pelo traço. Detalhe daquela temporada vai para
`<pasta>/.notas-cinema.md`.

---

## 4. Controles durante a reprodução

Quatro eixos cíclicos, uma tecla por eixo, com o OSD anunciando `EIXO i/n nome`
(`ciclos.lua`, na pasta `scripts/` do mpv; o item 1 de cada eixo é o estado em que o player abre):

| Tecla | Eixo | Ciclo (em ordem) |
|---|---|---|
| **`F1`** | Imagem / cor | `cru` (limpa todos os shaders) → `frio` (`cor-frio`) → `quente` (`cor-quente`) → `vivo` (`cor-vivo`) |
| **`F2`** | Áudio | `surround-amplo-48k` (padrão, SADIE 48k) → `surround-amplo-48k-eq` (com AutoEq) → `surround-amplo` (MIT) → `surround-suave` → `estereo` |
| **`F3`** | Geometria | `original` (proporção nativa, com barras) → `16:9` (preenche esticando 12,5%) |
| **`F4`** | TV (taxa) | `60 Hz` (padrão) → `23,976 Hz` (chama `hz` no host via `flatpak-spawn`) |
| **`Shift+F1..F4`** | Volta | percorre o mesmo eixo no sentido inverso |
| **`n`** | Nitidez CAS | liga/desliga o shader AMD CAS (`~~/shaders/CAS.glsl`). O `mpv.conf` abre com ele ligado; `cru` e os perfis de cor o tiram da lista |
| **`Alt+↑` / `Alt+↓`** | Gamma | ±2 |
| **`Ctrl+←` / `Ctrl+→`** | Sincronia labial | atraso de áudio ±25 ms |
| **`b`** | Deband | liga/desliga (desligue em película) |
| **`v`** | Legenda | mostra/esconde a legenda (`sub-visibility`) |
| **`>` / `<`** | Fila | próximo / anterior na playlist |
| **`i`** | Estatísticas | resolução real, quadros atrasados, codec, renderização |
| **`Ctrl+c`** | (ignorada) | desligada de propósito: fechava o player sem querer |

Perfis, shaders, geometria e equalização mudam ao vivo. Mudança em `scripts/*.lua`,
`input.conf` ou `mpv.conf` só vale depois de reiniciar o mpv.

Perfis avulsos, fora do ciclo F2 (terminal: `cinema <alvo> [n] noite` ou `cinema-perfil <perfil>`):
- **`noite`**: SADIE 48k com compressor leve (`acompressor=threshold=0.15:ratio=2:makeup=2`), para
  mixagens de crest alto e escuta em volume baixo. Fora do ciclo para não poluir o A/B de palco.
- **`surround-amplo-48k-lfe`**: padrão + `0.35*LFE` no ramo seco, ganho final 1.4 dB, para
  mixagens com LFE ativo. Pelo `cinema-perfil` ou como 3º argumento depois do índice
  (`cinema <pasta> 1 surround-amplo-48k-lfe`).

---

## 5. Arquitetura das cadeias de áudio

Preservar o diálogo e entregar espacialidade sem agressividade:
- **Frente (seca):** `0.5*FL + 0.354*FC` (esquerdo) e `0.5*FR + 0.354*FC` (direito). O FC, onde
  vive o diálogo, não passa por convolução nem compressão.
- **Traseiros (molhados):** `c4=c4|c5=c5` passam pelo `sofalizer` com o HRTF KEMAR da SADIE II
  nativo a 48 kHz (`gain=-20`, volume 0.7) e somam ao ramo seco via `amix`.
- **Nível e limiter:** ganho final de `+1.7 dB` e limitador de pico transparente
  (`alimiter=limit=0.97`) contra clipping.
- **JamesDSP:**
  - EQ corretiva do fone lineariza o transdutor. No `supra`, a depressão de ~8 dB em 3,8 kHz é
    corrigida pelo preset `Cinema_Supra` ou pelo perfil `surround-amplo-48k-eq`. **Conferido em
    10/09/2026: essa curva é de um modelo irmão do mesmo fabricante (com ANC e pressão maior);
    não existe medição pública do modelo em uso.** O vale de 3,8 kHz é confirmado por dois rigs
    independentes e transfere entre os dois; o corte de ~9 dB no grave foi calibrado para o
    irmão e provavelmente é exagerado aqui.
  - **Regra obrigatória:** virtualização espacial, crossfeed (BS2B) e reverberação do JamesDSP
    ficam **desligados** no modo cinema, para não cancelar fase nem degradar a imagem binaural do
    mpv. Os dois presets `Cinema_*` já vêm assim.

---

## 6. Diagnóstico rápido

1. **Sem som no player:**
   - `pactl list sink-inputs short | wc -l` dando `0`: o mpv desabilitou a faixa de áudio por
     erro no grafo `lavfi` (`references/diagnostico.md`, armadilha 1).
   - Teste rápido: perfil `estereo` (`F2` ou `cinema-perfil estereo`).
2. **Micro-travamentos ou quadros perdidos:**
   - Outro player aberto na mesma mídia (`ps -ef | grep -E "vlc|mpv"`).
   - Confirme `vo=gpu-next` com `blend-subtitles=yes` e `hwdec=auto-safe` (aqui resolve para
     `vulkan`; confira `hwdec-current` pelo socket).
3. **Tela piscando:**
   - Esconda a legenda com `v`. Se o piscar parar, é subsuperfície de legenda no compositor;
     confirme `blend-subtitles=yes`.
4. **Legenda não entra em português:**
   - O `.pt-BR.srt` precisa estar na mesma pasta do vídeo, com o mesmo nome base.
