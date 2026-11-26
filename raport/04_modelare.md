# 4. Modelarea părții experimentale

Capitolul descrie riguros ce date se folosesc, ce experimente se fac, cum se validează rezultatele
și cu ce se compară. Totul este fixat *înainte* de rularea experimentelor, ca să nu alegem
parametrii după rezultate.

## 4.1 Întrebări de cercetare și ipoteze

**Ipoteza principală (H).** Transferurile printr-un bridge cross-chain pot fi legate (depunerea de
pe lanțul sursă ↔ plata de pe lanțul destinație) doar din informații publice și generice
(token, sumă, moment de timp), fără câmpurile interne ale bridge-ului care leagă explicit cele
două tranzacții.

| Întrebare | Formulare | Experiment |
|---|---|---|
| RQ1 | Cât de precis pot fi legate transferurile fără datele interne ale bridge-ului? | E1 |
| RQ2 | Cât scade performanța când infractorul împarte suma în mai multe transferuri? | E2 |
| RQ3 | Ce contează mai mult: fereastra de timp sau toleranța la comision? | E3 |

Ipoteze operaționale, verificabile:

- **H1:** euristica propusă (sumă + timp) obține F1 semnificativ mai mare decât fiecare semnal
  luat separat (doar sumă, doar timp) și decât alegerea aleatoare.
- **H2:** împărțirea sumei în *k* bucăți reduce fracțiunea de valoare urmărită, dar nu o anulează
  pentru *k* mic (2–3), deoarece bucățile păstrează aceeași latență și același comision relativ.
- **H3:** performanța este mai sensibilă la toleranța de comision ε decât la fereastra de timp Δ,
  pentru că latența bridge-urilor cu relayeri este mică și stabilă.

## 4.2 Datele

### 4.2.1 Alegerea bridge-ului: de ce Across

În planul din Lab 3 am propus bridge-ul canonic Ethereum → Arbitrum. La analiza datelor a reieșit
că acesta nu este potrivit pentru întrebările noastre:

- bridge-ul canonic **nu scade comisionul din sumă** (gas-ul se plătește separat), deci suma
  primită este identică cu cea trimisă și toleranța la comision (RQ3) nu are ce măsura;
- retragerile L2 → L1 au o perioadă de contestare de ~7 zile, ceea ce face fereastra de timp
  asimetrică și foarte mare.

Am ales în schimb **Across Protocol**, un bridge bazat pe *relayeri* (lichiditate): utilizatorul
depune pe lanțul sursă, iar un relayer îi plătește din fondurile proprii pe lanțul destinație suma
minus un comision (LP + relayer). Avantaje pentru cercetare:

1. comisionul este dedus din sumă, deci euristica „sumă minus comision” are sens;
2. evenimentele contractului `SpokePool` conțin `depositId`, deci avem **ground truth** gratuit și
   exact (perechile reale depunere–plată);
3. Across este unul dintre cele mai folosite bridge-uri pe rutele Ethereum ↔ L2.

Across este folosit ca *laborator*: ground truth-ul vine din câmpurile lui interne, dar euristica
evaluată **nu** are voie să le folosească. Astfel rezultatele se generalizează la bridge-urile care
nu publică astfel de legături (doar o minoritate a bridge-urilor oferă urmărire publică completă
[15]).

### 4.2.2 Sursa și colectarea

- **Lanțul sursă:** Ethereum, contractul `SpokePool` `0x5c7B…35C5`, evenimentul `FundsDeposited`,
  filtrat după `destinationChainId = 42161` (Arbitrum).
- **Lanțul destinație:** Arbitrum One, contractul `SpokePool` `0xe35e…5f2A`, evenimentul
  `FilledRelay`, **toate** plățile, indiferent de lanțul sursă. Un observator real nu știe din ce
  lanț vine o plată, deci plățile venite din Base, Optimism, Polygon etc. sunt zgomot realist.
- **Acces:** noduri RPC publice (`eth_getLogs`), fără cheie API; topic-urile evenimentelor sunt
  calculate cu keccak-256 din semnăturile lor și verificate pe log-uri reale.
- **Fereastra studiului de caz:** 24 de ore (24.11.2026, 00:00–24:00 UTC) pe Ethereum; pe Arbitrum
  aceeași fereastră plus o marjă de 2 ore pentru plățile întârziate.
- **Tokeni:** WETH, USDC (inclusiv USDC.e), USDT, DAI, WBTC. Transferurile cu alți tokeni sunt
  excluse, deoarece sumele nu pot fi normalizate fără zecimalele tokenului.

### 4.2.3 Vederea observatorului

Fiecare eveniment este redus la ce vede un investigator care urmărește doar transferuri de tokeni:

| Câmp | Depunere *d* (sursă) | Plată *w* (destinație) | Folosit de euristică? |
|---|---|---|---|
| timp | `blockTimestamp` | `blockTimestamp` | da |
| token | `inputToken` → simbol | `outputToken` → simbol | da |
| sumă | `inputAmount` | `updatedOutputAmount` | da |
| adresă | `depositor` | `updatedRecipient` | doar H2 |
| `depositId`, `originChainId` | — | — | **nu** (doar ground truth) |
| `outputAmount` din depunere, `inputAmount` din plată | — | — | **nu** (ar lega trivial) |

## 4.3 Modelul formal

### 4.3.1 Definiții

Fie $D$ mulțimea depunerilor și $W$ mulțimea plăților observate. O depunere este
$d = (t_d, \tau_d, a_d, u_d)$, iar o plată $w = (t_w, \tau_w, a_w, u_w)$, unde $t$ este momentul,
$\tau$ tokenul, $a > 0$ suma normalizată și $u$ adresa.

Pentru o pereche $(d, w)$ definim:

$$\Delta t(d,w) = t_w - t_d \qquad \text{(latența)}$$

$$\varphi(d,w) = \frac{a_d - a_w}{a_d} \qquad \text{(comisionul relativ)}$$

Pentru parametrii $\Delta > 0$ (fereastra de timp) și $\varepsilon > 0$ (comisionul relativ maxim),
**mulțimea de candidați** a unei depuneri este:

$$C_{\Delta,\varepsilon}(d) = \{\, w \in W \;:\; \tau_w = \tau_d,\; 0 \le \Delta t(d,w) \le \Delta,\; 0 \le \varphi(d,w) \le \varepsilon \,\}$$

Condițiile exprimă trei fapte despre bridge: plata nu poate precede depunerea, plata vine într-un
timp limitat, iar relayerul nu plătește mai mult decât s-a depus.

### 4.3.2 Funcția de cost și problema de potrivire

Fiecărei muchii candidat îi asociem un cost care preferă latența mică și comisionul mic:

$$c(d,w) = \alpha \frac{\Delta t(d,w)}{\Delta} + (1-\alpha) \frac{\varphi(d,w)}{\varepsilon} - \beta \cdot \mathbb{1}[u_d = u_w]$$

cu $\alpha \in [0,1]$ ponderea timpului și $\beta \ge 0$ bonusul pentru reutilizarea aceleiași adrese
pe ambele lanțuri.

Rezultatul euristicii este o **potrivire** $M \subseteq D \times W$: fiecare depunere și fiecare
plată apar în cel mult o pereche, iar orice pereche aleasă este candidat valid. Problema ideală
este o asignare de cost minim într-un graf bipartit:

$$\min_{x} \sum_{(d,w) \in E} \big(c(d,w) - K\big)\, x_{dw} \quad \text{a.î.} \quad \sum_{w} x_{dw} \le 1,\; \sum_{d} x_{dw} \le 1,\; x_{dw} \in \{0,1\}$$

unde $E = \{(d,w) : w \in C(d)\}$, iar constanta $K$ face ca fiecare muchie să fie profitabilă (vrem
să legăm cât mai mult). Folosim aproximarea **greedy globală**: muchiile se sortează crescător
după cost și se acceptă dacă nici $d$, nici $w$ nu au fost deja folosite. Complexitatea este
$O(|E| \log |E|)$, iar candidații se găsesc prin căutare binară în plățile sortate după timp.

### 4.3.3 Strategiile comparate

| Cod | Strategie | Parametri |
|---|---|---|
| B0 | aleator: candidat ales uniform din $C(d)$ | Δ, ε implicite |
| B1 | doar sumă: costul este $\varphi$, timpul doar ordonează | $\Delta$ = 24 h, $\alpha = 0$ |
| B2 | doar timp: costul este $\Delta t$, suma ignorată | $\varepsilon = 1$, $\alpha = 1$ |
| **H1** | **sumă + timp** (abordarea propusă) | $\alpha = 0.5$, $\beta = 0$ |
| **H2** | **H1 + reutilizarea adresei** | $\alpha = 0.5$, $\beta = 1$ |

Valorile implicite, fixate a priori: $\Delta = 600$ s și $\varepsilon = 1\%$.

### 4.3.4 Ground truth și metrici

Ground truth-ul este $G = \{(d, w) : \text{key}(d) = \text{key}(w)\}$, cu
$\text{key} = (\text{lanț sursă}, \text{depositId})$. Metricile sunt:

$$P = \frac{|M \cap G|}{|M|}, \qquad R = \frac{|M \cap G|}{|G|}, \qquad F_1 = \frac{2PR}{P+R}$$

Precizia contează cel mai mult într-o investigație (o legătură falsă poate acuza pe nedrept un
utilizator), iar recall-ul arată ce fracțiune din fluxuri poate fi urmărită.

Măsurăm separat **ambiguitatea** spațiului de căutare: media $|C(d)|$ și fracțiunea depunerilor cu
exact un candidat, $\Pr[|C(d)| = 1]$.

## 4.4 Modelul adversarului (E2)

Infractorul știe că sumele mari și unice sunt ușor de urmărit, așa că împarte suma $A$ în $k$
transferuri. Modelăm aceasta pornind de la $n = 50$ perechi reale $(d, w)$ alese aleator, cu
latența $L = \Delta t(d,w)$ și comisionul $\varphi = \varphi(d,w)$. Fiecare pereche este înlocuită cu
$k$ perechi sintetice:

$$\pi \sim \text{Dirichlet}(1,\dots,1), \qquad a_i = A\,\pi_i, \qquad t_{d_i} = t_d + s_{(i)},\; s_i \sim U(0, S)$$

$$t_{w_i} = t_{d_i} + L, \qquad a_{w_i} = a_i (1 - \varphi_i), \qquad i = 1,\dots,k$$

cu $S = 1800$ s (bucățile sunt trimise pe parcursul a 30 de minute) și adrese noi pentru fiecare
bucată (adversarul nu reutilizează adrese, deci H2 nu are avantaj).

**Modelul comisionului.** Comisionul unui bridge cu relayeri are o parte proporțională (LP și
marja relayerului) și o parte fixă (gas-ul plătit de relayer pe lanțul destinație). Îl modelăm
per token ca $\varphi(a) = c_0 + g / a$ și estimăm $c_0, g \ge 0$ prin regresie liniară
(cele mai mici pătrate a lui $\varphi$ în funcție de $1/a$) pe perechile din $G$ cu
$0 \le \varphi \le 5\%$. Bucata $i$ plătește componenta fixă separat, deci
$\varphi_i = \varphi + g/a_i - g/A$. Cu cât bucățile sunt mai mici, cu atât comisionul lor relativ
crește și poate depăși toleranța $\varepsilon$: acesta este mecanismul prin care împărțirea
reduce trasabilitatea.

Metricile pe fluxuri (fiecare flux cântărește la fel, ca să nu amestecăm unități de tokeni
diferiți) sunt:

$$V = \frac{1}{n} \sum_{\text{fluxuri}} \frac{\sum_{i} a_i \cdot \mathbb{1}[(d_i, w_i) \in M]}{A} \qquad \text{(fracțiunea de valoare urmărită)}$$

$$F_{\text{det}} = \frac{1}{n} \sum_{\text{fluxuri}} \mathbb{1}\big[\exists i : (d_i, w_i) \in M\big] \qquad \text{(fluxuri detectate)}$$

Rezultatele sunt mediate pe 10 rulări cu semințe diferite, pentru $k \in \{1, 2, 3, 4, 5, 8, 10\}$,
cu toleranța implicită ($\varepsilon = 1\%$) și cu una relaxată ($\varepsilon = 5\%$).

## 4.5 Experimentele

| Exp. | Scop | Ce se variază | Ce se măsoară |
|---|---|---|---|
| E0 | descrierea datelor | — | $|D|$, $|W|$, $|G|$, distribuția latenței și a comisionului, reutilizarea adreselor |
| E1 | RQ1 | strategia (B0–B2, H1, H2) | P, R, F1, ambiguitatea, cauzele perechilor nelegate |
| E1b | RQ1 (robustețe) | Δ și ε lărgite artificial, ca să crească numărul de candidați | P, R, F1 pentru B0, B2, H1, H2 |
| E2 | RQ2 | $k \in \{1..5, 8, 10\}$, $\varepsilon \in \{1\%, 5\%\}$ | $V$, $F_{\text{det}}$, recall pe perechi, precizia globală |
| E3 | RQ3 | $\Delta \in \{30, \dots, 3600\}$ s, $\varepsilon \in \{0.1, \dots, 5\}\%$ | F1 pentru H1 (heatmap) și variația lui F1 pe fiecare axă |

## 4.6 Validarea rezultatelor

- **Ground truth exact** din `depositId`, nu etichetare manuală.
- **Baseline-uri:** H1 este considerat util doar dacă depășește clar B0, B1 și B2 pe aceleași date.
- **Parametrii sunt fixați a priori** ($\Delta = 600$ s, $\varepsilon = 1\%$); E3 arată separat cât
  de mult s-ar fi putut câștiga prin calibrare, ca să nu raportăm un rezultat supra-ajustat.
- **Stabilitate:** componentele aleatoare (B0, E2) sunt mediate pe 10 semințe.
- **Reproducibilitate:** datele brute, codul și rezultatele sunt în repository; testele unitare
  (`cod/tests`) verifică decodarea, topic-urile keccak, constrângerile modelului și asignarea.
- **Amenințări la validitate:** (i) o singură rută și un singur bridge; (ii) o singură zi;
  (iii) modelul de comision $c_0 + g/a$ este o aproximare liniară, estimată pe o singură zi; (iv) Across are latență foarte mică, deci
  bridge-urile mai lente vor fi mai ambigue.

## 4.7 Comparația cu literatura

Rezultatele se compară pe trei niveluri (detaliate în capitolul de related work):

1. **Cu baseline-urile proprii** (B0–B2), pe aceleași date, adică o comparație directă.
2. **Cu rezultatele raportate în [13]–[15]** (~92–96% la legarea tranzacțiilor cross-chain).
   Comparația nu este perfect echitabilă: acele sisteme folosesc log-uri și câmpuri specifice
   fiecărui bridge, pe când noi le ascundem intenționat. Ne așteptăm la precizie similară, dar la
   recall mai mic; avantajul nostru este generalitatea (date strict publice, orice bridge).
3. **Cu [4]** (ShapeShift), care folosea API-ul public al exchange-ului pentru a lega
   tranzacțiile. Noi nu avem acces la un astfel de API, deci lucrăm cu mai puține informații.

## 4.8 Alegerea tehnologiilor

| Decizie | Ales | Alternative analizate | Motiv |
|---|---|---|---|
| Limbaj | Python 3 | R, Rust, TypeScript | ecosistem științific, prototipare rapidă |
| Biblioteci | doar biblioteca standard | web3.py, pandas, NetworkX | reproducibilitate maximă: rulează cu `python3` fără instalări; Keccak-256 implementat și testat local |
| Sursa datelor | RPC public (`eth_getLogs`) | Etherscan API, Dune, Google BigQuery | fără cont sau cheie API, date primare direct din blockchain |
| Bridge | Across | canonic Arbitrum, Stargate, Hop | comision dedus din sumă și ground truth public (vezi 4.2.1) |
| Grafice | SVG generat direct | matplotlib | fără dependențe, se include direct în raport |
| Versionare | git | — | istoric al progresului (cerința 4) |
