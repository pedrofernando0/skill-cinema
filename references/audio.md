# Cadeias de áudio

Renomeados em 01/09/2026: `estereo` (era `cru`), `surround-suave` (era `surround`),
`surround-amplo` (era `largo`), `surround-amplo-48k` (era `largo48`). Medições e relatos
antigos usam os nomes da época.

## Por que existe processamento

Mixagens de cinema/streaming de prestígio costumam ter padrão **teatral**, não de TV. Medido com EBU R128 num trecho de 3 min (caso 3.3 de `casos.md`): **−28,2 LUFS integrado**, LRA 10,6 LU, pico real −6,0 dBFS. Picos por canal: FL −12,8 · FR −12,2 · **FC −6,0** · LFE −39,5 · SL −18,4 · SR −17,7.

Duas consequências práticas. Primeiro, é muito baixo: cinema de sala escura mira aí, fone Bluetooth não. Segundo, sobram **6 dB de folga** até o teto, então dá para ganhar volume sem distorcer.

E há o problema estrutural: um player fazendo downmix ingênuo de 5.1 para estéreo soma o canal central com os frontais. O diálogo, que vive quase todo no FC, afunda no meio do resto. É a causa real do "não escuto o que falam".

## As cadeias

**Reformuladas em 31/08/2026 a partir do julgamento do usuário.** As cadeias originais faziam tudo passar pelo HRTF, com reforço de centro e compressão. O usuário ouviu e resumiu: *"o cru é o melhor perfil de todos e não deveria ser assim. A única coisa que fica faltando é o surround."*

Isso é uma especificação, não uma reclamação. O downmix cru é a base boa; falta só espacialidade. Os perfis foram refeitos sob essa regra: **preservar o `cru`, adicionar apenas o surround.**

### O desenho

O sinal se divide em dois caminhos que se somam no fim:

```
                    ┌─ frente: 0.5*FL + 0.354*FC  ──────────────┐
5.1 decodificado ───┤   (seco, coeficientes do downmix padrao)  ├─ soma ─ ganho ─ limiter
                    └─ traseiros: SL, SR → HRTF → volume V ─────┘

  perfil                  V      ganho      SOFA                                 EQ
  surround-suave         0.5   +1.9 dB    mit_kemar_normal_pinna     (44,1 kHz)  nenhuma
  surround-amplo         0.7   +1.7 dB    mit_kemar_normal_pinna     (44,1 kHz)  nenhuma
  surround-amplo-48k     0.7   +1.7 dB    sadie2_D2_kemar_48k        (48 kHz)    nenhuma
  surround-amplo-48k-eq  0.7   -4.7 dB    sadie2_D2_kemar_48k        (48 kHz)    AutoEq do modelo irmão (biquad)
  estereo                 -        -      nenhum                                 nenhuma
```

> ⚠️ **01/09/2026: o ramo molhado esteve mudo desde que a cadeia foi escrita
> (armadilha 25).** O `pan` pedia `SL`/`SR` num layout `5.1`, que só tem `BL`/`BR`:
> silêncio sem erro. As medições abaixo que citam `surround`/`largo` refletem, na
> prática, o ramo seco + o ganho do perfil. O conserto (índices `c4=c4|c5=c5`) foi
> **aplicado em 01/09/2026** com o aval do usuário e verificado por medição: nível global
> inalterado, A/B honesto sem recasar. Na mesma medição apareceu o ganho ~24 dB maior do
> SOFA SADIE, casado com `gain=-20` (armadilha 27).

**A frente nunca toca no convolvedor.** O diálogo vive quase todo no FC; passá-lo por HRTF era a causa do "afundado". Agora ele sai exatamente como no `cru`.

**Os perfis padrão não têm compressor.** A faixa dinâmica medida é 17,4 dB, idêntica à do `estereo`. A cadeia antiga entregava 18,2 contra 22,0 do HRTF puro: comia 3,8 dB, e era isso que soava flácido. Exceção: o perfil avulso **`noite`** (recriado em 01/09/2026 a pedido do usuário): cadeia padrão + `acompressor=threshold=0.15:ratio=2:makeup=2` antes do ganho final, para mixagens de crest alto em fone. Medido em filme com alto crest factor (24,4 dB): média −31,9 → −25,9 dB, pico −5,9 dB (sem risco de clipping). Vai soar mais alto, e esse é o objetivo; custa dinâmica de propósito.

**Atenção ao nível:** os perfis com surround ficam 1,7–1,9 dB acima do `estereo` (o viés da armadilha 16); entre si, casados a ±0,4 dB depois do conserto da armadilha 25 e do `gain=-20` do SADIE (armadilha 27). Detalhes nessas armadilhas, em `diagnostico.md`.

### Números que sustentam o desenho

Medidos em E03, 30 s a partir de 20:00, com `volumedetect`:

| | médio | pico | faixa dinâmica | agudos >4 kHz relativos |
|---|---|---|---|---|
| `cru` (downmix) | −28,8 dB | −11,4 dB | 17,4 dB | −21,3 dB |
| Só HRTF, sem compressor | −32,2 dB | −10,2 dB | 22,0 dB | −10,9 dB |
| Cadeia antiga (rejeitada) | −23,5 dB | −5,3 dB | 18,2 dB | −11,8 dB |
| **`surround`** | **−28,6 dB** | **−11,2 dB** | **17,4 dB** | - |

**A hipótese de que o HRTF escurecia foi medida e refutada**: a cadeia antiga tinha *mais* brilho relativo que o downmix. O problema nunca foi espectro. Foi compressão mais recuo do diálogo, e nenhuma métrica de nível captura o segundo: é percepção de distância.

Lição: meça para descartar hipóteses erradas, mas **decida pelo ouvido de quem assiste**. O julgamento do usuário achou o que o `volumedetect` não acha.

### Ajustar

**Falta largura:** suba o `volume` do ramo molhado (0.5 no `surround-suave`, 0.7 nos `surround-amplo*`). Espalha mais, ao custo de puxar atenção para trás.
**Surround chamando atenção demais:** baixe para 0.35.
**Diálogo baixo:** *não* mexa no HRTF. Aumente o coeficiente do FC no ramo seco (0.354 → 0.45), que é cirúrgico.
**Grave fraco:** o LFE está fora, fiel ao downmix padrão do ffmpeg (que descarta LFE). Somar `+0.35*LFE` no ramo seco devolve grave abaixo de 120 Hz, mas aí não é mais "o `cru` com surround", e o nível precisa ser recasado. Esse perfil existe como avulso: `surround-amplo-48k-lfe` (`cinema-perfil surround-amplo-48k-lfe`), medido no caso 3.5 de `casos.md`.

Depois de qualquer mudança, recase o nível com o `cru` antes de pedir opinião. Ver armadilha 16.

## HRTF: qual SOFA usar

**Case o SOFA com a taxa da fonte.** O MIT KEMAR é medido a 44,1 kHz; com fonte 48 kHz e fone
a 48 kHz, o `sofalizer` reamostra na entrada e na saída: duas conversões. O SADIE II
(Universidade de York, **mesma cabeça artificial KEMAR**) é nativo a 48 kHz e não tem nenhuma.

Como quase toda mídia moderna é 48 kHz, **`surround-amplo-48k` é a escolha padrão** (e o
padrão do `cinema`); `surround-amplo` só faz sentido para fonte 44,1 kHz. Confirme a taxa
antes de decidir:

```bash
ffprobe -v error -select_streams a -show_entries stream=sample_rate,channels -of csv=p=0 "<arquivo>"
echo '{"command":["get_property","audio-params/samplerate"]}' | socat - /tmp/mpv-cinema.sock
```

⚠️ **Até o conserto da armadilha 25 os dois perfis entregavam o mesmo sinal** (ramo
molhado mudo): as escolhas entre eles foram entre arquivos idênticos, não entre timbres
de HRTF. O A/B entre os dois só passa a valer depois do conserto.

## Sincronia labial: NÃO invente problema

**Verificado com o usuário em 01/09/2026: com `audio-delay=0` não há delay perceptível** neste
caminho (mpv flatpak → PipeWire → LDAC): o PipeWire compensa a latência do Bluetooth
sozinho. A recomendação antiga (resíduo típico de 0,15–0,25 s) **não se sustentou**. Só
toque em `audio-delay` se **o usuário** disser que está fora de sincronia; o ajuste é
`Ctrl+←/→`, 25 ms por passo. Detalhes na armadilha 23.

## Dolby Atmos: não serve

Alguns releases trazem E-AC3 com metadados JOC (Atmos real). **Nenhum decodificador JOC existe no Linux**: o ffmpeg descarta os objetos e entrega o leito 5.1. Trocar resolução por "Atmos" é perda pura.
