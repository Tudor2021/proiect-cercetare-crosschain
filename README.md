# Proiect de cercetare – urmărirea cross-chain a transferurilor prin bridge-uri

**Tema:** Noi euristici pentru dezanonimizarea și urmărirea cross-chain a fondurilor ilicite
în investigațiile criminalistice ale tranzacțiilor cu criptomonede.

**Ipoteză:** transferurile printr-un bridge pot fi legate (depunere pe lanțul sursă ↔
plată pe lanțul destinație) doar din informații publice – sumă, timp, comision – fără
datele interne ale bridge-ului.

## Structura repository-ului

| Director | Conținut |
|---|---|
| `livrabile/` | Laboratoarele predate anterior (Lab 1, Lab 2, Lab 3–4) |
| `cerinte/` | Enunțurile laboratoarelor |
| `raport/` | Raportul de cercetare (capitole Markdown + PDF generat) |
| `cod/` | Codul experimentelor (Python, doar biblioteca standard) |
| `data/` | Date brute (`raw/`, regenerabile) și procesate (`processed/`) |
| `rezultate/` | Rezultatele experimentelor (CSV/JSON, figuri) |

## Reproducere

```bash
python3 cod/collect.py          # descarcă evenimentele bridge-ului (RPC public)
python3 cod/experiments.py      # rulează E1–E3 și scrie în rezultate/
python3 -m unittest discover -s cod/tests
```
