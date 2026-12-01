#!/bin/bash
# uso: palette.sh <arquivo> <ss> <dur> <rotulo>
F="$1"; SS="$2"; DUR="${3:-12}"; LBL="$4"
OUT=$(mktemp /tmp/pal-XXXXXX.txt)
ffmpeg -nostdin -v error -ss "$SS" -t "$DUR" -i "$F" -an -sn \
  -vf "fps=2,scale=480:-2,format=yuv420p10le,signalstats,metadata=print:file=$OUT" -f null /dev/null 2>/dev/null
awk -v lbl="$LBL" -v ss="$SS" -F= '
  /lavfi.signalstats/ { split($1,b,"."); k=b[3]; sum[k]+=$2+0; n[k]++ }
  END {
    y=sum["YAVG"]/n["YAVG"]; u=sum["UAVG"]/n["UAVG"]; v=sum["VAVG"]/n["VAVG"]
    s=sum["SATAVG"]/n["SATAVG"]
    printf "%-6s t=%-5s Y=%6.1f (%4.1f%%)  Ylow=%5.1f Yhigh=%6.1f  U=%6.1f (%+6.1f)  V=%6.1f (%+6.1f)  SAT=%5.1f  hue=%5.1f deg\n", \
      lbl, ss, y, y/1023*100, sum["YLOW"]/n["YLOW"], sum["YHIGH"]/n["YHIGH"], u, u-512, v, v-512, s, \
      (atan2(v-512,u-512)*180/3.14159265+360)%360
  }' "$OUT"
rm -f "$OUT"
