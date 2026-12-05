#!/usr/bin/env bash
# Prepara o rtl_433 (merbanan, GPL-2.0-or-later) embarcado no PT2VHF SDR Tool.
#
# Uso: packaging/prepare_rtl433.sh [windows|native] [saida]
#   windows (padrão): baixa o pacote oficial win-x64 da release fixada, confere
#                     SHA-256 e usa o executável estático (sem DLLs)
#   native: compila a mesma tag a partir do código-fonte (testes Linux/macOS),
#           só com entrada de arquivo/rtl_tcp (sem librtlsdr/SoapySDR/OpenSSL)
#
# Em ambos os casos o código-fonte correspondente (git archive do commit
# fixado, conferido pelo hash do commit) e a licença vão para <saida>.
set -euo pipefail

TARGET="${1:-windows}"
OUT="${2:-packaging/rtl_433}"
mkdir -p "$OUT"; OUT="$(cd "$OUT" && pwd)"
TAG="25.12"
COMMIT="ea7d504877df751a202432d47dbb0c425ab0a93c"
BIN_URL="https://github.com/merbanan/rtl_433/releases/download/$TAG/rtl_433-win-x64-$TAG.zip"
BIN_SHA256="ed42651d2a2a94f6419f7675955bd65449d8247e27822c65c363595b715b7de6"
HERE="$(cd "$(dirname "$0")" && pwd)"
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT

check() {  # arquivo sha256
  local got
  got="$(sha256sum "$1" | cut -d' ' -f1)"
  [ "$got" = "$2" ] || { echo "SHA-256 inválido para $1: $got" >&2; exit 1; }
}

rm -rf "$OUT"; mkdir -p "$OUT/source"
git -c advice.detachedHead=false clone --quiet --depth 1 --branch "$TAG" \
  https://github.com/merbanan/rtl_433.git "$WORK/src"
[ "$(git -C "$WORK/src" rev-parse HEAD)" = "$COMMIT" ] || { echo "commit inesperado" >&2; exit 1; }
git -C "$WORK/src" archive --format=zip --prefix="rtl_433-$TAG/" \
  -o "$OUT/source/rtl_433-$TAG-source.zip" HEAD
cp "$WORK/src/COPYING" "$OUT/COPYING"

case "$TARGET" in
  windows)
    curl -fsSL --retry 3 -o "$WORK/bin.zip" "$BIN_URL"
    check "$WORK/bin.zip" "$BIN_SHA256"
    PY="$(command -v python || command -v python3)"
    "$PY" -I -c "import sys, zipfile; z = zipfile.ZipFile(sys.argv[1]); open(sys.argv[2], 'wb').write(z.read('rtl_433_64bit_static.exe'))" \
      "$WORK/bin.zip" "$OUT/rtl_433.exe"
    [ -s "$OUT/rtl_433.exe" ] || { echo "rtl_433_64bit_static.exe ausente no pacote" >&2; exit 1; }
    ;;
  native)
    cmake -S "$WORK/src" -B "$WORK/build" -DCMAKE_BUILD_TYPE=Release \
      -DENABLE_RTLSDR=OFF -DENABLE_SOAPYSDR=OFF -DENABLE_OPENSSL=OFF >/dev/null
    cmake --build "$WORK/build" -j "$(nproc 2>/dev/null || echo 2)" >/dev/null
    cp "$WORK/build/src/rtl_433" "$OUT/"
    ;;
  *) echo "alvo inválido: $TARGET" >&2; exit 2 ;;
esac

cp "$HERE/sonde_licenses/README-RTL433.txt" "$OUT/README-THIRD-PARTY.txt"
echo "$TAG $COMMIT" > "$OUT/SOURCE_COMMIT.txt"
(cd "$OUT" && sha256sum rtl_433* | tee SHA256SUMS.txt)
