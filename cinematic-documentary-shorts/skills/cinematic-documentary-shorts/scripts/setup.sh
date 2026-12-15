#!/bin/bash
# One-time setup in the cloud workspace (~3 min). Everything runs in the cloud: never on the user's PC.
set -e
P=${1:-/home/claude/proj}; A=/home/claude/assets
mkdir -p $P $A/fonts ~/.fonts
command -v ffmpeg >/dev/null && command -v gcc >/dev/null && command -v fc-cache >/dev/null || { echo 'needs ffmpeg, gcc and fontconfig on the image'; exit 1; }
pip install --break-system-packages -q cairocffi soundfile pedalboard scipy opencv-python-headless 2>&1 | grep -v WARN || true
pip install --break-system-packages -q --no-deps kokoro-onnx tinysoundfont
pip install --break-system-packages -q onnxruntime espeakng-loader phonemizer-fork colorlog 2>&1 | grep -v WARN || true
R=https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0
[ -f $A/kokoro.onnx ] || curl -sL -o $A/kokoro.onnx $R/kokoro-v1.0.onnx
[ -f $A/voices.bin ] || curl -sL -o $A/voices.bin $R/voices-v1.0.bin
[ -f $A/gu.sf2 ] || curl -sL -o $A/gu.sf2 https://raw.githubusercontent.com/mrbumpy409/GeneralUser-GS/main/GeneralUser-GS.sf2
NE=https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson
for f in ne_50m_land:land50 ne_50m_lakes:lakes50 ne_50m_admin_1_states_provinces_lines:states50 ne_50m_rivers_lake_centerlines:rivers50 ne_10m_rivers_lake_centerlines:rivers10 ne_10m_coastline:coast10; do
  [ -f $A/${f#*:}.geojson ] || curl -sfL -o $A/${f#*:}.geojson $NE/${f%%:*}.geojson; done
G=https://raw.githubusercontent.com/google/fonts/main
for p in apache/specialelite/SpecialElite-Regular.ttf apache/homemadeapple/HomemadeApple-Regular.ttf ofl/cinzel/Cinzel%5Bwght%5D.ttf \
  ofl/playfairdisplay/PlayfairDisplay%5Bwght%5D.ttf ofl/cormorantgaramond/CormorantGaramond%5Bwght%5D.ttf ofl/notosansrunic/NotoSansRunic-Regular.ttf \
  ofl/oldstandardtt/OldStandard-Regular.ttf ofl/oldstandardtt/OldStandard-Bold.ttf ofl/courierprime/CourierPrime-Regular.ttf \
  ofl/courierprime/CourierPrime-Bold.ttf ofl/unifrakturmaguntia/UnifrakturMaguntia-Book.ttf ofl/montserrat/Montserrat%5Bwght%5D.ttf; do
  f=$(basename "$p" | sed 's/%5B/[/;s/%5D/]/'); [ -f "$A/fonts/$f" ] || curl -sfL -o "$A/fonts/$f" "$G/$p" || echo "font fail $p"; done
cp $A/fonts/*.ttf ~/.fonts/ && fc-cache -f >/dev/null
SK=$(dirname "$0")/..
cp $SK/engine/*.py $SK/engine/fx.c $P/ && cp $SK/scripts/*.py $P/ && mkdir -p $P/out && sed -i "s#/home/claude/proj#$P#g" $P/*.py
gcc -O3 -march=native -ffast-math -fopenmp -shared -fPIC -o $P/fx.so $P/fx.c
fc-list | grep -qi montserrat || { echo 'caption font Montserrat missing'; exit 1; }
echo "setup done -> $P"
