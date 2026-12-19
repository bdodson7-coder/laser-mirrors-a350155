#!/bin/bash
# Reproduces FAMILY.md sections 4.4-4.6 (free rings, L-frames, self-similar rings) around
# concrete cores.  One idle-priority thread; about 2 minutes.  Output: ring_checks.log
export MSYS_NO_PATHCONV=1 MSYS2_ARG_CONV_EXCL="*"   # board args start with '/' or '\'
cd "$(dirname "$0")"
K16='\\\|/.\|\\/'                      # 2022 3x3 seed (16)
K96='\\.\\|.\\\.|./.\.|.\\/.|\\.//'    # 2022 5x5 core (96)
K5_472=$(sed -n 1p inner472.txt | tr -d '\r')
K3_472=$(sed -n 2p inner472.txt | tr -d '\r')
K3_120=$(sed -n 3p inner472.txt | tr -d '\r')
echo "## 4.4 free 1-thick ring, every entry port"
printf "K16 -> 5x5: ";  ./ringfree_conc.exe 1 "$K16" | grep DONE
printf "K96 -> 7x7: ";  ./ringfree_conc.exe 1 "$K96" | grep DONE
while read -r name core; do core="${core%$'\r'}"; printf "%s: " "$name"; ./ringfree_conc.exe 1 "$core" | grep DONE; done < records.txt
echo "## 4.5 one-row-one-column frames (core at offset r0 c0 inside N+1)"
while read -r name core; do core="${core%$'\r'}"; m=$(( $(echo "$core" | cut -d'|' -f1 | wc -c) - 1 ))
  for off in "0 0" "0 1" "1 0" "1 1"; do printf "%s: " "$name"; ./ringfree_off.exe $((m + 1)) $off "$core" | cut -d' ' -f1-8; done; done < records.txt
echo "## 4.6 self-similar parametric rings (entry T0)"
for L in 1 2; do printf "K96 L=$L: "; ./paramring.exe 5 $L "$K96" | grep DONE; done
for L in 1 2 3; do printf "K16 L=$L: "; ./paramring.exe 3 $L "$K16" | grep DONE; done
for L in 1 2; do printf "472 inner5 L=$L: "; ./paramring.exe 5 $L "$K5_472" | grep DONE; done
for L in 1 2 3; do printf "472 inner3 L=$L: "; ./paramring.exe 3 $L "$K3_472" | grep DONE; done
for L in 1 2 3; do printf "120 inner3 L=$L: "; ./paramring.exe 3 $L "$K3_120" | grep DONE; done
i=0; while read -r core; do core="${core%$'\r'}"; i=$((i+1)); for L in 1 2; do printf "120 orientation %d L=%d: " $i $L; ./paramring.exe 5 $L "$core" | grep DONE; done; done < ../scan/o120.txt
