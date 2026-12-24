# Xbox Game Pass per Home Assistant

[English](https://github.com/DarthSonic/ha-game-pass/blob/main/README.md) · [Deutsch](https://github.com/DarthSonic/ha-game-pass/blob/main/README.de.md) · [Français](https://github.com/DarthSonic/ha-game-pass/blob/main/README.fr.md) · [Español](https://github.com/DarthSonic/ha-game-pass/blob/main/README.es.md) · **Italiano**

Scopri quando i giochi entrano nel tuo abbonamento Game Pass e quando lo lasciano, su console, su PC,
in EA Play e in Ubisoft+ Classics, e ricevi una notifica sui dispositivi che scegli. Una plancia già
pronta mostra i nuovi giochi delle ultime settimane con le loro copertine, cosa arriva, cosa esce,
consigli per genere e valutazione e, se usi l'integrazione Xbox di Home Assistant, la tua Xbox.

<!-- ha-marketplace:exclude-start -->
[![Apri la tua istanza di Home Assistant e apri questo repository nel Marketplace.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=DarthSonic&repository=ha-game-pass&category=integration)
<!-- ha-marketplace:exclude-end -->
[![Apri la tua istanza di Home Assistant e inizia a configurare Xbox Game Pass.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=xbox_game_pass)
[![Apri la tua istanza di Home Assistant e importa il blueprint di notifica.](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FDarthSonic%2Fha-game-pass%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fxbox_game_pass%2Fgame_pass_news.yaml)

![La vista Arrivi e partenze della plancia: i giochi in arrivo nel Game Pass con le date e il segno Day One, i giochi seguiti e i giochi in uscita con i giorni rimasti, ognuno con l'abbonamento che richiede](https://raw.githubusercontent.com/DarthSonic/ha-game-pass/main/docs/images/dashboard.jpg)

> [!TIP]
> **Gratuita e open source.** Se l'integrazione ti dice in tempo cosa arriva nel Game Pass e cosa lo
> lascia, puoi sostenerne lo sviluppo, su GitHub oppure, senza account, su Ko-fi:
>
> [![Sponsorizzami su GitHub](https://raw.githubusercontent.com/DarthSonic/ha-game-pass/main/docs/images/sponsor-github.svg)](https://github.com/sponsors/DarthSonic) [![Sostienimi su Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/darthsonic)

- **Nessun account, nessuna chiave API.** L'integrazione legge il catalogo pubblico del Game Pass che
  usano xbox.com e le app Xbox, per la tua regione dello Store e la tua lingua.
- **Per il tuo abbonamento.** Ultimate, PC Game Pass, Premium o Essential: sensori, calendario,
  notifiche e plancia mostrano i giochi dell'abbonamento che hai. I dettagli di un gioco nominano ogni
  abbonamento in cui si trova.
- **Per piattaforma e tutte insieme.** Console, PC, EA Play e Ubisoft+ Classics hanno ciascuna un
  dispositivo; un altro le riunisce senza doppioni.
- **Filtro cloud.** Consigli e notifiche si possono limitare ai giochi che puoi giocare in streaming.
- **Notifiche ovunque.** Un blueprint invia le novità ai telefoni (con copertina e link allo Store),
  alle entità di notifica, ai televisori, ad Alexa e ad altre azioni di notifica, alla sintesi vocale,
  a una notifica persistente o alle tue azioni.
- **Plancia inclusa.** È nella barra laterale subito dopo la configurazione e si adatta agli schermi dal
  telefono al televisore. Un clic su un gioco ne mostra gli screenshot, il trailer e la descrizione.
  Puoi anche aggiungerne una tua, prenderne il controllo e cambiare tutto.
- **Ricerca.** Una pagina della plancia cerca nel catalogo per titolo, sviluppatore o editore, con
  filtri per piattaforma, stato, abbonamento, genere, dispositivi, editore, sviluppatore, anno,
  classificazione per età, valutazione, dimensioni, prezzo, cloud, Day One e i tuoi giochi seguiti,
  ognuno con più valori insieme.
- **Chiedi ad Assist.** Un secondo blueprint risponde a *Cosa c'è di nuovo nel Game Pass?*, *Cosa
  lascia il Game Pass?* o *C'è Starfield nel Game Pass?* in cinque lingue, con l'agente integrato di
  Home Assistant. Gli agenti IA ricevono strumenti propri, e due azioni danno agli script gli elenchi e
  una ricerca.
- **In cinque lingue.** Inglese, tedesco, francese, spagnolo e italiano. Entità, plancia, calendario e
  giochi seguiti seguono la lingua del tuo Home Assistant; il blueprint ha una sua impostazione per le
  notifiche. Le correzioni ai testi francesi, spagnoli e italiani, compresa questa pagina, sono
  benvenute in una [issue](https://github.com/DarthSonic/ha-game-pass/issues).
- **Giochi seguiti.** Segui i giochi dai loro dettagli, oppure lascia che l'integrazione aggiunga i
  giochi del Game Pass installati sulla tua Xbox. Ricevi un messaggio quando un gioco seguito arriva
  (sulle piattaforme che scegli), quando Microsoft annuncia che esce e qualche giorno prima che se ne
  vada. L'elenco dei giochi seguiti è anche una lista di attività.
- **Quale abbonamento serve a un gioco.** Gli elenchi e i dettagli contrassegnano ogni gioco con
  l'abbonamento più piccolo che lo comprende, nel colore dell'abbonamento.
- **Meglio con l'integrazione Xbox.** Configura anche l'[integrazione Xbox](#consigliata-integrazione-xbox)
  di Home Assistant: l'elenco dei giochi seguiti si riempie da solo con i giochi della tua console, e la
  plancia riceve una vista della tua Xbox.

Richiede Home Assistant 2026.11 o successivo.

**Giochi anche su PlayStation?** [PlayStation Plus per Home Assistant](https://github.com/DarthSonic/ha-playstation-plus) fa lo stesso per i giochi di PlayStation Plus.

**La rete Xbox non funziona?** [Xbox Status per Home Assistant](https://github.com/DarthSonic/ha-xbox-status) mostra lo stato di tutti i servizi Xbox e segnala le interruzioni.

<!-- ha-marketplace:exclude-start -->
## Installazione

**Marketplace:** usa il primo pulsante qui sopra, oppure apri *Impostazioni → Marketplace* e aggiungi
`https://github.com/DarthSonic/ha-game-pass` come repository personalizzato del tipo *Integrazione*.
Il Marketplace ti chiede prima di collegare un account GitHub. Poi installa *Xbox Game Pass* e riavvia
Home Assistant. Quando il repository sarà nel catalogo del Marketplace, basterà cercarlo.

**Manuale:** copia `custom_components/xbox_game_pass` nella cartella `custom_components` della tua
configurazione e riavvia Home Assistant.
<!-- ha-marketplace:exclude-end -->

## Configurazione

*Impostazioni → Dispositivi e servizi → Aggiungi integrazione → Xbox Game Pass.*

| Campo | Predefinito | Cosa fa |
|---|---|---|
| Regione dello Store | il paese del tuo Home Assistant | Codice di due lettere come `US`, `GB`, `DE`. Il catalogo, i prezzi e le date dipendono da esso. |
| Lingua | la lingua del tuo Home Assistant | Come `en-US` o `de-DE`. Titoli, generi e link allo Store la usano. |
| Il tuo abbonamento | Game Pass Ultimate | Ultimate, PC Game Pass, Premium o Essential. Vedi [Abbonamenti](#abbonamenti). |

Puoi aggiungere l'integrazione una volta per ogni regione e lingua.

### Consigliata: integrazione Xbox

Questa integrazione funziona da sola, dal catalogo pubblico.
L'[integrazione Xbox](https://www.home-assistant.io/integrations/xbox/) inclusa in Home Assistant
accede al tuo account Xbox e aggiunge ciò che solo il tuo account sa. Con entrambe configurate:

- **L'elenco dei giochi seguiti si riempie da solo.** I giochi del Game Pass installati sulle tue
  console finiscono tra i [giochi seguiti](#giochi-installati): ricevi un messaggio quando uno di essi
  sta per uscire, senza doverlo seguire tu.
- **La plancia riceve *La mia Xbox*:** stato online, a cosa stai giocando, gamerscore, amici, tempo di
  gioco e lo spazio libero della console, con l'indicazione se i nuovi giochi ci stanno.

[![Apri la tua istanza di Home Assistant e inizia a configurare l'integrazione Xbox.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=xbox)

Le due si possono configurare in qualsiasi ordine; questa integrazione trova da sola l'integrazione
Xbox.

### Opzioni

*Impostazioni → Dispositivi e servizi → Xbox Game Pass → Configura.* Il primo passo chiede il tuo
abbonamento, il secondo offre le piattaforme di quell'abbonamento e le altre opzioni.

| Opzione | Predefinito | Cosa fa |
|---|---|---|
| Il tuo abbonamento | Game Pass Ultimate | Di quale abbonamento vengono mostrati e segnalati i giochi. |
| Piattaforme | tutte le piattaforme dell'abbonamento | Quali cataloghi vengono letti. Ognuno riceve un dispositivo. Ciò che hai scelto resta selezionato; vengono selezionate anche le piattaforme che aggiunge un abbonamento appena scelto. Le configurazioni precedenti alla 0.3 mantengono console, PC ed EA Play finché non salvi qui; con Ultimate, Ubisoft+ Classics è selezionato. |
| Nuovi giochi delle ultime settimane | 4 | Quanto indietro guardano i sensori *Nuovi giochi*. Microsoft elenca circa otto settimane. |
| Includi contenuti aggiuntivi e season pass | disattivata | Gli elenchi «aggiunti di recente» di Microsoft contengono anche contenuti aggiuntivi. Per impostazione predefinita sono esclusi. |
| Controlla ogni | 6 h | Tempo tra due controlli. Poco dopo un orario di arrivo o di uscita noto avviene un controllo in più, così in quei giorni le novità non arrivano mai con più di qualche minuto di ritardo. |
| Carica i dettagli di tutto il catalogo | attivata | Necessaria per i consigli, l'elenco dei generi e la [pagina di ricerca](#ricerca) su tutto il catalogo. I dettagli vengono caricati una volta al giorno in background; con Premium ed Essential sempre, perché lì si trovano i loro giochi in uscita. |
| Strumenti per gli agenti IA di Assist | attivata | Permette a un agente di conversazione IA di rispondere alle domande sul Game Pass e di aggiungere giochi ai tuoi giochi seguiti; vedi [Assist](#assist). Gli strumenti accompagnano ogni richiesta all'agente e la allungano un po'. Disattivata, toglie solo questi strumenti: se un agente vede i giochi seguiti come lista di attività dipende dalla loro esposizione ad Assist. |
| Plancia nella barra laterale | attivata | Mostra la [plancia](#plancia) già pronta, a meno che tu non ne abbia già aggiunta una tua. Con più voci, resta finché una di esse ha l'opzione attivata. |

Se cambi l'abbonamento o le piattaforme, vengono rimossi i dispositivi delle piattaforme che non
vengono più lette, con le loro entità (e i nomi che hai dato loro). Il primo controllo dopo una
modifica si limita a leggere i nuovi elenchi, quindi non invia novità.

### Abbonamenti

| Abbonamento | Piattaforme | Cloud gaming |
|---|---|---|
| Game Pass Ultimate | console, PC, EA Play, Ubisoft+ Classics | sì |
| PC Game Pass | PC, EA Play | no |
| Game Pass Premium | console, PC | sì |
| Game Pass Essential | console, PC | sì |

Per Ultimate e PC Game Pass, Microsoft ha elenchi propri per i giochi nuovi, annunciati, in uscita e
popolari. Per Premium ed Essential l'integrazione legge il catalogo proprio dell'abbonamento e i giochi
nuovi e annunciati; i giochi escono quando lo dice l'elenco delle uscite di Microsoft o quando si
avvicina la data di uscita propria dell'abbonamento, e l'elenco dei popolari è quello di Ultimate,
ristretto all'abbonamento. Essential ha pochi giochi annunciati; spesso il suo elenco è vuoto.
Ubisoft+ Classics è completo solo con Ultimate; PC Game Pass e Premium comprendono alcuni dei suoi
giochi, che compaiono nei loro elenchi PC e console.

## Cosa ottieni

Ogni dispositivo di piattaforma (*Game Pass Console*, *PC Game Pass*, *EA Play*, *Ubisoft+ Classics*,
*Game Pass Complessivo*; con Premium ed Essential il dispositivo PC si chiama *Game Pass PC*) ha:

| Entità | Stato | Attributi |
|---|---|---|
| Nuovi giochi | numero di giochi aggiunti nel periodo | `games`, `window_weeks` |
| In arrivo | numero di giochi annunciati | `games` (con `date`, `date_tba`, `day_one`) |
| In uscita | numero di giochi che stanno per uscire | `games` (con `exit`, `days_left`) |
| Prossimo arrivo | momento in cui arriva il prossimo gioco annunciato | `title`, `image`, `url`, `days_left` |
| Prossima uscita | momento in cui esce il prossimo gioco | `title`, `image`, `url`, `days_left` |
| I più popolari (console e PC) | titolo del gioco più popolare | `games` |
| Dimensione del catalogo | numero di giochi nel catalogo | |
| Valore dei nuovi giochi | somma dei prezzi nello Store dei nuovi giochi | |
| Programma (calendario) | arrivi e uscite come eventi di un giorno intero | |
| Novità (evento) | attiva `added`, `announced`, `leaving`, `reminder` o `watchlist` | `games`, `titles`, `count`, `platform`; per i promemoria e i giochi seguiti `reminder_platform` (su *Game Pass Complessivo* `reminder_platforms`), per i giochi seguiti `stage` |

Il dispositivo *Game Pass Complessivo* ha anche il sensore *Consigliati* e i suoi filtri: *Filtro per
genere*, *Filtro per piattaforma* e, per gli abbonamenti con cloud gaming, l'interruttore *Solo giochi
Cloud*. I consigliati sono i migliori giochi che corrispondono, al massimo 100, ognuno con una
valutazione ponderata di almeno 4,0. La valutazione ponderata tiene conto di quante persone hanno
votato, così cinque stelle da due valutazioni non vengono prima di 4,8 da milioni: la valutazione di
ogni gioco viene avvicinata alla media del catalogo, come se altre 100 persone gli avessero dato quel
voto medio. I giochi senza valutazione non sono consigliati. Senza genere restano i 100 migliori;
all'interno di un genere di solito sono meno quelli che arrivano a 4,0. Lo stato del sensore li conta,
il suo attributo `games` contiene i primi 20; la plancia sfoglia il resto. L'entità *Minimum rating*
della 0.3 non c'è più: in un elenco che inizia con i migliori poteva solo tagliarne la fine.
Ha inoltre i [giochi seguiti](#giochi-seguiti):

| Entità | Cos'è |
|---|---|
| Giochi seguiti (lista di attività) | i giochi seguiti; spuntane uno, rimuovilo o aggiungine uno con il suo titolo |
| Giochi seguiti (sensore) | numero di giochi seguiti non spuntati; `games` (ognuno con `watch`: `coming`, `available`, `leaving` o `gone`, `reminders`: le piattaforme con un promemoria all'arrivo, `source`: `manual` o `installed`, `completed` e, mentre esce, `days_left`) e `plan`, il tuo abbonamento. Prima della 0.4 si chiamava *Reminders*; il suo ID entità resta lo stesso. |
| Giochi seguiti: ultimo avviso prima dell'uscita (numero) | giorni prima di un'uscita per l'ultimo avviso, da 0 a 14, 3 per impostazione predefinita; 0 non ne invia nessuno |
| Giochi seguiti: aggiungi i giochi installati (interruttore) | solo con una piattaforma console; vedi [Giochi installati](#giochi-installati) |

Ogni gioco in un attributo `games` ha `id`, `title`, `image` (copertina, 300 px), `hero` (immagine
larga), `url` (pagina dello Store), `date`, `genres`, `rating` (0–5), `rating_count`, `platforms`,
`cloud` (giocabile in streaming con il tuo abbonamento), `tiers` (gli abbonamenti che lo comprendono),
`size_gb`, `price`, `price_formatted`, `release_date`, `ea_play`, `dlc`, `age_rating`, `xbox_title_id`
e, nella vista combinata, `game_pass` (le piattaforme su cui si trova). Gli elenchi dei giochi non
vengono scritti nel database del recorder, quindi non lo fanno crescere.

### Cosa conta come «nuovo»

Un gioco è nuovo quando Microsoft lo elenca come *aggiunto di recente* per la piattaforma e la sua data
nel Game Pass rientra nel periodo. Conta solo la data del pass del tuo abbonamento per quella
piattaforma, così una data più recente di un altro abbonamento non fa sembrare nuovo un gioco vecchio.
L'unica eccezione, con Ultimate e PC Game Pass, è un gioco EA Play senza una data propria: è arrivato
nel Game Pass con EA Play e prende la data di EA Play. Un gioco elencato senza alcuna data conta come
nuovo e viene mostrato senza data. Per EA Play e Ubisoft+ Classics, che non hanno un elenco *aggiunti
di recente*, conta la loro data. Il primo controllo dopo la configurazione si limita a leggere gli
elenchi; dal secondo controllo in poi, ogni cambiamento attiva un evento *Novità*. Un elenco che non si
riesce a leggere mantiene il suo ultimo contenuto, così una breve interruzione non fa mai sembrare i
giochi nuovi o scomparsi.

## Notifiche

Importa il blueprint con il terzo pulsante qui sopra, oppure in *Impostazioni → Automazioni e scenari
→ Progetti → Importa progetto* (nell'interfaccia italiana i blueprint si chiamano *Progetti*) con
questo indirizzo:

```
https://github.com/DarthSonic/ha-game-pass/blob/main/blueprints/automation/xbox_game_pass/game_pass_news.yaml
```

Poi crea un'automazione da esso. Il blueprint si chiama *Xbox Game Pass – news notification*; Home
Assistant ne mostra le impostazioni in inglese. Scegli le entità *Novità* delle piattaforme che vuoi
(oppure quella di *Game Pass Complessivo*, non entrambe, altrimenti un gioco su console e PC viene
segnalato due volte), i tipi di novità e qualsiasi combinazione di destinazioni:

- **Entità di notifica** (*Notify entities*): le offrono le integrazioni più recenti.
- **Dispositivi con l'app Companion** (*Companion app devices*): con copertina, link allo Store, canale
  e raggruppamento.
- **Azioni di notifica per nome** (*Notify actions by name*): per televisori e altri servizi, per
  esempio `lg_webos_tv_living_room`.
- **Azioni di notifica che leggono ad alta voce** (*Notify actions that read aloud*): per esempio
  `alexa_media_kitchen`, con un breve testo parlato.
- **Sintesi vocale** (*Text-to-speech engine*): un motore TTS e gli altoparlanti da usare.
- **Notifica persistente** in Home Assistant (*Persistent notification in Home Assistant*).
- **Le tue azioni** (*Your own actions*), con le variabili `title`, `message`, `message_short`,
  `games`, `image`, `url`, `platform`, `event_type` e `stage`.

*Reminders for single games* (promemoria per singoli giochi) e *Departures of watched games* (uscite
dei giochi seguiti) sono attivi per impostazione predefinita; vedi [Giochi seguiti](#giochi-seguiti).
*Only games you can stream* esclude i giochi che vanno installati (i messaggi dei giochi seguiti
vengono sempre inviati; PC Game Pass non ha il cloud gaming). In *More options* puoi aggiungere
condizioni (per esempio solo quando qualcuno è in casa). *Language of the notification* imposta la
lingua dei messaggi: English, Deutsch, Français, Español o Italiano.
Un blueprint importato prima della 0.3 funziona ancora; importalo di nuovo per avere l'opzione cloud e
il nome Ubisoft+ Classics nel titolo. Un blueprint importato prima della 0.5 offre solo inglese e
tedesco; importalo di nuovo per le altre lingue.

Senza il blueprint, usa tu stesso l'entità evento come attivazione:

```yaml
triggers:
  - trigger: event.received
    target:
      entity_id: event.game_pass_console_news
    options:
      event_type: [added]
actions:
  - action: notify.notify
    data:
      title: New on Game Pass
      message: "{{ trigger.to_state.attributes.titles | join(', ') }}"
```

Gli ID delle entità seguono la lingua che Home Assistant aveva quando l'integrazione è stata
configurata: in un'installazione italiana questa entità è `event.game_pass_console_novita`.

## Giochi seguiti

Apri un gioco nella plancia e premi *Segui*. I giochi seguiti sono nella vista *Arrivi e partenze* e,
come lista di attività *Giochi seguiti*, ovunque Home Assistant mostri le liste di attività: spunta un
gioco quando hai finito con esso (resta nell'elenco e non invia più nulla), rimuovilo, oppure aggiungi
un gioco scrivendone il titolo; viene cercato nei cataloghi delle tue piattaforme. Negli altri elenchi
un segnalibro 🔖 indica un gioco seguito, una campanella 🔔 uno con un promemoria all'arrivo.

Un gioco seguito invia:

- **Quando arriva,** per le piattaforme che scegli in *Ricordamelo all'arrivo* (solo giochi
  annunciati): un messaggio per piattaforma, una volta, quando il gioco è nel Game Pass di quella
  piattaforma (*Promemoria: ora nel Game Pass (Console)*). Se scegli una piattaforma, il gioco viene
  aggiunto ai giochi seguiti; dopo il messaggio ci resta.
- **Quando Microsoft annuncia che esce:** *Giochi seguiti: uscita dal Game Pass*, con la data.
- **Un ultimo avviso** poco prima che esca: *Giochi seguiti: ultimi giorni nel Game Pass*, con i giorni
  rimasti. Quanti giorni prima lo imposti con il numero *Giochi seguiti: ultimo avviso prima
  dell'uscita* del dispositivo *Game Pass Complessivo* (3 per impostazione predefinita, 0 per nessuno).
  Un'uscita annunciata entro questi giorni riceve solo l'ultimo avviso. Se Microsoft sposta la data,
  ricevi di nuovo un messaggio.

Un gioco che inizi a seguire quando la plancia ne mostra già l'uscita non riceve l'annuncio, solo
l'ultimo avviso, e nessuno se inizi a seguirlo negli ultimi giorni. Per i giochi aggiunti dalla tua
console, un'uscita già nota conta come nuova.

I messaggi partono tramite il blueprint di notifica, alle stesse destinazioni delle altre novità.
Un'automazione che ascolta l'entità *Novità* di una piattaforma e quella di *Game Pass Complessivo*
invia ogni messaggio una volta; con la sola entità di *Game Pass Complessivo*, un gioco che lascia
console e PC riceve un messaggio per entrambi. Quando nessuna automazione li invierebbe, i dettagli
del gioco lo dicono e offrono di importare il blueprint. Un gioco seguito che compare anche nelle
novità generali (*Added to Game Pass*, *Leaving soon*) riceve entrambi i messaggi.

Un gioco è arrivato quando Microsoft lo elenca come aggiunto di recente per la piattaforma, oppure nel
suo catalogo una volta arrivata la sua data; un gioco elencato in anticipo aspetta la sua data. Per EA
Play decide la data. Poco dopo un orario di arrivo o di uscita noto avviene un controllo, così quel
giorno un messaggio arriva al massimo con qualche minuto di ritardo, e ciò che è successo mentre Home
Assistant era spento viene segnalato al primo controllo. I giochi seguiti appartengono
all'installazione di Home Assistant, non a una persona, e restano dopo i riavvii. I promemoria
impostati con la 0.2 o la 0.3 sono tra i giochi seguiti dopo l'aggiornamento.

### Giochi installati

Con l'[integrazione Xbox](https://www.home-assistant.io/integrations/xbox/) di Home Assistant
configurata e una piattaforma console scelta, l'interruttore *Giochi seguiti: aggiungi i giochi
installati* (sul dispositivo *Game Pass Complessivo*, in *Configurazione*) è attivo fin dall'inizio.
Ogni 15 minuti l'integrazione chiede all'integrazione Xbox quali giochi sono installati sulle tue
console (funziona anche mentre una console è spenta) e aggiunge ai giochi seguiti quelli che sono nei
tuoi cataloghi Game Pass per console (console, EA Play, Ubisoft+ Classics): giochi a cui puoi giocare
ora, in uscita o annunciati (questi ricevono il promemoria all'arrivo per la console). Un gioco la cui
uscita è già annunciata quando viene aggiunto riceve subito il suo messaggio, perché non l'hai visto
nella plancia. Un gioco disinstallato lascia di nuovo l'elenco, a meno che non l'abbia seguito tu; un
gioco che togli dall'elenco resta fuori finché è installato. Quando una console non risponde, non
viene tolto nulla. Se spegni l'interruttore, i giochi aggiunti escono dall'elenco, e l'interruttore
resta spento. Senza l'integrazione Xbox l'interruttore non trova nessuna console e non fa nulla.

**Blueprint precedente alla versione 0.4:** le automazioni create da esso non inviano messaggi sui
giochi seguiti (se precedente alla 0.2, nemmeno promemoria). Home Assistant mostra allora una
riparazione in *Impostazioni → Riparazioni*. La riparazione sostituisce il file del blueprint con la
versione fornita con l'integrazione e ricarica le automazioni; le loro impostazioni restano, e
promemoria e messaggi dei giochi seguiti sono attivi. Puoi anche importare di nuovo il blueprint tu
stesso (*Impostazioni → Automazioni e scenari → Progetti → ⋮ → Reimporta il progetto*).

Senza il blueprint, usa come attivazione `event_type: [reminder, watchlist]`. `reminder_platform`
indica la piattaforma; sull'entità di *Game Pass Complessivo*, `reminder_platforms` le elenca e
`platform_entities` associa a ognuna l'entità delle novità della sua piattaforma. Per i giochi
seguiti, `stage` è `announced` o `final` (l'ultimo avviso).

## Plancia

*Xbox Game Pass* appare nella barra laterale appena configuri l'integrazione. Se hai già aggiunto tu una
plancia del Game Pass, la tua resta com'è e non ne appare una seconda. La plancia trova da sola le entità
e ha cinque viste:

- **Novità:** i nuovi giochi per piattaforma con copertina, data, generi, valutazione e gioco in cloud.
  Una piattaforma senza nuovi giochi viene per ultima.
- **Arrivi e partenze:** i giochi annunciati (con *Day One*), i tuoi [giochi seguiti](#giochi-seguiti)
  e i giochi in uscita con i giorni rimasti, in tre colonne di uguale larghezza. Le entità calendario
  *Programma* restano per una scheda calendario o per il calendario di Home Assistant.
- **Scopri:** una barra su tutta la larghezza con i filtri per genere, piattaforma e cloud, e sotto i
  consigliati che scelgono, altrettanto larghi e in colonne, 20 per pagina con pulsanti in alto e in
  basso a destra per sfogliare tutti quelli che corrispondono. Sotto di essi i giochi più popolari su
  console e su PC e le statistiche del catalogo, in tre colonne di uguale larghezza.
- **La mia Xbox** (solo con l'integrazione Xbox di Home Assistant): stato online, a cosa stai
  giocando, gamerscore, amici, tempo di gioco dell'ultima settimana, la console, lo spazio libero e se
  i nuovi giochi ci stanno.
- **Cerca:** tutto il catalogo con testo e filtri, vedi [Ricerca](#ricerca). Senza l'integrazione Xbox
  è la quarta vista.

Se nella plancia compare *Timeout waiting for strategy element*, la pagina era già aperta durante la configurazione, oppure
è stata caricata mentre Home Assistant si avviava. Ricaricala una volta; chiudi e riapri l'app.

**Fai clic su un gioco** (sulla copertina o sul titolo) per aprirne i dettagli: un carosello di
screenshot e trailer (con audio, nei browser attuali e nelle app Companion), la descrizione completa,
generi, valutazione, piattaforme, gli abbonamenti che comprendono il gioco, dimensioni, classificazione
per età e prezzo nello Store, un link alla pagina dello Store e i pulsanti *Segui* e *Ricordamelo
all'arrivo*. I dettagli vengono caricati quando apri un gioco e conservati per un giorno, così non
riempiono il database. Scorri con il dito, usa le frecce o i tasti freccia per passare da
un'immagine all'altra; *Chiudi*, Esc o un clic all'esterno chiudono i dettagli. Sui telefoni i
dettagli riempiono lo schermo.

Gli elenchi e i dettagli contrassegnano ogni gioco con l'abbonamento più piccolo che lo comprende: *da
Essential*, *da Premium*, *da PC Game Pass*, *Ultimate / PC Game Pass* (su console con Ultimate, su PC
con PC Game Pass) o *solo Ultimate*. Con Essential gli elenchi omettono l'etichetta, perché tutti i
loro giochi ne fanno parte. Le etichette hanno i colori degli abbonamenti su xbox.com, i giochi cloud
ricevono un'etichetta azzurra *Cloud*, e la valutazione appare come stelle. Negli elenchi la
valutazione e le piattaforme hanno una riga propria sotto la data e i generi, e le etichette un'altra
ancora; nei dettagli anche generi, abbonamenti e piattaforme sono etichette. Console, PC e cloud hanno
la loro icona. PC Game Pass conta solo per i giochi che funzionano su PC: Microsoft dà il suo pass
anche ad alcuni giochi che lo Store ha solo per console. Un trailer parte con un tocco sul suo
pulsante di riproduzione e solo allora viene caricato.

Un tema può cambiare i colori con queste variabili: `xgp-essential-color`, `xgp-premium-color`,
`xgp-pc-game-pass-color`, `xgp-ultimate-color`, `xgp-cloud-color` e `xgp-star-color`. Negli elenchi
le etichette sono un po' più scure che nei dettagli, così restano in secondo piano;
`xgp-tag-brightness` imposta quanto (predefinito `0.8`, `1` per il colore pieno).

![I dettagli di un gioco: trailer e screenshot, il pulsante Segui e i promemoria all'arrivo per piattaforma, valutazione, piattaforme, abbonamenti, sviluppatore, dimensioni, classificazione per età e descrizione](https://raw.githubusercontent.com/DarthSonic/ha-game-pass/main/docs/images/details.jpg)

![Su un telefono: l'elenco dei nuovi giochi e i dettagli di un gioco a schermo intero](https://raw.githubusercontent.com/DarthSonic/ha-game-pass/main/docs/images/phone.jpg)

Le immagini mostrano l'interfaccia in inglese. Le viste sono di tipo *Sezioni*, quindi le colonne
seguono lo schermo: una su un telefono, due su un tablet in verticale, di più su monitor e televisori.

La plancia nella barra laterale non si può modificare. Per averne una tua, disattiva *Plancia nella barra
laterale* nelle opzioni, poi scegli *Impostazioni → Plance → Aggiungi plancia → Xbox Game Pass* (in
*Plance della comunità*). Per cambiarla, aprila, *⋮ → Modifica plancia → Prendi il controllo*. Tutto
tranne gli elenchi dei giochi sono schede incluse in Home Assistant.

In YAML la plancia è:

```yaml
strategy:
  type: custom:xbox-game-pass
  # entry_id: <id>     quale voce, se hai configurato più regioni
  # my_xbox: false     senza la vista La mia Xbox
  # max_columns: 4     al massimo tante colonne sugli schermi larghi (Arrivi e partenze e Scopri: al massimo tre)
  # layout: grid       elenchi di giochi come griglie di copertine invece che come elenchi
  # sponsor: false     senza il piè di pagina con i link per sostenere il progetto
  # search: false      senza la vista Cerca
```

In fondo allo schermo ogni vista ha un piè di pagina sottile e semitrasparente con due piccoli link per
sostenere il progetto, su GitHub Sponsors e su Ko-fi. I pulsanti li disegna la plancia stessa, quindi
non carica nulla da altri siti. La *x* nasconde il piè di pagina per 30 giorni; `sponsor: false` lo
toglie del tutto.

Con `layout: grid` gli elenchi diventano griglie di copertine, qui la vista *Scopri*:

![La vista Scopri come griglie di copertine: i consigliati su tutta la larghezza, 20 per pagina con i pulsanti per sfogliare, e sotto i giochi più popolari su console e su PC](https://raw.githubusercontent.com/DarthSonic/ha-game-pass/main/docs/images/grid.jpg)

### Scheda per gli elenchi di giochi

L'integrazione include la scheda che la sua plancia usa per gli elenchi di giochi. Puoi aggiungerla a
qualsiasi plancia (*Aggiungi scheda → Xbox Game Pass games*):

```yaml
type: custom:xbox-game-pass-games
entity: sensor.game_pass_console_new_games   # qualsiasi sensore di questa integrazione con "games"
layout: list            # oppure grid: una griglia di copertine
limit: 10               # facoltativo: al massimo questo numero di giochi
page_size: 20           # facoltativo: tanti giochi per pagina, con pulsanti per sfogliare il resto
show_platforms: true    # facoltativo: su quali piattaforme Game Pass si trova ogni gioco
title: New on console   # facoltativo
```

La scheda capisce dal sensore che tipo di elenco mostra (nuovi, in arrivo, in uscita, popolari,
consigliati, oppure `reminders` per i giochi seguiti); `kind:` lo imposta a mano. Una scheda larga
almeno 640 px dispone l'elenco in colonne, quante ne stanno. Con `page_size`, la scheda mostra quel
numero di giochi alla volta e sfoglia il resto; per i consigliati chiede a Home Assistant ogni pagina
successiva, per i filtri così come sono impostati.

### Ricerca

La vista *Cerca* trova i giochi nei cataloghi delle tue piattaforme: per parole del titolo, dello
sviluppatore o dell'editore, e con filtri. I titoli che sono il testo cercato o iniziano con esso
vengono per primi, poi quelli con tutte le parole nel titolo, poi gli altri; all'interno di ciascun
gruppo, l'ordine è per titolo, valutazione, ultimi arrivi nel Game Pass o data di uscita, come scegli
tu.

![La vista Cerca: una casella di ricerca e l'ordinamento, i filtri scelti Shooter e Cloud come chip, i filtri con il numero di giochi che ogni valore mostrerebbe, e i giochi che corrispondono, ordinati per valutazione](https://raw.githubusercontent.com/DarthSonic/ha-game-pass/main/docs/images/search.jpg)

| Filtro | Valori |
|---|---|
| Piattaforma | console, PC, EA Play, Ubisoft+ Classics (le piattaforme che hai scelto) |
| Stato | giocabile ora, nuovo, lasciano presto il Game Pass, in arrivo |
| Abbonamento | l'abbonamento più piccolo che comprende il gioco, come nelle etichette |
| Genere, Editore, Sviluppatore | come li chiama lo Store |
| Giocabile su | Xbox Series X\|S, Xbox One, PC, dispositivi portatili |
| Anno di uscita, Classificazione | come li indica lo Store |
| Valutazione | da 4,5 a 5, da 4 a 4,5, da 3 a 4, sotto 3, senza valutazione |
| Dimensioni | sotto 10 GB, da 10 a 50 GB, da 50 a 100 GB, 100 GB e oltre |
| Prezzo nello Store | gratis, e fino a quattro fasce con limiti tondi ricavati dai prezzi del catalogo, nella tua valuta |
| Caratteristiche | cloud, Day One, tra i giochi seguiti |

Ogni filtro accetta più valori: un gioco compare quando ne ha uno. I filtri si restringono a vicenda,
e le caratteristiche devono corrispondere tutte. Ogni valore dice quanti giochi mostrerebbe con gli
altri filtri così come sono. Editori e sviluppatori sono ordinati per numero di giochi, e i nomi che
lo Store scrive in più modi che differiscono solo per maiuscole o spazi («Ubisoft», «UBISOFT») contano
come uno solo; le altre varianti («Ubisoft Entertainment») restano separate. Un filtro con più di
dodici valori mostra i primi dodici, un pulsante per il resto e una casella per restringere l'elenco.
I valori scelti stanno sopra i risultati, ognuno con un pulsante per rimuoverlo. Con una piattaforma
scelta, stato, date e abbonamento sono quelli su quella piattaforma.

Sugli schermi larghi i filtri stanno accanto ai giochi; su telefoni e tablet il pulsante *Filtri* li
apre sopra i giochi. La vista mostra 20 giochi per pagina. Un prodotto con una propria versione PC ha
una riga a sé, come negli altri elenchi. Ciò che hai cercato viene conservato nel browser, quindi ogni
dispositivo ha la sua ricerca. Senza l'opzione *Carica i dettagli di tutto il catalogo*, vengono
trovati solo i giochi degli elenchi (nuovi, in arrivo, in uscita, popolari); la vista lo segnala.

La ricerca è una scheda che puoi aggiungere anche ad altre plance (*Aggiungi scheda → Xbox Game Pass
search*):

```yaml
type: custom:xbox-game-pass-search
entity: sensor.game_pass_overall_recommendations   # un sensore qualsiasi della voce in cui cercare
layout: list            # oppure grid: una griglia di copertine
title: Search           # facoltativo
```

**Tempo di gioco:** un aiutante *Statistiche storiche* sul sensore *In game* dell'integrazione Xbox
conta le tue ore al giorno o alla settimana (*Impostazioni → Dispositivi e servizi → Aiutanti → Crea
aiutante → Statistiche storiche*).

## Assist

**Blueprint:** importa *Xbox Game Pass – Assist* e crea un'automazione da esso:

[![Apri la tua istanza di Home Assistant e importa il blueprint per Assist.](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FDarthSonic%2Fha-game-pass%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fxbox_game_pass%2Fgame_pass_assist.yaml)

```
https://github.com/DarthSonic/ha-game-pass/blob/main/blueprints/automation/xbox_game_pass/game_pass_assist.yaml
```

Scegli in *Platform* la piattaforma a cui si riferiscono le domande (per impostazione predefinita
tutte le tue) e in *Games named in an answer* quanti titoli nomina una risposta. Poi chiedi ad Assist,
a voce o per iscritto:

| Domanda | English | Italiano |
|---|---|---|
| Novità | *What's new on Game Pass?* | *Cosa c'è di nuovo nel Game Pass?* |
| In arrivo | *What's coming to Game Pass?* | *Cosa arriva nel Game Pass?* |
| In uscita | *What's leaving Game Pass?* | *Cosa lascia il Game Pass?* |
| Un gioco | *Is Starfield on Game Pass?* | *C'è Starfield nel Game Pass?* |

In italiano Assist capisce anche, per esempio, *Starfield è nel Game Pass?* e *Ci sono giochi in
arrivo nel Game Pass?*. Funzionano anche il tedesco, il francese e lo spagnolo, per esempio *Was ist
neu im Game Pass?*, *Quoi de neuf dans le Game Pass ?* o *¿Qué llega a Game Pass?*; la risposta
arriva nella lingua del tuo Assist. Su un gioco, Assist dice se è nel Game Pass e su quali
piattaforme, oppure quando arriva o esce; per un titolo che non conosce ne nomina di simili. Il
blueprint funziona con l'agente di conversazione integrato di Home Assistant, che gira sul tuo
hardware, e anche quando un agente IA gestisce tutto il resto, perché frasi come queste ricevono
risposta per prime. Una nuova versione del blueprint arriva con una nuova importazione (*Impostazioni
→ Automazioni e scenari → Progetti → ⋮ → Reimporta il progetto*).

**Agenti IA:** un agente di conversazione IA che può controllare Home Assistant (l'opzione *Assist*
della sua integrazione, per esempio OpenAI o Google Gemini) riceve tre strumenti da questa
integrazione: i giochi nuovi, in arrivo e in uscita, se un gioco è nel Game Pass, e l'aggiunta di un
gioco ai giochi seguiti. Può quindi rispondere a domande più libere come *Quali nuovi sparatutto posso
giocare in streaming?* Gli strumenti accompagnano ogni richiesta all'agente e la allungano un po';
l'opzione *Strumenti per gli agenti IA di Assist* li disattiva. L'agente integrato non li usa.
L'opzione riguarda solo questi tre strumenti: i giochi seguiti sono anche una lista di attività, e se
un agente li vede come tale lo decidi dove le entità vengono esposte ad Assist (*Impostazioni →
Assistenti vocali → Esponi*).

**Azioni** per script e automazioni, entrambe con una risposta:

```yaml
action: xbox_game_pass.get_games   # list: new, coming o leaving
data:
  list: leaving
  platform: all                    # oppure console, pc, ea_play, ubisoft
  limit: 5
response_variable: answer          # answer.total, answer.games: title, date, exit, game_pass, plan, cloud, watched …
```

```yaml
action: xbox_game_pass.search
data:
  title: Starfield
response_variable: answer          # answer.found, answer.status, answer.game_pass; altrimenti answer.matches
```

Un gioco con una versione console e una PC è un solo elemento in entrambe le risposte, con entrambe le
piattaforme. Con più voci configurate (regioni), `config_entry_id` ne sceglie una.

## Dati e privacy

L'integrazione legge solo dati pubblici del catalogo da `catalog.gamepass.com`; non invia dati
personali e non richiede alcun accesso. Immagini e trailer nella plancia vengono caricati dal tuo
browser direttamente dai server di immagini e video di Microsoft. Il lettore dei trailer ([hls.js](https://github.com/video-dev/hls.js))
è incluso nell'integrazione e viene caricato dal tuo Home Assistant, non da internet. Questi endpoint
non sono documentati da Microsoft e possono cambiare; quando succede, le entità mantengono i loro
ultimi dati e i log dicono cosa non ha funzionato. Con *Giochi seguiti: aggiungi i giochi installati*
attivo, l'elenco dei giochi installati arriva dall'integrazione Xbox di Home Assistant, che lo legge
con il tuo account Microsoft; questa integrazione lo confronta solo con i cataloghi e non lo invia da
nessuna parte.

Questo progetto non è affiliato a Microsoft né approvato da Microsoft. Xbox e Game Pass sono marchi di
Microsoft. I titoli e le immagini dei giochi appartengono ai rispettivi proprietari e sono mostrati
come li mostra lo Store.

## Supporto

Hai trovato un bug o hai un'idea? [Apri una issue](https://github.com/DarthSonic/ha-game-pass/issues)
e, per un bug, allega la diagnostica (*Impostazioni → Dispositivi e servizi → Xbox Game Pass → ⋮ →
Scarica la diagnostica*).

Se l'integrazione ti è utile, puoi sostenerne lo sviluppo tramite
[GitHub Sponsors](https://github.com/sponsors/DarthSonic) oppure, senza un account GitHub, su
[Ko-fi](https://ko-fi.com/darthsonic).

<!-- ha-marketplace:exclude-start -->
## Sviluppo

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-test.txt
.\run_tests.ps1
```

Su Linux esegui `pytest`. I test della plancia richiedono Node.js. I test girano su risposte del
catalogo registrate in `tests/fixtures`; `python -I scripts/capture_fixtures.py tests/fixtures` ne
registra di nuove. `sideload.ps1` copia l'integrazione e il blueprint su un Home Assistant via SSH,
per un test prima di una release. Questo README esiste in cinque lingue; una modifica va in tutte, e
`tests/test_readme.py` fallisce finché a una versione manca una sezione, un link, un'immagine, una
tabella o un blocco di codice delle altre.

## Licenza

[Apache License 2.0](LICENSE). L'integrazione include hls.js 1.7.5 (Apache License 2.0), vedi
[frontend/vendor](custom_components/xbox_game_pass/frontend/vendor/README.md).
<!-- ha-marketplace:exclude-end -->
