# 4. Modelarea părții experimentale

## 4.1 Întrebări de cercetare

- **RQ1:** cât de precis pot fi legate transferurile fără datele interne ale bridge-ului? (E1)
- **RQ2:** cât scade performanța când suma este împărțită în *k* transferuri? (E2)
- **RQ3:** ce contează mai mult, fereastra de timp Δ sau toleranța la comision ε? (E3)

## 4.2 Datele

Planul din Lab 3 folosea bridge-ul canonic Arbitrum. Acesta însă **nu scade comisionul din sumă**,
deci RQ3 nu ar avea ce măsura. Am ales **Across**, un bridge cu relayeri: utilizatorul depune pe
Ethereum, iar un relayer îi plătește pe Arbitrum suma minus un comision, în câteva secunde.
Evenimentele lui conțin `depositId`, deci avem **ground truth exact**. Euristica **nu** are voie să
folosească acest câmp: vede doar momentul, tokenul, suma și adresa fiecărui transfer.

Colectăm din RPC-uri publice (`eth_getLogs`) depunerile `FundsDeposited` Ethereum → Arbitrum și
**toate** plățile `FilledRelay` de pe Arbitrum, inclusiv cele venite din alte lanțuri. Acestea
din urmă sunt zgomot realist, pentru că un observator nu știe de unde vine o plată.

## 4.3 Modelul formal

O depunere este $d = (t_d, \tau_d, a_d, u_d)$ (timp, token, sumă, adresă), iar o plată
$w = (t_w, \tau_w, a_w, u_w)$. Definim latența $\Delta t = t_w - t_d$ și comisionul relativ
$\varphi = (a_d - a_w)/a_d$. **Mulțimea de candidați** a unei depuneri este:

$$C(d) = \{\, w : \tau_w = \tau_d,\ 0 \le \Delta t \le \Delta,\ 0 \le \varphi \le \varepsilon \,\}$$

Fiecare muchie candidat primește un cost, iar perechile se aleg printr-o **asignare greedy globală**
(muchiile se acceptă în ordinea crescătoare a costului, fiecare $d$ și $w$ cel mult o dată):

$$c(d,w) = \alpha\,\frac{\Delta t}{\Delta} + (1-\alpha)\,\frac{\varphi}{\varepsilon} - \beta\,\mathbb{1}[u_d = u_w]$$

Strategii comparate: **B0** candidat aleator, **B1** doar sumă, **B2** doar timp,
**H1** sumă + timp ($\alpha = 0.5$, abordarea propusă), **H2** = H1 + reutilizarea adresei
($\beta = 1$). Parametrii impliciți, fixați a priori: $\Delta = 600$ s, $\varepsilon = 1\%$.

Cu ground truth-ul $G$ (perechile cu același `depositId`) și potrivirea $M$ calculăm:

$$P = \frac{|M \cap G|}{|M|}, \quad R = \frac{|M \cap G|}{|G|}, \quad F_1 = \frac{2PR}{P+R}$$

## 4.4 Modelul adversarului

Pentru 50 de perechi reale, suma $A$ se împarte în $k$ bucăți $a_i = A\,\pi_i$,
$\pi \sim \text{Dirichlet}(1,\dots,1)$, trimise în 30 de minute din adrese noi. Fiecare bucată
păstrează latența reală. Comisionul are o componentă fixă (gas), modelată per token ca
$\varphi(a) = c_0 + g/a$ și estimată prin regresie pe $G$. Bucățile mici plătesc deci procentual mai
mult și pot depăși ε. Măsurăm **fracțiunea de valoare urmărită** $V$ (medie pe fluxuri și pe 10
rulări).

## 4.5 Experimente și validare

| Exp. | Ce variază | Ce măsoară |
|---|---|---|
| E1 / E1b | strategia; Δ și ε lărgite (ambiguitate) | P, R, F1 |
| E2 | $k \in \{1..10\}$, $\varepsilon \in \{1\%, 5\%\}$ | $V$, precizia |
| E3 | $\Delta \in [30\text{ s}, 1\text{ h}]$, $\varepsilon \in [0.1\%, 5\%]$ | F1 pentru H1 |

Validarea se sprijină pe: ground truth exact; baseline-uri pe aceleași date; parametri fixați a
priori; 10 semințe pentru componentele aleatoare; teste unitare. **Limitări:** o singură zi, o
singură rută, un bridge rapid.

**Tehnologii.** Python, doar biblioteca standard (inclusiv Keccak-256 implementat și testat
local), deci rulează fără instalări. Alternative: web3.py, pandas. Datele vin direct din RPC
public, fără cont; alternativele (Etherscan, Dune, BigQuery) cer cheie API. Versionarea se face
în git.
