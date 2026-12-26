#!/bin/sh
# Gets Octavian's ears and voice, about 1.2 GB. Afterwards both work offline. Safe to run again.
# Everything goes in ~/.octavian. To undo, delete that folder.
set -e
home="$HOME/.octavian"; mkdir -p "$home/whisper" "$home/kokoro"
get() { [ -s "$2" ] || { curl -fsSL --retry 3 -o "$2.part" "$1" && mv "$2.part" "$2"; }; }
hf=https://huggingface.co/Systran/faster-whisper-small/resolve/536b0662742c
kk=https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0
for f in config.json tokenizer.json vocabulary.txt model.bin; do get "$hf/$f" "$home/whisper/$f" & done
get "$kk/kokoro-v1.0.onnx" "$home/kokoro/kokoro-v1.0.onnx" &
get "$kk/voices-v1.0.bin" "$home/kokoro/voices-v1.0.bin" &
[ -d "$home/venv" ] || uv venv -q --python 3.13 "$home/venv"
uv pip install -q --python "$home/venv/bin/python" faster-whisper==1.2.1 kokoro-onnx==0.6.1
wait
for f in whisper/config.json whisper/tokenizer.json whisper/vocabulary.txt whisper/model.bin kokoro/kokoro-v1.0.onnx kokoro/voices-v1.0.bin; do
  [ -s "$home/$f" ] || { echo "Missing: $f. Run this again."; exit 1; }
done
echo "Voice is ready."
