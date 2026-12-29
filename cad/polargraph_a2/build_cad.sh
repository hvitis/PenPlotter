#!/usr/bin/env bash
# Rebuild STL files, .3mf plates and the data of the 3D guide. With --film also render the build film.
set -euo pipefail
cd "$(dirname "$0")"
python="${PYTHON:-python3}"   # needs cadquery and trimesh; Pillow for --film
blender="${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}"
"$python" parts.py
"$python" pack.py
cd animation
scene() { "$blender" -b --python-exit-code 1 -P scene.py -- "$@"; }
scene --export ../../../assets/polargraph3d
if [[ "${1:-}" == "--film" ]]; then
    frames="$(mktemp -d)"
    out=../../../docs/images/polargraph_a2
    scene --frames 0 1068 "$frames" & a=$!
    scene --frames 1068 2136 "$frames" & b=$!
    scene --frames 2136 3204 "$frames" & c=$!
    wait $a; wait $b; wait $c
    "$python" film.py "$frames" "$out/build_en.mp4" --lang en
    "$python" film.py "$frames" "$out/build_pl.mp4" --lang pl
    echo "Frames kept in $frames"
fi
