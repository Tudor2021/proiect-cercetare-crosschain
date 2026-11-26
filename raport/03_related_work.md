# 3. Related work și pregătirea validării pe date reale

Capitolul descrie abordările din literatură cu care ne comparăm, asemănările și diferențele față
de abordarea propusă, metricile la care ne așteptăm la rezultate similare sau mai bune și planul
de validare pe un set real de date, comparabil cu literatura.

## 3.1 Dezanonimizarea pe un singur lanț

**Clustering de adrese în Bitcoin.** Meiklejohn et al. [1] introduc euristicile de *multi-input*
(toate intrările unei tranzacții aparțin aceleiași entități) și *change address*, apoi etichetează
clusterele prin interacțiuni directe cu servicii. Reid și Harrigan [8], Androulaki et al. [9] și
Ron și Shamir [10] arată, pe același model UTXO, că pseudonimitatea Bitcoin oferă o anonimitate
redusă. Kappos et al. [12] validează și extind clusterele pe un set mare de date etichetate.

**Modelul pe conturi (Ethereum).** Victor [11] propune euristici specifice Ethereum (adrese de
depozit ale exchange-urilor, participarea la airdrop-uri, autorizări de token), iar Béres et al.
[18] profilează utilizatorii după tiparele temporale, prețul gas-ului și interacțiunea cu
Tornado Cash.

**Monede orientate pe confidențialitate.** Kappos et al. [2] reduc anonimitatea Zcash prin
euristici asupra interacțiunilor cu *shielded pool*, iar Möser et al. [3] urmăresc intrările Monero
prin eliminare și prin euristica *guess-newest* (cea mai nouă ieșire din ring este de obicei cea
reală).

**Mixere.** Wang et al. [5] propun euristici pentru legarea depunerilor și retragerilor din
mixere cu zero-knowledge (Tornado Cash): potrivirea adreselor, a prețului gas, a sumelor și a
momentelor de timp. Mariani et al. [21] sistematizează arhitecturile și modelele de atac ale
mixerelor.

**Relația cu lucrarea noastră.** Aceste lucrări lucrează pe *un singur* lanț. Ideea de a lega
o intrare de o ieșire după sumă și timp vine din euristicile pentru mixere [5]. Diferența este că,
la bridge-uri, comisionul este o fracțiune variabilă, iar cele două capete se află pe lanțuri
diferite, cu ceasuri și formate diferite.

## 3.2 Urmărirea cross-chain

**Exchange-uri instant [4].** Yousaf, Kappos și Meiklejohn au studiat primii urmărirea fondurilor
între lanțuri, prin serviciul ShapeShift. Ei leagă tranzacția de intrare de cea de ieșire folosind
datele publicate de API-ul serviciului (rata, momentul tranzacției) și ferestre de timp, apoi
analizează tipare precum *round-trip* și folosirea serviciului de către actori ilicit. Abordarea
noastră reia ideea (sumă și timp), dar fără un API al serviciului.

**Bridge-uri descentralizate [13]–[15].** Lin et al. propun sisteme automate de asociere a
tranzacțiilor cross-chain: CONNECTOR [13] identifică tranzacțiile bridge-urilor și le leagă,
[14] extinde metoda la ecosisteme cu mai multe lanțuri, iar [15] reconstruiește corespondența
pe lanțuri eterogene pe baza dovezilor. Aceste sisteme raportează rate de asociere de aproximativ
92–96%, dar se bazează pe log-uri, evenimente și câmpuri specifice fiecărui bridge. Conform [15],
doar circa 17% dintre bridge-uri oferă urmărire publică completă, iar euristicile „soft” se
degradează când ambiguitatea crește.

**Sistematizări și instrumente.** Zamyatin et al. [17] sistematizează comunicarea între
registre distribuite, iar Zheng et al. [16] fac un SoK al identificării și potrivirii
tranzacțiilor cross-chain, observând că sub jumătate din seturile de date publicate mai sunt
disponibile. Xing et al. [19] urmăresc spălarea de bani prin DeFi, bridge-uri și mixere, iar
Yu și Knottenbelt [20] propun un cadru agentic pentru investigații blockchain.

## 3.3 Comparația directă

| Lucrare | Ce leagă | Informații folosite | Ground truth | Robustețe la adversar |
|---|---|---|---|---|
| [4] Yousaf et al. 2019 | ShapeShift (exchange centralizat) | API public al serviciului, sumă, timp | API-ul serviciului | neevaluată sistematic |
| [5] Wang et al. 2023 | mixer pe același lanț | adrese, gas, sumă, timp | euristici + cazuri cunoscute | parțial (comportamentul utilizatorilor) |
| [13]–[15] Lin et al. | bridge-uri descentralizate | log-uri și câmpuri specifice bridge-ului | câmpurile bridge-ului | degradare la ambiguitate [15] |
| **Lucrarea de față** | **bridge cu relayeri (Across)** | **doar token, sumă, timp (+ adresă în H2)** | **`depositId`, ascuns euristicii** | **evaluată explicit (E2: împărțirea sumei)** |

**Asemănări:** ca [4] și [13]–[15], folosim potrivirea sumă–timp și evaluăm cu precision și recall
față de un ground truth exact.

**Diferențe:**

1. **Informații minime:** ascundem intenționat câmpurile care leagă tranzacțiile, deci metoda se
   aplică și bridge-urilor (majoritare) care nu le publică.
2. **Model de adversar explicit:** măsurăm cât din valoare rămâne urmăribilă când suma este
   împărțită (E2), ceea ce lucrările comparate nu cuantifică direct.
3. **Analiza sensibilității** la Δ și ε (E3), utilă investigatorilor care aplică metoda pe alte
   bridge-uri.
4. **Reproducibilitate:** datele, codul și rezultatele sunt publice în repository, spre deosebire de
   majoritatea seturilor din literatură, care nu mai sunt disponibile [16].

## 3.4 Unde ne așteptăm la rezultate similare sau mai bune

| Metrică | Așteptare față de [13]–[15] | Motiv |
|---|---|---|
| Precizie | **similară** (≥ 90%) pe bridge-uri rapide | latența mică și comisionul mărginit fac candidații puțini |
| Recall | **mai mic** | fără câmpurile interne, perechile ambigue (sume rotunde, tokeni frecvenți) rămân nelegate sau greșite |
| Aplicabilitate (nr. de bridge-uri) | **mai bună** | doar date publice generice |
| Robustețe măsurată la împărțirea sumei | **contribuție nouă** | neevaluată cantitativ în lucrările comparate |
| Reproducibilitate | **mai bună** | set de date și cod publicate |

## 3.5 Pregătirea validării pe un set real de date

Studiul de caz (capitolul 5) folosește o zi pe o singură rută. Validarea completă extinde
experimentul astfel:

1. **Perioadă:** o săptămână (`collect.py --hours 168`), ca să acopere tiparele de weekend și
   variația comisioanelor.
2. **Rute:** Ethereum → Arbitrum, Optimism, Base (același contract Across, alt `destinationChainId`).
3. **Al doilea bridge,** ca să verificăm generalizarea: un bridge cu ground truth public, de
   exemplu Stargate (protocolul de mesaje are identificatori publici).
4. **Seturi de date din literatură:** setul publicat de CONNECTOR [13] (dacă este încă disponibil,
   vezi [16]). Rulăm H1/H2 pe aceleași perechi și raportăm aceleași metrici ca autorii, ca să
   comparăm direct cifrele.
5. **Protocol:** parametrii Δ și ε se calibrează pe studiul de caz (ziua 1) și se evaluează pe
   restul săptămânii, fără recalibrare, ca să evităm supra-ajustarea.
