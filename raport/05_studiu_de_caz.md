# 5. Studiu de caz pe date inițiale

Studiul de caz aplică metodologia din capitolul 4 pe un set mic de date reale (o zi, o rută), ca să
ilustreze abordarea și să arate potențialul ei. Toate cifrele de mai jos sunt produse de
`cod/experiments.py` și se găsesc în `rezultate/`.

## 5.1 Setul de date

| Caracteristică | Valoare |
|---|---|
| Perioada | 24.11.2026, 00:00–24:00 UTC (pe Arbitrum, plus 2 h marjă) |
| Blocuri Ethereum | 26 481 282 – 26 488 468 (7 187 blocuri) |
| Blocuri Arbitrum | 526 957 747 – 527 288 303 (~330 000 blocuri) |
| Depuneri Across Ethereum → Arbitrum | 532 (531 cu tokeni suportați) |
| Plăți Across pe Arbitrum (din toate lanțurile sursă) | 2 778 |
| … dintre care venite din Ethereum | 559 (include depuneri din ziua anterioară) |
| Perechi ground truth ($|G|$) | 531 |
| Tokeni (depuneri) | USDC 293, WETH 186, USDT 35, WBTC 17 |

Doar ~20% din plățile observate pe Arbitrum provin din depunerile studiate. Celelalte ~2 250 de
plăți (din Base, Optimism, Polygon, BNB Chain etc. sau din alte zile) sunt candidați falși pe care
euristica trebuie să-i evite.

## 5.2 Descrierea empirică (E0)

| Mărime | p05 | mediană | p90 | p99 | max |
|---|---|---|---|---|---|
| Latența $\Delta t$ (s) | 1 | 2 | 6 | 100 | 1 588 |
| Comisionul relativ $\varphi$ | 0,008% | 0,014% | 0,26% | 2,6% | 38% |

Alte observații:

- **Latența este foarte mică:** jumătate din plăți ajung în maximum 2 secunde (relayerii plătesc
  pe Arbitrum aproape imediat ce văd depunerea), iar media este de 12,8 s.
- **Comisionul este de obicei sub 0,3%,** dar are o coadă lungă: la sume mici, componenta fixă
  (gas) domină. Modelul $\varphi = c_0 + g/a$ estimat pe date dă, de exemplu, pentru USDC
  $c_0 \approx 0{,}016\%$ și $g \approx 0{,}0058$ USDC, iar pentru WETH $c_0 \approx 0{,}064\%$.
- **0,56% dintre perechi au comision negativ** (relayerul plătește puțin mai mult decât s-a
  depus), iar **8 perechi** schimbă tokenul pe drum (de exemplu USDC → USDT).
- **74,8% dintre utilizatori primesc fondurile la aceeași adresă** de pe care au depus. Este un
  semnal de legare foarte puternic, pe care îl exploatează H2.

## 5.3 Exemplu concret

O depunere de 0,00051545 WETH pe Ethereum (tx `0x03a2d35a…`) și o plată de 0,00051096 WETH pe
Arbitrum (tx `0x5c7b5c3d…`), la **1 secundă** distanță, către **aceeași adresă**
(`0x64b0…126b`):

$$\Delta t = 1\ \text{s} \le \Delta = 600\ \text{s}, \qquad \varphi = \frac{0{,}00051545 - 0{,}00051096}{0{,}00051545} \approx 0{,}87\% \le \varepsilon = 1\%$$

Este singurul candidat în fereastră, deci H1 îl leagă corect fără a folosi `depositId`. Exemplul
ilustrează și efectul componentei fixe: pentru o sumă atât de mică, comisionul relativ (0,87%)
este de ~60 de ori mai mare decât mediana.

## 5.4 E1 – legarea transferurilor (RQ1)

Configurația implicită, fixată a priori: $\Delta = 600$ s, $\varepsilon = 1\%$.

| Strategie | Precizie | Recall | F1 |
|---|---|---|---|
| B0 aleator (medie pe 10 rulări) | 0,982 | 0,915 | 0,947 |
| B1 doar sumă | 0,850 | 0,812 | 0,830 |
| B2 doar timp | 0,945 | 0,936 | 0,940 |
| **H1 sumă + timp** | **1,000** | **0,938** | **0,968** |
| **H2 + adresă** | **1,000** | **0,938** | **0,968** |

![E1 – precizie, recall și F1 pe strategii](rezultate/e1_euristici.svg)

**Interpretare.** H1 leagă 498 din 531 de transferuri **fără nicio legătură greșită**. Fiecare
semnal luat separat greșește: doar suma confundă transferurile cu sume apropiate (B1: 15% legături
false), iar doar timpul confundă plățile venite simultan din alte lanțuri (B2: 5,5% false).
Spațiul de căutare este însă puțin ambiguu în configurația implicită: 90% din depuneri au exact un
candidat (media $|C(d)| = 0{,}98$). De aceea și alegerea aleatoare (B0) are scoruri bune aici, iar
H2 nu aduce un câștig suplimentar.

**De ce rămân 33 de perechi nelegate:**

| Cauză | Perechi |
|---|---|
| comision > ε (sume mici, componenta fixă) | 17 |
| token diferit (swap cross-chain) | 8 |
| latență > Δ | 5 |
| comision negativ | 3 |

Toate sunt în afara mulțimii de candidați prin construcție (nu sunt erori de asignare). Ele indică
direct extensiile utile: o toleranță ε dependentă de sumă ($\varepsilon(a) = c_0 + g/a$ plus o
marjă) și conversia între tokeni pentru swap-uri.

### 5.4.1 E1b – robustețea la ambiguitate

Ca să testăm metoda într-un regim apropiat de bridge-urile lente sau aglomerate, lărgim artificial
fereastra și toleranța, ceea ce crește numărul de candidați per depunere:

| Δ | ε | candidați / depunere | depuneri cu candidat unic | F1 B0 | F1 B2 | F1 H1 | F1 H2 |
|---|---|---|---|---|---|---|---|
| 10 min | 1% | 0,98 | 90% | 0,944 | 0,940 | 0,968 | 0,968 |
| 1 h | 5% | 1,44 | 73% | 0,840 | 0,936 | 0,987 | 0,987 |
| 6 h | 5% | 3,53 | 40% | 0,559 | 0,936 | 0,978 | **0,984** |
| 6 h | 20% | 8,41 | 12% | 0,306 | 0,936 | 0,984 | 0,984 |

Când ambiguitatea crește (8,4 candidați per depunere), alegerea aleatoare cade la F1 = 0,31, iar
H1 rămâne la 0,98, cu precizie ≥ 98,7%. Funcția de cost combinată, cu asignare globală, este deci
cea care face diferența, nu doar filtrarea candidaților. Reutilizarea adresei (H2) ajută puțin
exact în regimul ambiguu (0,978 → 0,984).

## 5.5 E2 – împărțirea sumei (RQ2)

Pentru 50 de fluxuri reale alese aleator, suma este împărțită în *k* bucăți trimise pe parcursul a
30 de minute, din adrese noi (medie pe 10 rulări):

| k | 1 | 2 | 3 | 4 | 5 | 8 | 10 |
|---|---|---|---|---|---|---|---|
| Valoare urmărită $V$ (ε = 1%) | 0,942 | 0,920 | 0,910 | 0,899 | 0,889 | 0,867 | 0,853 |
| Fluxuri detectate $F_{\text{det}}$ (ε = 1%) | 0,942 | 0,928 | 0,924 | 0,918 | 0,916 | 0,898 | 0,886 |
| Recall pe bucăți (ε = 1%) | 0,942 | 0,898 | 0,875 | 0,857 | 0,844 | 0,808 | 0,790 |
| Valoare urmărită $V$ (ε = 5%) | 0,970 | 0,964 | 0,960 | 0,954 | 0,948 | 0,934 | 0,929 |
| Precizia globală (ε = 5%) | 1,000 | 1,000 | 1,000 | 1,000 | 1,000 | 0,999 | 0,998 |

![E2 – efectul împărțirii sumei](rezultate/e2_split.svg)

**Interpretare.** Împărțirea reduce trasabilitatea, dar lent: chiar cu 10 bucăți se urmărește
85% din valoare, iar 89% din fluxuri rămân detectate. Pierderea vine aproape în întregime din
bucățile mici, al căror comision relativ (din cauza componentei fixe) depășește ε. Relaxând ε la
5%, valoarea urmărită crește la 93%, fără a pierde precizie. Ipoteza H2 din capitolul 4 este
confirmată. Explicația ține de natura bridge-ului: latența relayerilor (câteva secunde) este
aceeași pentru fiecare bucată, iar adversarul nu o controlează. Pe un bridge cu relayeri rapizi,
împărțirea singură nu oferă anonimitate.

## 5.6 E3 – sensibilitatea la parametri (RQ3)

F1 pentru H1 (rânduri: ε, coloane: Δ):

| ε \\ Δ | 30 s | 60 s | 2 min | 5 min | 10 min | 30 min | 1 h |
|---|---|---|---|---|---|---|---|
| 0,1% | 0,889 | 0,889 | 0,897 | 0,895 | 0,891 | 0,897 | 0,897 |
| 0,25% | 0,920 | 0,920 | 0,927 | 0,927 | 0,925 | 0,927 | 0,927 |
| 0,5% | 0,944 | 0,944 | 0,952 | 0,952 | 0,952 | 0,955 | 0,951 |
| 1% | 0,959 | 0,961 | 0,968 | 0,968 | **0,968** | 0,972 | 0,969 |
| 2% | 0,968 | 0,968 | 0,977 | 0,977 | 0,977 | 0,981 | 0,980 |
| 5% | 0,975 | 0,975 | 0,982 | 0,984 | 0,984 | **0,988** | 0,987 |

![E3 – F1 în funcție de Δ și ε](rezultate/e3_sensibilitate.svg)

**Interpretare.** Cu Δ fixat la 10 min, F1 variază cu **0,093** când modificăm ε, dar doar cu
**0,013** când, cu ε fixat la 1%, modificăm Δ între 30 s și 1 h. **Toleranța la comision contează
de ~7 ori mai mult decât fereastra de timp**, ceea ce confirmă H3. Practic, cu latențe de câteva
secunde, orice fereastră de peste 2 minute este suficientă, iar câștigul vine din a accepta
comisioanele mari ale sumelor mici. Calibrarea a posteriori (Δ = 30 min, ε = 5%) ar crește F1 de
la 0,968 la 0,988. Raportăm totuși valoarea a priori ca rezultat principal, iar calibrarea se va
valida pe date noi (capitolul 3.5).

## 5.7 Concluziile studiului de caz

- **RQ1:** transferurile Across Ethereum → Arbitrum pot fi legate doar din date publice generice
  cu **precizie 100% și recall 93,8%** (F1 = 0,968), peste toate baseline-urile. Robustețea la
  ambiguitate (E1b) arată că avantajul vine din funcția de cost și din asignarea globală.
- **RQ2:** împărțirea în până la 10 bucăți reduce valoarea urmărită doar de la 94% la 85% (93% cu
  ε = 5%), fără a degrada precizia.
- **RQ3:** toleranța la comision ε este parametrul dominant. Fereastra de timp contează puțin,
  peste ~2 minute.
- **Față de literatură:** rezultatele sunt comparabile cu ratele de 92–96% raportate de [13]–[15],
  deși nu folosim câmpurile interne ale bridge-ului. Cifrele sunt însă obținute pe o singură rută,
  o singură zi și un bridge rapid, deci generalizarea trebuie verificată conform planului din
  secțiunea 3.5.

## 5.8 Reproducere

```bash
python3 cod/collect.py --start 2026-11-24T00:00:00 --hours 24   # ~5 min, RPC public
python3 cod/experiments.py --tag 2026-11-24_24h                 # < 1 s
python3 -m unittest discover -s cod/tests                       # 12 teste
sh cod/build_report.sh                                          # raport/raport.pdf
```
