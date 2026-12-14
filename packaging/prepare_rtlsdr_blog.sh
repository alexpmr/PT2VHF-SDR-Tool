#!/usr/bin/env bash
# Compila a librtlsdr do driver RTL-SDR Blog (GPL-2.0-or-later) para os pacotes
# Linux e macOS do PT2VHF SDR Tool.
#
# Uso: packaging/prepare_rtlsdr_blog.sh [saida]
#
# Com a librtlsdr padrão o RTL-SDR Blog V4/V4L não recebe HF (abaixo de 24 MHz):
# só o driver RTL-SDR Blog liga o conversor interno. No Windows o build.yml baixa
# a DLL oficial; aqui a mesma tag é compilada do código-fonte, com a libusb
# estática embutida (nada de bibliotecas do Homebrew/da distribuição no pacote).
#   Linux: <saida>/librtlsdr.so.0     macOS: <saida>/librtlsdr.0.dylib
# Fonte (git archive do commit fixado), licença e SHA-256 vão junto.
set -euo pipefail

OUT="${1:-packaging/rtlsdr_blog}"
mkdir -p "$OUT"; OUT="$(cd "$OUT" && pwd)"
TAG="v1.3.6"
COMMIT="240bd0e1e6d9f64361b6949047468958cd08aa31"
LIBUSB_VER="1.0.29"
LIBUSB_URL="https://github.com/libusb/libusb/releases/download/v$LIBUSB_VER/libusb-$LIBUSB_VER.tar.bz2"
LIBUSB_SHA256="5977fc950f8d1395ccea9bd48c06b3f808fd3c2c961b44b0c2e6e29fc3a70a85"
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT
JOBS="$(nproc 2>/dev/null || sysctl -n hw.ncpu 2>/dev/null || echo 2)"

check() {  # arquivo sha256
  local got
  got="$(sha256sum "$1" | cut -d' ' -f1)"
  [ "$got" = "$2" ] || { echo "SHA-256 inválido para $1: $got" >&2; exit 1; }
}

rm -rf "$OUT"; mkdir -p "$OUT/source"

# libusb estática (com -fPIC para entrar na biblioteca compartilhada)
curl -fsSL --retry 3 -o "$WORK/libusb.tar.bz2" "$LIBUSB_URL"
check "$WORK/libusb.tar.bz2" "$LIBUSB_SHA256"
tar -xjf "$WORK/libusb.tar.bz2" -C "$WORK"
cp "$WORK/libusb.tar.bz2" "$OUT/source/libusb-$LIBUSB_VER.tar.bz2"
UDEV=""
[ "$(uname -s)" = "Linux" ] && UDEV="--disable-udev"   # enumeração pelo sysfs, sem libudev
(cd "$WORK/libusb-$LIBUSB_VER" && CFLAGS="-O2 -fPIC" ./configure --quiet --prefix="$WORK/usb" \
   --enable-static --disable-shared $UDEV && make -s -j "$JOBS" && make -s install) >/dev/null

# driver RTL-SDR Blog
git -c advice.detachedHead=false clone --quiet --depth 1 --branch "$TAG" \
  https://github.com/rtlsdrblog/rtl-sdr-blog.git "$WORK/src"
[ "$(git -C "$WORK/src" rev-parse HEAD)" = "$COMMIT" ] || { echo "commit inesperado" >&2; exit 1; }
git -C "$WORK/src" archive --format=zip --prefix="rtl-sdr-blog-$TAG/" \
  -o "$OUT/source/rtl-sdr-blog-$TAG-source.zip" HEAD
cp "$WORK/src/COPYING" "$OUT/COPYING"

S="$WORK/src/src"
SRCS=("$S/librtlsdr.c" "$S/tuner_e4k.c" "$S/tuner_fc0012.c" "$S/tuner_fc0013.c"
      "$S/tuner_fc2580.c" "$S/tuner_r82xx.c")
CC="${CC:-cc}"
COMMON=(-O2 -fPIC -fvisibility=hidden -Drtlsdr_EXPORTS -I"$WORK/src/include" -I"$WORK/usb/include/libusb-1.0")
case "$(uname -s)" in
  Linux)
    LIB="librtlsdr.so.0"
    # DETACH_KERNEL_DRIVER: solta o dvb_usb_rtl28xxu sozinho, como a compilação usual do Linux
    "$CC" "${COMMON[@]}" -DDETACH_KERNEL_DRIVER=1 -shared -Wl,-soname,"$LIB" -o "$OUT/$LIB" \
      "${SRCS[@]}" "$WORK/usb/lib/libusb-1.0.a" -lpthread
    ;;
  Darwin)
    LIB="librtlsdr.0.dylib"
    "$CC" "${COMMON[@]}" -dynamiclib -install_name "@rpath/$LIB" -o "$OUT/$LIB" \
      "${SRCS[@]}" "$WORK/usb/lib/libusb-1.0.a" \
      -framework CoreFoundation -framework IOKit -framework Security -lobjc
    ;;
  *) echo "sistema não suportado: $(uname -s)" >&2; exit 2 ;;
esac

# a biblioteca precisa exportar a API usada pelo pyrtlsdr
PY="$(command -v python3 || command -v python)"
"$PY" -I - "$OUT/$LIB" <<'EOF'
import ctypes, sys
lib = ctypes.CDLL(sys.argv[1])
for name in ("rtlsdr_get_device_count", "rtlsdr_open", "rtlsdr_set_center_freq",
             "rtlsdr_read_async", "rtlsdr_get_usb_strings", "rtlsdr_set_bias_tee"):
    getattr(lib, name)
print("librtlsdr RTL-SDR Blog OK:", sys.argv[1], "dispositivos:", lib.rtlsdr_get_device_count())
EOF

cat > "$OUT/LICENSE.txt" <<EOF
Driver RTL-SDR Blog $TAG ($COMMIT), GPL-2.0-or-later: https://github.com/rtlsdrblog/rtl-sdr-blog
libusb $LIBUSB_VER (LGPL-2.1-or-later, ligada estaticamente): https://libusb.info
O código-fonte correspondente está em source/.
EOF
echo "$TAG $COMMIT libusb-$LIBUSB_VER" > "$OUT/SOURCE_COMMIT.txt"
(cd "$OUT" && sha256sum librtlsdr* | tee SHA256SUMS.txt)
