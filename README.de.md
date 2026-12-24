# Xbox Game Pass für Home Assistant

[English](https://github.com/DarthSonic/ha-game-pass/blob/main/README.md) · **Deutsch** · [Français](https://github.com/DarthSonic/ha-game-pass/blob/main/README.fr.md) · [Español](https://github.com/DarthSonic/ha-game-pass/blob/main/README.es.md) · [Italiano](https://github.com/DarthSonic/ha-game-pass/blob/main/README.it.md)

Erfahre, wann Spiele in dein Game-Pass-Abo kommen und wann sie es verlassen, auf der Konsole, auf dem
PC, in EA Play und in Ubisoft+ Classics, und bekomme eine Meldung auf den Geräten, die du wählst. Ein
fertiges Dashboard zeigt die neuen Spiele der letzten Wochen mit ihren Covern, was kommt, was geht,
Empfehlungen nach Genre und Wertung und, wenn du die Xbox-Integration von Home Assistant nutzt, deine
eigene Xbox.

<!-- ha-marketplace:exclude-start -->
[![Öffne deine Home-Assistant-Instanz und dieses Repository im Marketplace.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=DarthSonic&repository=ha-game-pass&category=integration)
<!-- ha-marketplace:exclude-end -->
[![Öffne deine Home-Assistant-Instanz und richte Xbox Game Pass ein.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=xbox_game_pass)
[![Öffne deine Home-Assistant-Instanz und importiere den Benachrichtigungs-Blueprint.](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FDarthSonic%2Fha-game-pass%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fxbox_game_pass%2Fgame_pass_news.yaml)

![Die Dashboard-Seite Kommt & geht: angekündigte Spiele mit Termin und Day-One-Markierung, die Merkliste und Spiele, die gehen, mit den verbleibenden Tagen, jedes mit dem Abo, das es braucht](https://raw.githubusercontent.com/DarthSonic/ha-game-pass/main/docs/images/dashboard.jpg)

> [!TIP]
> **Kostenlos und Open Source.** Wenn dir die Integration rechtzeitig sagt, was in den Game Pass kommt
> und was ihn verlässt, kannst du ihre Entwicklung unterstützen, auf GitHub oder, ohne Konto, auf Ko-fi:
>
> [![Auf GitHub sponsern](https://raw.githubusercontent.com/DarthSonic/ha-game-pass/main/docs/images/sponsor-github.svg)](https://github.com/sponsors/DarthSonic) [![Auf Ko-fi unterstützen](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/darthsonic)

- **Kein Konto, kein API-Schlüssel.** Die Integration liest den öffentlichen Game-Pass-Katalog, den
  xbox.com und die Xbox-Apps nutzen, für deine Store-Region und Sprache.
- **Für dein Abo.** Ultimate, PC Game Pass, Premium oder Essential: Sensoren, Kalender, Meldungen und
  Dashboard zeigen die Spiele des Abos, das du hast. Die Details eines Spiels nennen jedes Abo, in dem es ist.
- **Je Plattform und zusammen.** Konsole, PC, EA Play und Ubisoft+ Classics bekommen je ein Gerät; ein
  weiteres fasst sie ohne Doppelte zusammen.
- **Cloud-Filter.** Empfehlungen und Meldungen lassen sich auf Spiele beschränken, die du streamen kannst.
- **Meldungen überallhin.** Ein Blueprint schickt Neuigkeiten an Handys (mit Cover und Store-Link),
  Benachrichtigungs-Entitäten, Fernseher, Alexa und andere Benachrichtigungsaktionen, Sprachausgabe,
  eine dauerhafte Benachrichtigung oder deine eigenen Aktionen.
- **Dashboard inklusive.** Es steht gleich nach der Einrichtung in der Seitenleiste und passt auf
  Bildschirme vom Handy bis zum Fernseher. Ein Klick auf ein Spiel zeigt seine Screenshots, Trailer und
  Beschreibung. Du kannst auch ein eigenes anlegen, die Kontrolle übernehmen und alles ändern.
- **Suche.** Eine Seite des Dashboards durchsucht den Katalog nach Titel, Entwickler oder Publisher, mit
  Filtern für Plattform, Status, Abo, Genre, Geräte, Publisher, Entwickler, Jahr, Altersfreigabe,
  Wertung, Größe, Preis, Cloud, Day One und deine Merkliste, jeder mit mehreren Werten zugleich.
- **Frag Assist.** Ein zweiter Blueprint beantwortet *Was ist neu im Game Pass?*, *Was verlässt den
  Game Pass?* oder *Ist Starfield im Game Pass?* in fünf Sprachen, mit dem eingebauten Agenten von Home
  Assistant. KI-Agenten bekommen eigene Werkzeuge, und zwei Aktionen geben Skripten die Listen und eine
  Suche.
- **In fünf Sprachen.** Englisch, Deutsch, Französisch, Spanisch und Italienisch. Entitäten, Dashboard,
  Kalender und Merkliste folgen der Sprache deines Home Assistant; der Blueprint hat für die Meldungen
  eine eigene Einstellung. Korrekturen an den französischen, spanischen und italienischen Texten sind in
  einem [Issue](https://github.com/DarthSonic/ha-game-pass/issues) willkommen.
- **Merkliste.** Merke dir Spiele in ihren Details, oder lass die Integration die Game-Pass-Spiele
  übernehmen, die auf deiner Xbox installiert sind. Du hörst davon, wenn ein gemerktes Spiel ankommt
  (auf den Plattformen, die du wählst), wenn Microsoft ankündigt, dass es geht, und ein paar Tage, bevor
  es geht. Die Merkliste ist auch eine To-do-Liste.
- **Welches Abo ein Spiel braucht.** Die Listen und die Details markieren jedes Spiel mit dem kleinsten
  Abo, das es enthält, in der Farbe des Abos.
- **Besser mit der Xbox-Integration.** Richte auch die [Xbox-Integration](#empfohlen-die-xbox-integration)
  von Home Assistant ein, dann füllt sich die Merkliste mit den Spielen auf deiner Konsole, und das
  Dashboard bekommt eine Seite für deine eigene Xbox.

Benötigt Home Assistant 2026.11 oder neuer.

**Auch auf der PlayStation unterwegs?** [PlayStation Plus für Home Assistant](https://github.com/DarthSonic/ha-playstation-plus) macht dasselbe für die Spiele von PlayStation Plus.

**Ist das Xbox-Netzwerk gestört?** [Xbox Status für Home Assistant](https://github.com/DarthSonic/ha-xbox-status) zeigt den Status aller Xbox-Dienste und meldet Störungen.

<!-- ha-marketplace:exclude-start -->
## Installation

**Marketplace:** Nutze den ersten Knopf oben, oder öffne *Einstellungen → Marketplace* und füge
`https://github.com/DarthSonic/ha-game-pass` als eigenes Repository vom Typ *Integration* hinzu. Der
Marketplace bittet dich zuerst, ein GitHub-Konto zu verbinden. Installiere dann *Xbox Game Pass* und
starte Home Assistant neu. Sobald das Repository im Katalog des Marketplace steht, genügt es, danach zu
suchen.

**Von Hand:** Kopiere `custom_components/xbox_game_pass` in den Ordner `custom_components` deiner
Konfiguration und starte Home Assistant neu.
<!-- ha-marketplace:exclude-end -->

## Einrichtung

*Einstellungen → Geräte & Dienste → Integration hinzufügen → Xbox Game Pass.*

| Feld | Standard | Was es tut |
|---|---|---|
| Store-Region | das Land deines Home Assistant | Ländercode mit zwei Buchstaben wie `US`, `GB`, `DE`. Katalog, Preise und Termine hängen davon ab. |
| Sprache | die Sprache deines Home Assistant | Wie `en-US` oder `de-DE`. Titel, Genres und Store-Links nutzen sie. |
| Dein Abo | Game Pass Ultimate | Ultimate, PC Game Pass, Premium oder Essential. Siehe [Abos](#abos). |

Du kannst die Integration einmal je Region und Sprache hinzufügen.

### Empfohlen: die Xbox-Integration

Diese Integration funktioniert allein, aus dem öffentlichen Katalog. Die
[Xbox-Integration](https://www.home-assistant.io/integrations/xbox/), die Home Assistant mitbringt,
meldet sich bei deinem Xbox-Konto an und ergänzt, was nur dein Konto weiß. Sind beide eingerichtet:

- **Die Merkliste füllt sich selbst.** Die Game-Pass-Spiele, die auf deinen Konsolen installiert sind,
  kommen auf die [Merkliste](#installierte-spiele): Du hörst davon, wenn eines bald geht, ohne dass du
  es selbst merken musst.
- **Das Dashboard bekommt *Meine Xbox*:** Online-Status, was du gerade spielst, Gamerscore, Freunde,
  Spielzeit und den freien Speicher der Konsole, mit der Angabe, ob die neuen Spiele darauf passen.

[![Öffne deine Home-Assistant-Instanz und richte die Xbox-Integration ein.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=xbox)

Beide lassen sich in beliebiger Reihenfolge einrichten; diese Integration findet die Xbox-Integration
von selbst.

### Optionen

*Einstellungen → Geräte & Dienste → Xbox Game Pass → Konfigurieren.* Der erste Schritt fragt nach
deinem Abo, der zweite bietet die Plattformen dieses Abos und die übrigen Optionen an.

| Option | Standard | Was sie tut |
|---|---|---|
| Dein Abo | Game Pass Ultimate | Die Spiele welches Abos gezeigt und gemeldet werden. |
| Plattformen | alle Plattformen des Abos | Welche Kataloge gelesen werden. Jeder bekommt ein Gerät. Was du gewählt hast, bleibt angehakt; Plattformen, die ein neu gewähltes Abo dazubringt, werden ebenfalls angehakt. Einrichtungen von vor 0.3 behalten Konsole, PC und EA Play, bis du hier speicherst; bei Ultimate ist Ubisoft+ Classics angehakt. |
| Neue Spiele der letzten Wochen | 4 | Wie weit die Sensoren *Neue Spiele* zurückschauen. Microsoft führt etwa acht Wochen. |
| Erweiterungen und Season Passes mitzählen | aus | Die Listen „kürzlich hinzugefügt“ von Microsoft enthalten auch Erweiterungen. Standardmäßig bleiben sie draußen. |
| Prüfen alle | 6 h | Zeit zwischen zwei Prüfungen. Kurz nach einem bekannten Start- oder Endtermin läuft eine weitere Prüfung, so kommen Neuigkeiten an diesen Tagen höchstens Minuten zu spät. |
| Details des ganzen Katalogs laden | an | Nötig für Empfehlungen, die Genre-Liste und die [Suchseite](#suche) über den ganzen Katalog. Wird einmal am Tag im Hintergrund geladen; bei Premium und Essential immer, weil dort die Spiele gefunden werden, die gehen. |
| Werkzeuge für KI-Agenten in Assist | an | Lässt einen KI-Gesprächsagenten Game-Pass-Fragen beantworten und Spiele auf deine Merkliste setzen; siehe [Assist](#assist). Die Werkzeuge gehen bei jeder Anfrage an den Agenten mit und machen sie etwas länger. Ausgeschaltet fallen nur diese Werkzeuge weg: Ob ein Agent die Merkliste als To-do-Liste sieht, legt ihre Freigabe für Assist fest. |
| Dashboard in der Seitenleiste | an | Zeigt das fertige [Dashboard](#dashboard), außer du hast schon ein eigenes angelegt. Bei mehreren Einträgen bleibt es, solange einer davon die Option an hat. |

Änderst du Abo oder Plattformen, werden die Geräte der Plattformen entfernt, die nicht mehr gelesen
werden, mit ihren Entitäten (und allen Namen, die du ihnen gegeben hast). Die erste Prüfung nach einer
Änderung lernt nur die neuen Listen kennen und schickt deshalb keine Neuigkeiten.

### Abos

| Abo | Plattformen | Cloud Gaming |
|---|---|---|
| Game Pass Ultimate | Konsole, PC, EA Play, Ubisoft+ Classics | ja |
| PC Game Pass | PC, EA Play | nein |
| Game Pass Premium | Konsole, PC | ja |
| Game Pass Essential | Konsole, PC | ja |

Für Ultimate und PC Game Pass hat Microsoft eigene Listen für neue, angekündigte, auslaufende und
beliebte Spiele. Für Premium und Essential liest die Integration den eigenen Katalog des Abos sowie
neue und angekündigte Spiele; Spiele gehen, wenn Microsofts Liste der auslaufenden Spiele es sagt oder
wenn das eigene Enddatum des Abos naht, und die Liste der beliebten Spiele ist die von Ultimate,
eingegrenzt auf das Abo. Essential hat wenige angekündigte Spiele; oft ist seine Liste leer. Ubisoft+
Classics gibt es vollständig nur mit Ultimate; PC Game Pass und Premium enthalten einige seiner Spiele,
die in ihren PC- und Konsolenlisten erscheinen.

## Was du bekommst

Jedes Plattform-Gerät (*Game Pass Konsole*, *PC Game Pass*, *EA Play*, *Ubisoft+ Classics*, *Game Pass
gesamt*; bei Premium und Essential heißt das PC-Gerät *Game Pass PC*) hat:

| Entität | Zustand | Attribute |
|---|---|---|
| Neue Spiele | Zahl der Spiele, die im Zeitraum dazukamen | `games`, `window_weeks` |
| Demnächst | Zahl der angekündigten Spiele | `games` (mit `date`, `date_tba`, `day_one`) |
| Verlässt bald | Zahl der Spiele, die bald gehen | `games` (mit `exit`, `days_left`) |
| Nächster Neuzugang | Zeitpunkt des nächsten angekündigten Spiels | `title`, `image`, `url`, `days_left` |
| Nächster Abgang | Zeitpunkt, zu dem das nächste Spiel geht | `title`, `image`, `url`, `days_left` |
| Am beliebtesten (Konsole und PC) | Titel des beliebtesten Spiels | `games` |
| Katalogumfang | Zahl der Spiele im Katalog | |
| Wert der neuen Spiele | Summe der Store-Preise der neuen Spiele | |
| Termine (Kalender) | Neuzugänge und Abgänge als ganztägige Termine | |
| Neuigkeiten (Ereignis) | löst `added`, `announced`, `leaving`, `reminder` oder `watchlist` aus | `games`, `titles`, `count`, `platform`; bei Erinnerungen und der Merkliste `reminder_platform` (bei *Game Pass gesamt* `reminder_platforms`), bei der Merkliste `stage` |

Das Gerät *Game Pass gesamt* hat außerdem den Sensor *Empfehlungen* und seine Filter: *Genre-Filter*,
*Plattform-Filter* und, bei Abos mit Cloud Gaming, den Schalter *Nur Cloud-Spiele*. Die Empfehlungen
sind die besten passenden Spiele, höchstens 100, jedes mit einer gewichteten Wertung von mindestens
4,0. Die gewichtete Wertung zählt mit, wie viele Leute bewertet haben, damit fünf Sterne aus zwei
Bewertungen nicht vor 4,8 aus Millionen kommen: Die Wertung jedes Spiels wird zum Mittel des Katalogs
hingezogen, als hätten 100 weitere Leute es so bewertet. Spiele ohne Wertung sind keine Empfehlungen.
Ohne Genre stehen die 100 besten da; innerhalb eines Genres erreichen meist weniger 4,0. Der Zustand
des Sensors zählt sie, sein Attribut `games` enthält die ersten 20; das Dashboard blättert durch den
Rest. Die *Mindestwertung* von 0.3 ist weg: In einer Liste, die mit den besten beginnt, konnte sie nur
das Ende abschneiden.
Dazu hat es die [Merkliste](#merkliste):

| Entität | Was sie ist |
|---|---|
| Merkliste (To-do-Liste) | die gemerkten Spiele; abhaken, entfernen oder eines über seinen Titel hinzufügen |
| Gemerkte Spiele (Sensor) | Zahl der gemerkten Spiele, die nicht abgehakt sind; `games` (jedes mit `watch`: `coming`, `available`, `leaving` oder `gone`, `reminders`: die Plattformen mit einer Erinnerung bei Ankunft, `source`: `manual` oder `installed`, `completed` und `days_left`, solange es geht) und `plan`, dein Abo. Vor 0.4 hieß er *Erinnerungen*; seine Entity-ID bleibt. |
| Merkliste: letzte Erinnerung vor dem Abgang (Zahl) | Tage vor einem Abgang für den letzten Aufruf, 0 bis 14, standardmäßig 3; 0 schickt keinen |
| Merkliste: installierte Spiele übernehmen (Schalter) | nur mit einer Konsolen-Plattform; siehe [Installierte Spiele](#installierte-spiele) |

Jedes Spiel in einem Attribut `games` hat `id`, `title`, `image` (Cover, 300 px), `hero` (breites
Bild), `url` (Store-Seite), `date`, `genres`, `rating` (0–5), `rating_count`, `platforms`, `cloud` (mit
deinem Abo streambar), `tiers` (die Abos, die es enthalten), `size_gb`, `price`, `price_formatted`,
`release_date`, `ea_play`, `dlc`, `age_rating`, `xbox_title_id` und, in der gemeinsamen Ansicht,
`game_pass` (die Plattformen, auf denen es ist). Die Spielelisten werden nicht in die Datenbank des
Recorders geschrieben und lassen sie deshalb nicht wachsen.

### Was als „neu“ gilt

Ein Spiel ist neu, wenn Microsoft es für die Plattform als *kürzlich hinzugefügt* führt und sein
Game-Pass-Datum im Zeitraum liegt. Es zählt nur das Datum des Passes deines Abos für diese Plattform,
damit ein neueres Datum eines anderen Abos ein altes Spiel nicht neu aussehen lässt. Die einzige
Ausnahme, bei Ultimate und PC Game Pass, ist ein EA-Play-Spiel ohne eigenes Datum: Es kam mit EA Play
in den Game Pass und übernimmt das Datum von EA Play. Ein gelistetes Spiel ganz ohne Datum zählt als
neu und erscheint ohne Datum. Für EA Play und Ubisoft+ Classics, die keine Liste *kürzlich
hinzugefügt* haben, zählt ihr eigenes Datum. Die erste Prüfung nach der Einrichtung lernt nur die
Listen kennen; ab der zweiten Prüfung löst jede Änderung ein Ereignis *Neuigkeiten* aus. Eine Liste,
die sich nicht lesen lässt, behält ihren letzten Inhalt, damit ein kurzer Ausfall nie Spiele neu oder
verschwunden aussehen lässt.

## Benachrichtigungen

Importiere den Blueprint mit dem dritten Knopf oben, oder unter *Einstellungen → Automationen & Szenen →
Blueprints → Blueprint importieren* mit dieser Adresse:

```
https://github.com/DarthSonic/ha-game-pass/blob/main/blueprints/automation/xbox_game_pass/game_pass_news.yaml
```

Erstelle dann eine Automation daraus. Der Blueprint heißt *Xbox Game Pass – news notification*; seine
Einstellungen zeigt Home Assistant auf Englisch. Wähle die Entitäten *Neuigkeiten* der Plattformen, die
du willst (oder die von *Game Pass gesamt*, nicht beide, sonst wird ein Spiel auf Konsole und PC
doppelt gemeldet), die Arten von Neuigkeiten und beliebig viele Ziele:

- **Benachrichtigungs-Entitäten** (*Notify entities*): neuere Integrationen bieten sie an.
- **Geräte mit der Companion-App** (*Companion app devices*): mit Cover, Store-Link, Kanal und Gruppierung.
- **Benachrichtigungsaktionen nach Namen** (*Notify actions by name*): für Fernseher und andere Dienste,
  zum Beispiel `lg_webos_tv_living_room`.
- **Benachrichtigungsaktionen, die vorlesen** (*Notify actions that read aloud*): zum Beispiel
  `alexa_media_kitchen`, mit einem kurzen gesprochenen Text.
- **Sprachausgabe** (*Text-to-speech engine*): eine TTS-Engine und die Lautsprecher dafür.
- **Dauerhafte Benachrichtigung** in Home Assistant (*Persistent notification in Home Assistant*).
- **Deine eigenen Aktionen** (*Your own actions*), mit den Variablen `title`, `message`,
  `message_short`, `games`, `image`, `url`, `platform`, `event_type` und `stage`.

*Reminders for single games* (Erinnerungen an einzelne Spiele) und *Departures of watched games*
(Abgänge gemerkter Spiele) sind standardmäßig an; siehe [Merkliste](#merkliste). *Only games you can
stream* lässt Spiele weg, die installiert werden müssen (Meldungen der Merkliste gehen immer raus; PC
Game Pass hat kein Cloud Gaming). Unter *More options* kannst du Bedingungen hinzufügen (zum Beispiel
nur, wenn jemand zu Hause ist). *Language of the notification* legt die Sprache der Meldungen fest:
English, Deutsch, Français, Español oder Italiano.
Ein Blueprint, der vor 0.3 importiert wurde, funktioniert weiter; importiere ihn neu, um die
Cloud-Option und den Namen Ubisoft+ Classics im Titel zu bekommen. Ein Blueprint, der vor 0.5
importiert wurde, bietet nur Englisch und Deutsch an; importiere ihn für die anderen Sprachen neu.

Ohne den Blueprint reagierst du selbst auf die Ereignis-Entität:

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

Die Entity-IDs folgen der Sprache, die Home Assistant beim Einrichten der Integration hatte: In einer
deutschen Installation heißt diese Entität `event.game_pass_konsole_neuigkeiten`.

## Merkliste

Öffne ein Spiel im Dashboard und tippe auf *Merken*. Die Merkliste steht auf der Seite *Kommt & geht*
und, als To-do-Liste *Merkliste*, überall, wo Home Assistant To-do-Listen zeigt: Hake ein Spiel ab, wenn
du damit fertig bist (es bleibt auf der Liste und schickt nichts mehr), entferne es, oder füge ein Spiel
hinzu, indem du seinen Titel eintippst; es wird in den Katalogen deiner Plattformen gesucht. In den
anderen Listen markiert ein Lesezeichen 🔖 ein gemerktes Spiel, eine Glocke 🔔 eines mit einer
Erinnerung bei Ankunft.

Ein gemerktes Spiel schickt:

- **Wenn es ankommt,** für die Plattformen, die du unter *Erinnern, sobald es da ist* wählst (nur
  angekündigte Spiele): eine Meldung je Plattform, einmal, sobald das Spiel im Game Pass dieser
  Plattform ist (*Erinnerung: jetzt im Game Pass (Konsole)*). Wählst du eine Plattform, kommt das Spiel
  auf die Merkliste; nach der Meldung bleibt es dort.
- **Wenn Microsoft ankündigt, dass es geht:** *Merkliste: verlässt den Game Pass*, mit dem Datum.
- **Einen letzten Aufruf** kurz bevor es geht: *Merkliste: letzte Tage im Game Pass*, mit den
  verbleibenden Tagen. Wie viele Tage vorher, stellst du an der Zahl *Merkliste: letzte Erinnerung vor
  dem Abgang* des Geräts *Game Pass gesamt* ein (standardmäßig 3, 0 für keinen). Ein Abgang, der
  innerhalb dieser Tage angekündigt wird, bekommt nur den letzten Aufruf. Verschiebt Microsoft das
  Datum, hörst du wieder davon.

Ein Spiel, das du merkst, während das Dashboard seinen Abgang schon zeigt, bekommt keine Ankündigung,
nur den letzten Aufruf, und keinen, wenn du es innerhalb der letzten Tage merkst. Bei Spielen, die von
deiner Konsole übernommen werden, zählt ein schon bekannter Abgang als neu.

Die Meldungen gehen über den Benachrichtigungs-Blueprint raus, an dieselben Ziele wie die anderen
Neuigkeiten. Eine Automation, die auf die Entität *Neuigkeiten* einer Plattform und auf die von *Game
Pass gesamt* hört, schickt jede Meldung einmal; mit der Entität von *Game Pass gesamt* allein bekommt
ein Spiel, das Konsole und PC verlässt, eine Meldung für beide. Würde keine Automation sie schicken,
sagen es die Details des Spiels und bieten an, den Blueprint zu importieren. Ein gemerktes Spiel, das
auch in den allgemeinen Neuigkeiten steht (*Added to Game Pass*, *Leaving soon*), bekommt beide
Meldungen.

Ein Spiel ist angekommen, wenn Microsoft es für die Plattform als kürzlich hinzugefügt führt, oder in
ihrem Katalog, sobald sein Datum gekommen ist; ein früh gelistetes Spiel wartet auf sein Datum. Bei EA
Play entscheidet das Datum. Kurz nach einem bekannten Start- oder Endtermin läuft eine Prüfung, so
kommt eine Meldung an diesem Tag höchstens Minuten zu spät, und was geschah, während Home Assistant aus
war, wird bei der ersten Prüfung gemeldet. Die Merkliste gehört zur Home-Assistant-Installation, nicht
zu einer Person, und bleibt über Neustarts erhalten. Erinnerungen, die mit 0.2 oder 0.3 gesetzt wurden,
stehen nach dem Update auf der Merkliste.

### Installierte Spiele

Ist die [Xbox-Integration](https://www.home-assistant.io/integrations/xbox/) von Home Assistant
eingerichtet und eine Konsolen-Plattform gewählt, ist der Schalter *Merkliste: installierte Spiele
übernehmen* (am Gerät *Game Pass gesamt*, unter *Konfiguration*) von Anfang an an. Alle 15 Minuten fragt
die Integration die Xbox-Integration, welche Spiele auf deinen Konsolen installiert sind (das geht auch,
während eine Konsole aus ist), und setzt die, die in deinen Game-Pass-Katalogen für die Konsole sind
(Konsole, EA Play, Ubisoft+ Classics), auf die Merkliste: Spiele, die du jetzt spielen kannst, die bald
gehen oder die angekündigt sind (diese bekommen die Erinnerung bei Ankunft für die Konsole). Ein Spiel,
dessen Abgang beim Übernehmen schon angekündigt ist, bekommt seine Meldung sofort, da du es nicht im
Dashboard gesehen hast. Ein deinstalliertes Spiel verlässt die Liste wieder, außer du hast es selbst
gemerkt; ein Spiel, das du von der Liste nimmst, bleibt weg, solange es installiert ist. Antwortet eine
Konsole nicht, wird nichts entfernt. Schaltest du den Schalter aus, kommen die übernommenen Spiele von
der Liste, und er bleibt aus. Ohne die Xbox-Integration findet der Schalter keine Konsole und tut
nichts.

**Blueprint von vor Version 0.4:** Automationen daraus schicken keine Meldungen der Merkliste (von vor
0.2 auch keine Erinnerungen). Home Assistant zeigt dann eine Reparatur unter *Einstellungen →
Reparaturen*. Sie ersetzt die Blueprint-Datei durch die Fassung, die mit der Integration kommt, und
lädt die Automationen neu; ihre Einstellungen bleiben, und Erinnerungen und Meldungen der Merkliste
sind an. Du kannst den Blueprint auch selbst neu importieren (*Einstellungen → Automationen & Szenen →
Blueprints → ⋮ → Blueprint erneut importieren*).

Ohne den Blueprint reagierst du auf `event_type: [reminder, watchlist]`. `reminder_platform` nennt die
Plattform; an der Entität von *Game Pass gesamt* listet `reminder_platforms` sie auf, und
`platform_entities` ordnet jeder die Neuigkeiten-Entität ihrer Plattform zu. Bei der Merkliste ist
`stage` `announced` oder `final` (der letzte Aufruf).

## Dashboard

*Xbox Game Pass* erscheint in der Seitenleiste, sobald die Integration eingerichtet ist. Hast du schon
selbst ein Game-Pass-Dashboard angelegt, bleibt deines, wie es ist, und es kommt kein zweites dazu. Das
Dashboard findet die Entitäten von selbst und hat fünf Seiten:

- **Neu:** die neuen Spiele je Plattform mit Cover, Datum, Genres, Wertung und Cloud. Eine Plattform
  ohne neue Spiele kommt zuletzt.
- **Kommt & geht:** angekündigte Spiele (mit *Day One*), deine [Merkliste](#merkliste) und Spiele, die
  bald gehen, mit den verbleibenden Tagen, in drei gleich breiten Spalten. Die Kalender-Entitäten
  *Termine* bleiben für eine Kalenderkarte oder den Kalender von Home Assistant.
- **Entdecken:** eine Leiste über die ganze Breite mit Genre-, Plattform- und Cloud-Filter, darunter die
  Empfehlungen, die sie auswählen, ebenso breit und in Spalten, 20 je Seite mit Knöpfen oben und unten
  rechts, um durch alle passenden zu blättern. Darunter die beliebtesten Spiele auf Konsole und auf PC
  und die Katalogstatistik, in drei gleich breiten Spalten.
- **Meine Xbox** (nur mit der Xbox-Integration von Home Assistant): Online-Status, was du gerade
  spielst, Gamerscore, Freunde, Spielzeit der letzten Woche, die Konsole, freier Speicher und ob die
  neuen Spiele darauf passen.
- **Suche:** der ganze Katalog mit Text und Filtern, siehe [Suche](#suche). Ohne die Xbox-Integration
  ist sie die vierte Seite.

Steht im Dashboard *Timeout waiting for strategy element*, war die Seite beim Einrichten schon offen, oder sie
wurde geladen, während Home Assistant noch startete. Lade sie einmal neu; die App schließt und öffnest du neu.

**Klick auf ein Spiel** (sein Cover oder seinen Titel), und seine Details öffnen sich: ein Karussell
aus Screenshots und Trailern (mit Ton, in aktuellen Browsern und den Companion-Apps), die volle
Beschreibung, Genres, Wertung, Plattformen, die Abos, die das Spiel enthalten, Größe, Altersfreigabe und
Store-Preis, ein Link zur Store-Seite und die Knöpfe *Merken* und *Erinnern, sobald es da ist*. Die
Details werden geholt, wenn du ein Spiel öffnest, und einen Tag lang behalten, damit sie die Datenbank
nicht füllen. Wische, nutze die Pfeile oder die Pfeiltasten, um durch die Bilder zu gehen; *Schließen*,
Esc oder ein Klick daneben schließt sie. Auf Handys füllen die Details den Bildschirm.

Die Listen und die Details markieren jedes Spiel mit dem kleinsten Abo, das es enthält: *ab Essential*,
*ab Premium*, *ab PC Game Pass*, *Ultimate / PC Game Pass* (auf der Konsole mit Ultimate, auf dem PC mit
PC Game Pass) oder *nur Ultimate*. Bei Essential lassen die Listen die Markierung weg, da alle ihre
Spiele darin sind. Die Markierungen haben die Farben der Abos auf xbox.com, Cloud-Spiele bekommen eine
himmelblaue Markierung *Cloud*, und die Wertung erscheint als Sterne. In den Listen haben Wertung und
Plattformen eine eigene Zeile unter Datum und Genres, und die Markierungen noch eine; in den Details
sind auch Genres, Abos und Plattformen Markierungen. Konsole, PC und Cloud tragen ihr Symbol. PC Game
Pass zählt nur bei Spielen, die auf dem PC laufen: Microsoft gibt seinen Pass auch einigen Spielen, die
der Store nur für Konsolen führt. Ein Trailer startet mit einem Tipp auf seinen Abspielknopf und lädt
erst dann.

Ein Design kann die Farben mit diesen Variablen ändern: `xgp-essential-color`, `xgp-premium-color`,
`xgp-pc-game-pass-color`, `xgp-ultimate-color`, `xgp-cloud-color` und `xgp-star-color`. In den Listen
sind die Markierungen etwas dunkler als in den Details, damit sie zurücktreten; `xgp-tag-brightness`
legt fest, wie sehr (Standard `0.8`, `1` für volle Farbe).

![Die Details eines Spiels: Trailer und Screenshots, der Knopf Merken und Erinnerungen bei Ankunft je Plattform, Wertung, Plattformen, Abos, Entwickler, Größe, Altersfreigabe und Beschreibung](https://raw.githubusercontent.com/DarthSonic/ha-game-pass/main/docs/images/details.jpg)

![Auf einem Handy: die Liste der neuen Spiele und die Details eines Spiels über den ganzen Bildschirm](https://raw.githubusercontent.com/DarthSonic/ha-game-pass/main/docs/images/phone.jpg)

Die Bilder zeigen die englische Oberfläche. Die Seiten nutzen den Ansichtstyp *Abschnitte*, deshalb
folgen die Spalten dem Bildschirm: eine auf einem Handy, zwei auf einem Tablet im Hochformat, mehr auf
Monitoren und Fernsehern.

Das Dashboard in der Seitenleiste lässt sich nicht bearbeiten. Für ein eigenes schalte in den Optionen
*Dashboard in der Seitenleiste* aus und wähle dann *Einstellungen → Dashboards → Dashboard hinzufügen →
Xbox Game Pass* (unter *Community-Dashboards*). Um es zu ändern, öffne es, *⋮ → Dashboard bearbeiten →
Kontrolle übernehmen*. Alles außer den Spielelisten sind Karten, die Home Assistant mitbringt.

In YAML lautet das Dashboard:

```yaml
strategy:
  type: custom:xbox-game-pass
  # entry_id: <id>     welcher Eintrag, wenn du mehrere Regionen eingerichtet hast
  # my_xbox: false     ohne die Seite Meine Xbox
  # max_columns: 4     höchstens so viele Spalten auf breiten Bildschirmen (Kommt & geht und Entdecken: höchstens drei)
  # layout: grid       Spielelisten als Cover-Raster statt als Listen
  # sponsor: false     ohne die Fußzeile mit den Links zur Unterstützung des Projekts
  # search: false      ohne die Seite Suche
```

Unten am Bildschirmrand hat jede Seite eine schmale, halbtransparente Fußzeile mit zwei kleinen Links
zur Unterstützung des Projekts, auf GitHub Sponsors und auf Ko-fi. Die Knöpfe zeichnet das Dashboard
selbst, es lädt also nichts von anderen Seiten. Das *x* blendet die Fußzeile für 30 Tage aus,
`sponsor: false` lässt sie ganz weg.

Mit `layout: grid` werden die Listen zu Cover-Rastern, hier die Seite *Entdecken*:

![Die Seite Entdecken als Cover-Raster: die Empfehlungen über die ganze Breite, 20 je Seite mit Knöpfen zum Blättern, darunter die beliebtesten Spiele auf Konsole und auf PC](https://raw.githubusercontent.com/DarthSonic/ha-game-pass/main/docs/images/grid.jpg)

### Karte für Spielelisten

Die Integration bringt die Karte mit, die ihr Dashboard für die Spielelisten nutzt. Du kannst sie zu
jedem Dashboard hinzufügen (*Karte hinzufügen → Xbox Game Pass games*):

```yaml
type: custom:xbox-game-pass-games
entity: sensor.game_pass_console_new_games   # jeder Sensor dieser Integration mit "games"
layout: list            # oder grid: ein Raster aus Covern
limit: 10               # optional: höchstens so viele Spiele
page_size: 20           # optional: so viele je Seite, mit Knöpfen, um durch den Rest zu blättern
show_platforms: true    # optional: auf welchen Game-Pass-Plattformen jedes Spiel ist
title: New on console   # optional
```

Die Karte erkennt am Sensor, welche Art Liste sie zeigt (neu, kommt, geht, beliebt, Empfehlungen oder
`reminders` für die Merkliste); `kind:` legt sie von Hand fest. Eine Karte, die mindestens 640 px breit
ist, setzt die Liste in Spalten, so viele, wie passen. Mit `page_size` zeigt die Karte so viele Spiele
auf einmal und blättert durch den Rest; bei den Empfehlungen fragt sie Home Assistant nach jeder
weiteren Seite, für die Filter, wie sie gerade stehen.

### Suche

Die Seite *Suche* findet Spiele in den Katalogen deiner Plattformen: nach Wörtern aus Titel, Entwickler
oder Publisher und mit Filtern. Titel, die der Text sind oder mit ihm beginnen, kommen zuerst, dann die
mit allen Wörtern im Titel, dann die übrigen; innerhalb davon ordnet die Seite nach Titel, Wertung,
neueste im Game Pass oder Erscheinungsdatum, wie du wählst.

![Die Seite Suche: ein Suchfeld und die Sortierung, die gewählten Filter Shooter und Cloud als Chips, die Filter mit der Zahl der Spiele, die jeder Wert zeigen würde, und die passenden Spiele, nach Wertung sortiert](https://raw.githubusercontent.com/DarthSonic/ha-game-pass/main/docs/images/search.jpg)

| Filter | Werte |
|---|---|
| Plattform | Konsole, PC, EA Play, Ubisoft+ Classics (die Plattformen, die du gewählt hast) |
| Status | jetzt spielbar, neu, verlässt bald, kommt demnächst |
| Abo | das kleinste Abo, das das Spiel enthält, wie in den Markierungen |
| Genre, Publisher, Entwickler | wie der Store sie nennt |
| Spielbar auf | Xbox Series X\|S, Xbox One, PC, Handhelds |
| Erscheinungsjahr, Altersfreigabe | wie der Store sie angibt |
| Wertung | 4,5 bis 5, 4 bis 4,5, 3 bis 4, unter 3, ohne Wertung |
| Größe | unter 10 GB, 10 bis 50 GB, 50 bis 100 GB, 100 GB und mehr |
| Store-Preis | kostenlos und bis zu vier Bereiche mit runden Grenzen aus den Preisen des Katalogs, in deiner Währung |
| Merkmale | Cloud, Day One, auf deiner Merkliste |

Jeder Filter nimmt mehrere Werte: Ein Spiel erscheint, wenn es einen davon hat. Filter grenzen sich
gegenseitig ein, und die Merkmale müssen alle passen. Jeder Wert sagt, wie viele Spiele er mit den
anderen Filtern, wie sie stehen, zeigen würde. Publisher und Entwickler sind nach ihrer Zahl an
Spielen geordnet, und Namen, die der Store auf mehrere Arten schreibt, die sich nur in Groß- und
Kleinschreibung oder Leerzeichen unterscheiden („Ubisoft“, „UBISOFT“), zählen als einer; andere
Varianten („Ubisoft Entertainment“) bleiben getrennt. Ein Filter mit mehr als zwölf Werten zeigt die
ersten zwölf, einen Knopf für den Rest und ein Feld, um die Liste einzugrenzen. Die gewählten Werte
stehen über den Ergebnissen, jeder mit einem Knopf, um ihn zu entfernen. Mit einer gewählten Plattform
gelten Status, Termine und Abo auf dieser Plattform.

Auf breiten Bildschirmen stehen die Filter neben den Spielen; auf Handys und Tablets öffnet der Knopf
*Filter* sie über den Spielen. Die Seite zeigt 20 Spiele auf einmal. Ein Produkt mit einer eigenen
PC-Fassung hat eine eigene Zeile, wie in den anderen Listen. Was du gesucht hast, behält der Browser, so
hat jedes Gerät seine eigene Suche. Ohne die Option *Details des ganzen Katalogs laden* werden nur die
Spiele der Listen (neu, kommt, geht, beliebt) gefunden; die Seite sagt es dann.

Die Suche ist eine Karte, die du auch zu anderen Dashboards hinzufügen kannst (*Karte hinzufügen → Xbox
Game Pass search*):

```yaml
type: custom:xbox-game-pass-search
entity: sensor.game_pass_overall_recommendations   # ein beliebiger Sensor des Eintrags, der durchsucht wird
layout: list            # oder grid: ein Raster aus Covern
title: Search           # optional
```

**Spielzeit:** Ein Helfer *Verlaufsstatistik* auf dem Sensor *Im Spiel* der Xbox-Integration zählt deine
Stunden pro Tag oder Woche (*Einstellungen → Geräte & Dienste → Helfer → Helfer erstellen →
Verlaufsstatistik*).

## Assist

**Blueprint:** Importiere *Xbox Game Pass – Assist* und erstelle eine Automation daraus:

[![Öffne deine Home-Assistant-Instanz und importiere den Assist-Blueprint.](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FDarthSonic%2Fha-game-pass%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fxbox_game_pass%2Fgame_pass_assist.yaml)

```
https://github.com/DarthSonic/ha-game-pass/blob/main/blueprints/automation/xbox_game_pass/game_pass_assist.yaml
```

Wähle unter *Platform* die Plattform, um die es in den Fragen geht (standardmäßig alle deine), und unter
*Games named in an answer*, wie viele Titel eine Antwort nennt. Frag dann Assist, gesprochen oder
getippt:

| Frage | English | Deutsch |
|---|---|---|
| Neu | *What's new on Game Pass?* | *Was ist neu im Game Pass?* |
| Kommt | *What's coming to Game Pass?* | *Was kommt in den Game Pass?* |
| Geht | *What's leaving Game Pass?* | *Was verlässt den Game Pass?* |
| Ein Spiel | *Is Starfield on Game Pass?* | *Ist Starfield im Game Pass?* |

Auf Deutsch versteht Assist auch *Gibt es Starfield im Game Pass?*, *Gibt es was Neues im Game Pass?*
oder *Kommt was Neues in den Game Pass?*. Französisch, Spanisch und Italienisch gehen ebenso, zum
Beispiel *Quoi de neuf dans le Game Pass ?*, *¿Qué llega a Game Pass?* oder *Cosa lascia il Game
Pass?*; die Antwort kommt in der Sprache deines Assist. Zu einem Spiel sagt Assist, ob es im Game Pass
ist und auf welchen Plattformen, oder wann es kommt oder geht; zu einem Titel, den es nicht kennt,
nennt es ähnliche. Der Blueprint funktioniert mit dem eingebauten Gesprächsagenten von Home Assistant,
der auf deiner eigenen Hardware läuft, und auch dann, wenn ein KI-Agent alles andere übernimmt, da
Sätze wie diese zuerst beantwortet werden. Eine neue Fassung des Blueprints kommt mit einem erneuten
Import (*Einstellungen → Automationen & Szenen → Blueprints → ⋮ → Blueprint erneut importieren*).

**KI-Agenten:** Ein KI-Gesprächsagent, der Home Assistant steuern darf (die Option *Assist* seiner
Integration, zum Beispiel OpenAI oder Google Gemini), bekommt drei Werkzeuge von dieser Integration:
die neuen, kommenden und auslaufenden Spiele, ob ein Spiel im Game Pass ist, und ein Spiel auf die
Merkliste setzen. Er kann dann freiere Fragen beantworten, etwa *Welche neuen Shooter kann ich
streamen?* Die Werkzeuge gehen bei jeder Anfrage an den Agenten mit und machen sie etwas länger; die
Option *Werkzeuge für KI-Agenten in Assist* schaltet sie ab. Der eingebaute Agent nutzt sie nicht. Die
Option betrifft nur diese drei Werkzeuge: Die Merkliste ist auch eine To-do-Liste, und ob ein Agent sie
als solche sieht, legst du dort fest, wo Entitäten für Assist freigegeben werden (*Einstellungen →
Sprachassistenten → Verfügbarkeit*).

**Aktionen** für Skripte und Automationen, beide mit einer Antwort:

```yaml
action: xbox_game_pass.get_games   # list: new, coming oder leaving
data:
  list: leaving
  platform: all                    # oder console, pc, ea_play, ubisoft
  limit: 5
response_variable: answer          # answer.total, answer.games: title, date, exit, game_pass, plan, cloud, watched …
```

```yaml
action: xbox_game_pass.search
data:
  title: Starfield
response_variable: answer          # answer.found, answer.status, answer.game_pass; sonst answer.matches
```

Ein Spiel mit einer Konsolen- und einer PC-Fassung ist in beiden Antworten ein Eintrag, mit beiden
Plattformen. Bei mehreren Einträgen (Regionen) wählt `config_entry_id` einen aus.

## Daten und Datenschutz

Die Integration liest nur öffentliche Katalogdaten von `catalog.gamepass.com`; sie sendet keine
persönlichen Daten und braucht keine Anmeldung. Bilder und Trailer im Dashboard lädt dein Browser
direkt von Microsofts Bild- und Videoservern. Der Trailer-Player ([hls.js](https://github.com/video-dev/hls.js))
kommt mit der Integration und lädt von deinem Home Assistant, nicht aus dem Internet. Diese Endpunkte
sind von Microsoft nicht dokumentiert und können sich ändern; tun sie es, behalten die Entitäten ihre
letzten Daten, und die Logs sagen, was fehlschlug. Ist *Merkliste: installierte Spiele übernehmen*
an, kommt die Liste der installierten Spiele von der Xbox-Integration von Home Assistant, die sie mit
deinem Microsoft-Konto liest; diese Integration vergleicht sie nur mit den Katalogen und schickt sie
nirgendwohin.

Dieses Projekt steht in keiner Verbindung zu Microsoft und wird nicht von Microsoft unterstützt. Xbox
und Game Pass sind Marken von Microsoft. Spieletitel und Bilder gehören ihren Eigentümern und werden so
gezeigt, wie der Store sie zeigt.

## Hilfe und Unterstützung

Einen Fehler gefunden oder eine Idee? [Öffne ein Issue](https://github.com/DarthSonic/ha-game-pass/issues)
und hänge bei einem Fehler die Diagnosedaten an (*Einstellungen → Geräte & Dienste → Xbox Game Pass → ⋮
→ Diagnosedaten herunterladen*). Issues auf Deutsch sind willkommen.

Wenn dir die Integration nützt, kannst du ihre Entwicklung über
[GitHub Sponsors](https://github.com/sponsors/DarthSonic) oder, ohne GitHub-Konto, auf
[Ko-fi](https://ko-fi.com/darthsonic) unterstützen.

<!-- ha-marketplace:exclude-start -->
## Entwicklung

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-test.txt
.\run_tests.ps1
```

Unter Linux führst du `pytest` aus. Die Dashboard-Tests brauchen Node.js. Die Tests laufen gegen
aufgezeichnete Antworten des Katalogs in `tests/fixtures`;
`python -I scripts/capture_fixtures.py tests/fixtures` zeichnet neue auf. `sideload.ps1` kopiert die
Integration und den Blueprint per SSH auf einen Home Assistant, für einen Test vor einem Release. Diese
README gibt es in fünf Sprachen; eine Änderung kommt in alle, und `tests/test_readme.py` schlägt fehl,
solange einer Fassung ein Abschnitt, ein Link, ein Bild, eine Tabelle oder ein Codeblock der anderen
fehlt.

## Lizenz

[Apache License 2.0](LICENSE). Die Integration enthält hls.js 1.7.5 (Apache License 2.0), siehe
[frontend/vendor](custom_components/xbox_game_pass/frontend/vendor/README.md).
<!-- ha-marketplace:exclude-end -->
