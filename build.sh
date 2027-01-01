#!/bin/zsh
# Builds smpl3d.zip: ./build.sh   Builds and tests it: ./build.sh test
set -e
cd "$(dirname "$0")"
[ -f ../env.sh ] && source ../env.sh
python3 make.py
# Keeps this computer's folder names out of the plugin.
sep=$'\x1f'
export CARGO_ENCODED_RUSTFLAGS="--remap-path-prefix=$HOME=home${sep}--remap-path-prefix=$PWD=smpl3d${sep}--remap-path-prefix=${CARGO_HOME:-$HOME/.cargo}=cargo"
cargo build -q --release --target wasm32-unknown-unknown -p smpl3d-plugin
cargo run -q --release -p pack -- target/wasm32-unknown-unknown/release/smpl3d_plugin.wasm package/smpl3d.wasm
rm -f smpl3d.zip
(cd package && zip -qrX ../smpl3d.zip . -x 'tests/*' -x '.*')
if [ "$1" = test ]; then
  CLI=${SOLIDCRAFT_CLI:-/Applications/SolidCraft.app/Contents/MacOS/solidcraft-cli}
  python3 cases.py
  ln -sfn package smpl3d
  "$CLI" plugin check smpl3d.zip
  "$CLI" plugin test smpl3d --require-cases
fi
