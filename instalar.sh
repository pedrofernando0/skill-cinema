#!/usr/bin/env bash
# instalar.sh — liga os arquivos de sistema/ no $HOME, no mesmo caminho relativo.
#   ./instalar.sh             instala (pode rodar de novo: o que ja esta certo fica como esta)
#   ./instalar.sh --dry-run   so mostra o que faria
#
# Tres modos, escolhidos por arquivo:
#   link    padrao: symlink para o repositorio (o mpv flatpak le a home inteira, host:ro)
#   copia   presets do JamesDSP: o flatpak dele nao enxerga a home, entao um symlink
#           para fora de ~/.var/app/me.timschneeberger.jdsp4linux quebraria
#   modelo  arquivo com @HOME@ (mpv.conf): copiado com @HOME@ trocado pelo $HOME,
#           porque o caminho do SOFA dentro de um grafo lavfi nao aceita ~ nem ~~/
# Um *.example so e copiado (sem o sufixo) quando o arquivo real ainda nao existe.
# Alvo que e arquivo comum e difere do repositorio vira <arquivo>.bak-<data> antes.
set -euo pipefail

RAIZ=$(cd "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")" && pwd)
SISTEMA="$RAIZ/sistema"
DRY=0
case "${1:-}" in
  --dry-run) DRY=1 ;;
  "") ;;
  *) echo "uso: $0 [--dry-run]"; exit 1 ;;
esac
DATA=$(date +%Y%m%d-%H%M%S)
AVISOS=0

faz() { if ((DRY)); then echo "   [dry-run] $*"; else "$@"; fi; }
aviso() { echo "AVISO: $*"; AVISOS=$((AVISOS + 1)); }

guarda() {  # move um arquivo comum para o lado antes de substitui-lo
  local alvo=$1 bak="$1.bak-$DATA"
  # o mpv tenta carregar todo arquivo visivel de scripts/ e reclama de *.bak-*
  [[ "$(basename "$(dirname "$alvo")")" == scripts ]] && bak="$(dirname "$alvo")/.$(basename "$alvo").bak-$DATA"
  echo "   backup: ${bak/#$HOME/\~}"
  faz mv "$alvo" "$bak"
}

instala_conteudo() {  # copia ou modelo: $1 = arquivo pronto, $2 = alvo
  local pronto=$1 alvo=$2
  if [[ -f "$alvo" && ! -L "$alvo" ]] && cmp -s "$pronto" "$alvo"; then
    echo "ok      ${alvo/#$HOME/\~}"; return 0
  fi
  echo "copia   ${alvo/#$HOME/\~}"
  if [[ -L "$alvo" ]]; then faz rm "$alvo"; elif [[ -e "$alvo" ]]; then guarda "$alvo"; fi
  faz mkdir -p "$(dirname "$alvo")"
  faz cp "$pronto" "$alvo"
}

TMP=$(mktemp -d); trap 'rm -rf "$TMP"' EXIT

while IFS= read -r -d '' src; do
  rel=${src#"$SISTEMA"/}
  alvo="$HOME/$rel"

  if [[ "$rel" == *.example ]]; then
    real=${alvo%.example}
    if [[ -e "$real" ]]; then echo "ok      ${real/#$HOME/\~} (local, nao versionado)"
    else
      echo "copia   ${real/#$HOME/\~} (modelo: preencha os valores)"
      faz mkdir -p "$(dirname "$real")"; faz cp "$src" "$real"
      aviso "preencha ${real/#$HOME/\~}"
    fi
    continue
  fi

  if grep -q '@HOME@' "$src"; then
    sed "s|@HOME@|$HOME|g" "$src" > "$TMP/pronto"
    instala_conteudo "$TMP/pronto" "$alvo"
  elif [[ "$rel" == .var/app/me.timschneeberger.jdsp4linux/* ]]; then
    instala_conteudo "$src" "$alvo"
  else
    if [[ -L "$alvo" && "$(readlink "$alvo")" == "$src" ]]; then
      echo "ok      ${alvo/#$HOME/\~}"; continue
    fi
    echo "link    ${alvo/#$HOME/\~}"
    if [[ -L "$alvo" ]]; then faz rm "$alvo"
    elif [[ -f "$alvo" ]] && cmp -s "$src" "$alvo"; then faz rm "$alvo"   # identico: nada a guardar
    elif [[ -e "$alvo" ]]; then guarda "$alvo"
    fi
    faz mkdir -p "$(dirname "$alvo")"
    faz ln -s "$src" "$alvo"
  fi
done < <(find "$SISTEMA" -type f -print0 | sort -z)

# Arquivos grandes que o repositorio nao traz: so confere e avisa.
for sofa in sadie2_D2_kemar_48k.sofa mit_kemar_normal_pinna.sofa; do
  [[ -f "$HOME/.config/mpv/hrtf/$sofa" ]] || aviso "falta ~/.config/mpv/hrtf/$sofa (veja o README, secao HRTF)"
done
ls "$HOME"/calibracao-tv/*.mkv >/dev/null 2>&1 || aviso "sem padroes de teste em ~/calibracao-tv (opcional, veja o README)"
for cmd in flatpak ffmpeg ffprobe socat uvx; do
  command -v "$cmd" >/dev/null 2>&1 || aviso "comando ausente: $cmd"
done
flatpak info io.mpv.Mpv >/dev/null 2>&1 || aviso "mpv flatpak (io.mpv.Mpv) nao instalado"

((DRY)) && echo "(dry-run: nada foi alterado)"
echo "concluido, $AVISOS aviso(s)."
