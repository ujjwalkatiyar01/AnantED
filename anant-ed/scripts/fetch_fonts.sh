#!/usr/bin/env bash
# Bundle Noto faces locally. Day one, not demo day — a CDN font that fails on
# venue wifi renders every non-Latin glyph as a box (risk R16), and non-Latin
# text is the entire product.
#
# CJK (Chinese/Japanese/Korean) is deliberately NOT bundled: a complete CJK
# webfont is 5-16 MB per language, which would dwarf the whole app bundle.
# Every current OS ships CJK system fonts, so those three languages rely on
# them. That is a stated tradeoff, not an oversight — see globals.css.
set -euo pipefail

# Google Fonts only serves woff2 to a browser-shaped UA; a short one gets TTF.
UA="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"

DEST="$(cd "$(dirname "$0")/.." && pwd)/frontend/public/fonts"
mkdir -p "$DEST"

fetch() {
  local name="$1" family="$2"
  local css="https://fonts.googleapis.com/css2?family=${family}:wght@400;500&display=swap"
  local url
  url=$(curl -sL -A "$UA" "$css" \
        | grep -o 'https://[^)]*\.woff2' | head -1) || true
  if [ -z "${url:-}" ]; then echo "  ✗ $name — could not resolve"; return 1; fi
  curl -sL "$url" -o "$DEST/$name.woff2"
  echo "  ✓ $name  $(du -h "$DEST/$name.woff2" | cut -f1)"
}

echo "Fetching Noto faces → $DEST"
fetch NotoSansDevanagari "Noto+Sans+Devanagari"   # Hindi, Marathi
fetch NotoSansBengali    "Noto+Sans+Bengali"      # Bangla
fetch NotoSansGujarati   "Noto+Sans+Gujarati"     # Gujarati
fetch NotoSansTelugu     "Noto+Sans+Telugu"       # Telugu
fetch NotoSansTamil      "Noto+Sans+Tamil"        # Tamil
fetch NotoSansGurmukhi   "Noto+Sans+Gurmukhi"     # Punjabi
fetch NotoNaskhArabic    "Noto+Naskh+Arabic"      # Arabic

echo
echo "Committed fonts live in $DEST. Never load these from a CDN."
