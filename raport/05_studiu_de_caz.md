# 5. Studiu de caz pe date inițiale

**Date:** 24.11.2026, Across Ethereum → Arbitrum: **531 de depuneri** (USDC 293, WETH 186, USDT 35,
WBTC 17) și **2 778 de plăți** pe Arbitrum. Doar ~20% din plăți corespund depunerilor studiate,
restul fiind candidați falși.

**Ce arată datele (E0).** Latența mediană este de **2 s** (p99: 100 s), iar comisionul median de
**0,014%** (p99: 2,6%, la sume mici). **75% dintre utilizatori** primesc fondurile la aceeași
adresă de pe care au depus.

**Exemplu.** 0,00051545 WETH depuși pe Ethereum, 0,00051096 WETH primiți pe Arbitrum **după 1 s**,
la aceeași adresă: $\varphi \approx 0{,}87\% \le 1\%$ și există un singur candidat, deci H1 îi leagă
corect fără `depositId`.

## 5.1 E1 – legarea transferurilor (RQ1)

| Strategie | Precizie | Recall | F1 |
|---|---|---|---|
| B0 aleator | 0,982 | 0,915 | 0,947 |
| B1 doar sumă | 0,850 | 0,812 | 0,830 |
| B2 doar timp | 0,945 | 0,936 | 0,940 |
| **H1 sumă + timp** | **1,000** | **0,938** | **0,968** |

H1 leagă 498 din 531 de transferuri **fără nicio legătură greșită**. Fiecare semnal luat separat
greșește. Cele 33 de perechi ratate au comision > 1% (17), schimb de token pe drum (8),
latență > 10 min (5) sau comision negativ (3).

**Ambiguitate mare (E1b).** Pe Across, 90% din depuneri au un singur candidat, deci și B0 obține un
scor bun. Când lărgim Δ la 6 h și ε la 20% (8,4 candidați per depunere), **B0 scade la F1 0,31,
iar H1 rămâne la 0,98**. Avantajul vine deci din funcția de cost și din asignarea globală.

## 5.2 E2 – împărțirea sumei (RQ2)

| k (bucăți) | 1 | 3 | 5 | 10 |
|---|---|---|---|---|
| Valoare urmărită, ε = 1% | 0,94 | 0,91 | 0,89 | 0,85 |
| Valoare urmărită, ε = 5% | 0,97 | 0,96 | 0,95 | 0,93 |

![Efectul împărțirii sumei în k bucăți (50 de fluxuri, 10 rulări)](rezultate/e2_split.svg){width=78%}

Precizia rămâne ≥ 99,8% în toate cazurile. Pierderea vine din bucățile mici, al căror comision
relativ depășește ε. Latența relayerului, pe care adversarul nu o controlează, rămâne aceeași, deci
**pe un bridge rapid împărțirea singură nu oferă anonimitate**.

## 5.3 E3 – sensibilitatea (RQ3)

Cu Δ fixat, F1 variază cu **0,093** între ε = 0,1% și 5%. Cu ε fixat, F1 variază doar cu **0,013**
între Δ = 30 s și 1 h. **Toleranța la comision contează de ~7 ori mai mult** decât fereastra de
timp.

![F1 pentru H1 în funcție de Δ și ε](rezultate/e3_sensibilitate.svg){width=78%}

Calibrarea a posteriori (Δ = 30 min, ε = 5%) ar crește F1 la 0,988, dar ea se validează pe
date noi.

## 5.4 Concluzii

Doar din date publice generice, transferurile se leagă cu **precizie 100% și F1 0,968**, comparabil
cu ratele de 92–96% din [5]–[7], care folosesc câmpurile interne ale bridge-ului. Rezultatele sunt
pe o zi, o rută și un bridge rapid, deci generalizarea rămâne de verificat conform planului din
capitolul 3. Direcții concrete: o toleranță dependentă de sumă, $\varepsilon(a) = c_0 + g/a$, și
legarea swap-urilor între tokeni.

Codul (`cod/`), datele (`data/`), rezultatele (`rezultate/`) și istoricul se află în repository-ul
git. Experimentele se rulează din nou cu `python3 cod/experiments.py`.
