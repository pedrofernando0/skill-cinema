# Calibração: TV, cadeia e o que medir

Levantado em 31/08/2026. Este arquivo existe porque o usuário pediu que a calibração
parasse de ser opinião: **passe os números e o padrão de teste, não a impressão.**

## A regra

**Toda vez que o usuário for assistir, entregue os dados de calibração** (modo de imagem,
temperatura de cor, gamma, o que desligar) junto com a pergunta sobre condições da
sala. Não espere o pedido. Se algo já foi calibrado numa sessão anterior, diga o que
ficou valendo em vez de recomeçar do zero.

## Os padrões de teste

```bash
calibrar        # do primeiro padrão em diante
calibrar 5      # a partir do 5º
```

`>` e `<` andam entre eles. Cada padrão traz a instrução na própria tela.

Ficam em `~/calibracao-tv/`, gerados localmente em 31/08/2026 por `scripts/gen_padroes.py`
(o repositório não traz os vídeos; o README mostra como gerar):

| Arquivo | Ajusta | Como se lê |
|---|---|---|
| `01-pluge.mkv` | **Brilho** (nível de preto) | baixe até a barra +2 IRE sumir, suba até ela reaparecer de leve |
| `02-branco.mkv` | **Contraste** (nível de branco) | suba até 100 IRE ficar branco, recue até distinguir 95/98/100 |
| `03-rampa.mkv` | gamma, banding | rampa lisa; os 20 degraus todos distintos |
| `04-barras.mkv` | cor, tinta, temperatura | barras 75% Rec.709; Cor e Tinta no centro |
| `05-geometria.mkv` | **overscan** | a moldura branca fina tem de aparecer inteira nos 4 lados |
| `06-nitidez.mkv` | nitidez, realce de borda | baixe até sumir o halo branco nas linhas de 1 px |
| `07-cinza50.mkv` | uniformidade do painel | diagnóstico, não tem ajuste |
| `08-preto.mkv` | vazamento de luz | sala escura; se o preto parecer cinza, volte ao 01 |

### Como foram feitos (importa para confiar neles)

Autorados **direto em YUV 10-bit, bt709, range limitado** (preto 64, branco 940) por
`numpy`, sem passar por RGB: o código que o padrão pede é o código que sai no arquivo.
Encodados em **HEVC lossless** (`-x265-params lossless=1`), e os níveis foram conferidos
no round-trip: decodificado, o PLUGE devolve exatamente `[29, 46, 82, 99]` sobre fundo 64.

**Não regenere com CRF.** Com `-crf 18` o QP médio ficou em 24,7 e a quantização mexe
justamente nos degraus que o padrão existe para medir.

Regenerados em 01/09/2026 só para reescrever o texto queimado na tela (acentuado e
sem jargão, a pedido do usuário): mesmo método, mesmos valores, round-trip re-conferido.
Conferido de novo em 01/12/2026: a saída atual do `gen_padroes.py`, codificada com o comando
do README, devolve as barras do PLUGE em `29/46/82/99` pixel a pixel.
O texto é composto no plano Y fora das regiões de medição.

### Armadilha do próprio PLUGE

As barras de **-4 e -2 IRE estão abaixo do preto de vídeo**. Nesta cadeia
(mpv → GPU → HDMI) elas são cortadas antes de chegar na TV, então é normal nunca
aparecerem, e por isso o método na tela se apoia na barra **+2**, que sozinha basta.
Se as negativas aparecerem, aí sim o brilho está alto demais.

### Por que o `calibrar` zera o equalizador do mpv

Calibrar a TV enquanto o mpv aplica gamma calibra a **soma dos dois**, e o ajuste
morre na primeira troca de perfil de imagem (`img-cru`). O script zera
`gamma`, `brightness`, `contrast`, `saturation` e `hue` pelo socket antes de começar.

## Configurações da TV, em ordem de impacto

O EDID desta TV traz um fabricante sem PNP ID registrado, então não há perfil pronto no
RTINGS. Os nomes de menu variam; a coluna "procure por" tem os apelidos mais comuns.

Menu típico: `Configurações → Imagem → Modo de imagem`. Em interfaces que abrem o menu rápido
sobre o vídeo (tecla de opções do controle): `Configurações de imagem → Modo de imagem`, e
`Ajustes avançados` para o resto.

### 1. Modo de imagem → **Filme**

**Esta TV não tem Filmmaker Mode** (conferido no menu em 31/08/2026). O equivalente é
**Filme / Movie / Cinema**. Nunca Vívido, Dinâmico, Padrão, Esportes. O Filmmaker Mode é um preset padronizado que
desliga suavização de movimento, nitidez e redução de ruído e fixa temperatura e
proporção corretas. É o ponto de partida que o RTINGS usa nas próprias medições.

### 2. Temperatura de cor → **Quente / Warm / Warm2**

O branco de referência do Rec.709 é **D65, ~6504 K**. O padrão de fábrica costuma ser
frio (9000–13000 K) porque parece mais brilhante na loja. "Quente" é o que chega perto
de D65, e é o ajuste que mais muda a impressão de cor, mais que qualquer filtro que se
aplique no player.

### 3. Brilho → pelo padrão **01**

Esse controle define o nível de **preto**, não a luz da tela. Errado para cima, lava o
preto; para baixo, come sombra. Em fotografia escura (sombra constante), é o ajuste de
maior consequência prática.

### 4. Contraste → pelo padrão **02**

Define o nível de **branco** e onde começa o clipping.

### 5. Luz de fundo (Backlight / OLED Light) → baixo

*Este* é o controle de luz da tela. O alvo de referência para SDR é **~100 cd/m²**
(BT.1886, medido com preto em 0,05 cd/m²). Numa sala totalmente escura à meia-noite
isso costuma cair para algo entre 20 e 35 numa escala de 100. Não afeta precisão de
cor; afeta conforto e o quanto o preto vaza.

### 6. Gamma → **2.4** em sala escura, **2.2** com alguma luz

BT.1886 define gamma 2.4 como o EOTF de referência para SDR. Se a TV só der números
soltos (−2…+2, ou 1/2/3), escolha o que deixa a escada do padrão 03 com todos os
degraus distintos e o passo visualmente uniforme. **2.4 aprofunda a sombra**: em cenas escuras
isso tanto pode ficar bonito quanto esconder detalhe; decida com o padrão 03 e confirme
numa cena real.

### 7. Desligar

| Desligue | Procure por | Por quê |
|---|---|---|
| Suavização de movimento | Motion, TruMotion, Motionflow, MEMC, Clear Motion | cinema é 23,976 fps; interpolar mata a cadência nativa |
| Redução de ruído | NR, MPEG NR, Digital Clean View | apaga grão e detalhe fino justamente em cena escura |
| Contraste dinâmico | Dynamic Contrast, Contraste adaptativo | muda o gamma cena a cena: desfaz a calibração em tempo real |
| Realce de borda | Super resolução, Detalhe, Edge Enhancement | inventa contorno |
| Sensor de luz / Eco | Economia de energia, Ambient Light | mexe no brilho sozinho |
| Local dimming | se piscar no padrão 08 | blooming e pulsação em cena escura |

Nitidez ao mínimo (ou ao ponto neutro) pelo padrão 06. Tonalidade/Tint no centro.

### 8. Ajuste de tela → **Original / Just Scan / 1:1 / Ponto a Ponto**

Pelo padrão 05. Overscan corta a borda **e** força uma reescala: perde nitidez real
de graça. Aqui a fonte é 3840×2160 num painel 3840×2160: qualquer reescala é perda pura.

### 9. Rótulo da entrada HDMI → **PC**

Em muitas TVs renomear a entrada para "PC" habilita croma 4:4:4 e desliga processamento
pesado. Confira no padrão 06: com 4:4:4 o texto fino fica limpo, sem franja colorida.

### 10. HDMI Deep Color → **ligado**, na entrada em uso

Procure por "HDMI UHD Color", "HDMI Deep Color", "Sinal HDMI Avançado". Sem isso muitas
TVs limitam a entrada a 8 bits / 4:2:0, e o banding em gradiente escuro
piora de forma visível.

### 11. HDR: **não ligue**

Os arquivos são SDR bt709 (medido). Forçar HDR lava a imagem. Já está em `sistema.md`.

### 12. Faixa de preto HDMI: RESOLVIDO, deixe como está

Lido em 31/08/2026 com `drm_info` e `edid-decode`, depois de instalar os dois:

- conector `HDMI-A-2`: **`Broadcast RGB = Automatic`**
- EDID: **`RGB quantization: Selectable (via AVI Q)`** e `YCbCr quantization: Selectable (via AVI YQ)`

A TV declara que aceita a faixa sinalizada pelo InfoFrame, e o driver a sinaliza. **Não há
descasamento e não há nada a ajustar**: deixe em `Automatic`. Se um dia o preto parecer
lavado ou esmagado nos padrões 01/02, os outros valores existem:

```bash
drm_info | grep -A2 "Broadcast RGB"     # Automatic | Full | Limited 16:235
```

### 13. Taxa de atualização decide croma e profundidade de bits

**A descoberta mais consequente da calibração**, e ela não está em nenhum menu da TV.

O EDID limita o enlace a **600 MHz de character rate** (HDMI 2.0), e o conector está com
**`max bpc = 12`**. A conta do que cabe:

| modo | banda | cabe? |
|---|---|---|
| 4K @ 60 Hz · 8-bit 4:4:4 | 594 MHz | no limite |
| 4K @ 60 Hz · 10-bit 4:4:4 | 742 MHz | **não** |
| 4K @ 60 Hz · 12-bit 4:4:4 | 891 MHz | **não** |
| 4K @ 60 Hz · 12-bit 4:2:0 | 446 MHz | sim |
| **4K @ 23,976 Hz · 12-bit 4:4:4** | **445 MHz** | **sim** |

A 60 Hz não existe combinação com croma cheio *e* profundidade extra: o driver tem de
escolher, e com `max bpc = 12` ele desce para **4:2:0**, que corta a resolução de croma
pela metade. Isso amolece a borda da legenda amarela e o detalhe fino de cor.

A **23,976 Hz tudo cabia com folga**, mas em 06/09/2026 o usuário avaliou em teste A/B
em plano-sequência longo e **fixou 60 Hz como padrão definitivo para todos os filmes**
("Vi e gostei."). A 60 Hz o painel da TV entrega a fluidez contínua sem
a sensação de passos discretos e perda de fluidez em movimentos rápidos. O modo 23,976 Hz
permanece acessível via tecla `F4` ou `hz 24`.

```bash
hz 60     # 60 Hz: padrão de reprodução fixado em 06/09/2026
hz        # lista a taxa atual e as disponíveis
```

## Áudio

O som vai para o fone, então os ajustes da TV não entram na cadeia. Se um dia usar os
alto-falantes dela, desligue os "modos" (surround virtual, volume automático,
realce de diálogo): eles fazem no áudio o que o modo Vívido faz na imagem.

Mixagens teatrais ficam em torno de **−28,2 LUFS**, bem abaixo do nível de referência, e é por isso que
o ANC deixa de ser conforto e vira necessidade, e por isso a cadeia de áudio tem
`volume=1.7dB` no fim em vez de nada.

**O AutoEq não tem nenhum dos dois fones daqui** (conferido no `results/INDEX.md` do
repositório em 31/08/2026; a entrada mais parecida com o `intra` é de outro driver da mesma
linha). Regra geral: sem medição do modelo certo, EQ paramétrico é chute com casas decimais.

Duas exceções conscientes, cada uma com seu motivo:

- **`supra`:** em 10/09/2026 foi adotada a curva medida de um modelo irmão do mesmo fabricante
  (com ANC e pressão maior), no preset `Cinema_Supra` e nos 7 biquads do perfil
  `surround-amplo-48k-eq`. O vale de ~8 dB em 3,8 kHz aparece em dois rigs independentes e
  transfere entre os dois modelos; o corte de ~9 dB abaixo de 200 Hz foi calibrado para o irmão,
  que mede com mais grave, e provavelmente é exagerado aqui. O pedido de medição do modelo em
  uso no AutoEq é de 2022 e nunca foi atendido.
- **`intra`:** o `Cinema_Intra` não usa curva publicada. É a mediana ponto a ponto das curvas
  musicais da skill `musica` para esse fone, o que sobra em comum entre elas: a correção do
  transdutor (`sistema.md`, Fones).

## Referências

Ordenadas por quanto valem aqui.

| Fonte | Para quê |
|---|---|
| [RTINGS](https://www.rtings.com/) | reviews com medição e configurações recomendadas por modelo; a TV daqui não tem perfil, mas a metodologia e os guias gerais valem |
| [Filmmaker Mode (UHD Alliance)](https://filmmakermode.com/) | o que o preset padroniza e por quê |
| [AVS HD 709](https://archive.org/details/avs-hd-709-blu-ray-mp4-calibration) | conjunto grátis e clássico de padrões Rec.709, se um dia precisar de mais que os oito daqui |
| [ITU-R BT.1886](https://en.wikipedia.org/wiki/ITU-R_BT.1886) | o EOTF de referência do SDR: gamma 2.4, branco 100 cd/m², preto 0,05 cd/m² |
| ITU-R BT.709 | primárias e ponto branco D65 (~6504 K) |
| [AutoEq](https://github.com/jaakkopasanen/AutoEq) | EQ paramétrico por modelo de fone, a partir de medição real; sem entrada para os dois fones daqui |
| Spears & Munsil UHD HDR Benchmark | disco de referência pago, se algum dia quiser ir além dos padrões locais |

## Como medir a paleta de uma obra

Antes de propor qualquer perfil de cor, **meça**. Não descreva a paleta de memória:
palpites visuais ("parece frio e teal") já foram medidos e refutados na prática (média âmbar).

```bash
~/.agents/skills/cinema/scripts/palette.sh "<arquivo>" <segundo> 12 "<rótulo>"
```

Saída em 10 bits: neutro de croma é **512**; `U` abaixo de 512 puxa amarelo, acima puxa
azul; `V` acima de 512 puxa vermelho, abaixo puxa verde. `SAT` é sobre a mesma escala
de 1023, então 20 é pouquíssimo.

Rode em cenas de ambientes diferentes: a paleta muda por cenário, e uma amostra só
mente. Casos já medidos ficam em `casos.md`, descritos pelo traço.
