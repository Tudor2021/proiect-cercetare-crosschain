# Proiect de cercetare – urmărirea cross-chain a transferurilor prin bridge-uri

**Tema:** Noi euristici pentru dezanonimizarea și urmărirea cross-chain a fondurilor ilicite
în investigațiile criminalistice ale tranzacțiilor cu criptomonede.

**Ipoteză:** transferurile printr-un bridge pot fi legate (depunere pe lanțul sursă ↔
plată pe lanțul destinație) doar din informații publice – sumă, timp, comision – fără
datele interne ale bridge-ului.

## Livrabile Lab 5–8

| Cerință | Unde se găsește |
|---|---|
| 1. Modelarea părții experimentale | `raport/04_modelare.md` (cap. 4) |
| 2. Studiu de caz pe date inițiale | cod: `cod/`, date: `data/raw/`, rezultate: `rezultate/`, capitol: `raport/05_studiu_de_caz.md` |
| 3. Related work și pregătirea validării | `raport/03_related_work.md` (cap. 3) |
| 4. Istoric git | `git log`; Anexa A din `raport/raport.pdf` |
| Raportul complet | `raport/raport.pdf` |

**Rezultate principale (24.11.2026, Across Ethereum → Arbitrum, 531 de transferuri):**
H1 (sumă + timp) are precizie 100%, recall 93,8% și F1 0,968, fără câmpurile interne ale
bridge-ului. Împărțirea sumei în 10 bucăți reduce valoarea urmărită doar la 85%. Toleranța la
comision contează de ~7 ori mai mult decât fereastra de timp.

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
