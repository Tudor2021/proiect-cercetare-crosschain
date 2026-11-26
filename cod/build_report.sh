#!/bin/sh
# Construiește raportul: Markdown -> HTML (pandoc) -> PDF (Chrome headless).
set -e
cd "$(dirname "$0")/../raport"
pandoc 00_titlu.md 03_related_work.md 04_modelare.md 05_studiu_de_caz.md 99_bibliografie.md A_anexa_git.md \
  --standalone --embed-resources --toc --toc-depth=2 --mathml --css style.css \
  --resource-path=.:.. -o raport.html
CHROME="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
"$CHROME" --headless --disable-gpu --no-pdf-header-footer --print-to-pdf="$PWD/raport.pdf" \
  "file://$PWD/raport.html" 2>/dev/null
echo "raport/raport.pdf generat"
