#!/bin/zsh
# Calm Agnes, from tools/blender/agnes_human.py to assets/hd/calm_*:   tools/blender/agnes_calm/make.sh [fit drape dress pack]
# With no steps named it runs all of them but the drape, which is run too when it is missing. pose.json: her bones on the title page.
cd "${0:A:h}"; W=../work/calm; mkdir -p $W; cp pose.json $W/
steps=(fit dress pack); [[ -f $W/dress.npz ]] || steps=(fit drape dress pack); [[ $# -gt 0 ]] && steps=($@)
for s in $steps; do blender -b -P $s.py $([[ $s == dress ]] && echo -- --view) > $W/$s.log 2>&1; grep -E "Error:|^  File|MORPH|SIM|BUILT|TOTAL" $W/$s.log; done
