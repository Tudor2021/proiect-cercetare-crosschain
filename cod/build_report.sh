#!/bin/sh
# Construiește raportul: Markdown -> HTML (pandoc) -> PDF (Chrome headless).
set -e
cd "$(dirname "$0")/../raport"
{
  echo "# Anexa A. Istoricul git al proiectului"
  echo
  echo "Generat automat din \`git log\` la construirea raportului (cerința 4)."
  echo
  echo "| Data | Commit | Descriere |"
  echo "|---|---|---|"
  git log --reverse --date=format:'%Y-%m-%d %H:%M' --pretty=format:'| %ad | `%h` | %s |'
  echo
} > A_anexa_git.md
pandoc 00_titlu.md 03_related_work.md 04_modelare.md 05_studiu_de_caz.md 99_bibliografie.md A_anexa_git.md \
  --standalone --embed-resources --toc --toc-depth=2 --mathml --css style.css \
  --resource-path=.:.. -o raport.html
CHROME="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
"$CHROME" --headless --disable-gpu --no-pdf-header-footer --print-to-pdf="$PWD/raport.pdf" \
  "file://$PWD/raport.html" 2>/dev/null
echo "raport/raport.pdf generat"
