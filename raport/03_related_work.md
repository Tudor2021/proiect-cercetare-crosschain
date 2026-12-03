# 3. Related work

**Pe un singur lanț.** Meiklejohn et al. [1] introduc clusteringul de adrese Bitcoin
(*multi-input*, *change address*), iar Victor [2] adaptează ideea la Ethereum. Wang et al. [3] leagă
depunerile și retragerile din mixere (Tornado Cash) după adresă, gas, sumă și timp. Ideea de a
lega o intrare de o ieșire după sumă și timp vine de aici. La bridge-uri însă cele două capete
sunt pe lanțuri diferite, iar comisionul este variabil.

**Cross-chain.** Yousaf et al. [4] urmăresc primii fonduri între lanțuri (ShapeShift), legând
tranzacțiile prin datele din API-ul public al serviciului. Lin et al. [5]–[7] leagă automat
tranzacțiile bridge-urilor descentralizate, cu rate de ~92–96%, dar folosesc log-uri și câmpuri
specifice fiecărui bridge. Doar ~17% din bridge-uri oferă urmărire publică completă, iar
euristicile „soft” se degradează la ambiguitate mare [7]. Sub jumătate din seturile de date
publicate mai sunt disponibile [8].

| Lucrare | Ce leagă | Informații folosite | Adversar evaluat |
|---|---|---|---|
| [4] | exchange centralizat | API-ul serviciului, sumă, timp | nu |
| [3] | mixer, același lanț | adrese, gas, sumă, timp | parțial |
| [5]–[7] | bridge-uri | log-uri și câmpuri ale bridge-ului | degradare la ambiguitate |
| **această lucrare** | **bridge cu relayeri** | **doar token, sumă, timp (+ adresă)** | **da: împărțirea sumei** |

**Unde ne așteptăm să fim la fel de buni sau mai buni.** *Precizie* similară cu [5]–[7] pe
bridge-uri rapide, deoarece candidații sunt puțini. *Recall* mai mic, pentru că nu folosim
câmpurile interne. *Aplicabilitate* mai bună (orice bridge, doar date publice). *Robustețea la
împărțirea sumei* este măsurată explicit, iar datele și codul sunt publice.

**Pregătirea validării pe date reale.** (1) o săptămână de date în loc de o zi; (2) mai multe rute
(Ethereum → Optimism, Base); (3) un al doilea bridge cu ground truth public (de exemplu Stargate);
(4) setul de date al lui [5], dacă mai e disponibil, evaluat cu aceleași metrici ca autorii;
(5) parametrii se calibrează pe studiul de caz și se evaluează pe zilele noi, fără recalibrare.
