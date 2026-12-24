# Xbox Game Pass pour Home Assistant

[English](https://github.com/DarthSonic/ha-game-pass/blob/main/README.md) · [Deutsch](https://github.com/DarthSonic/ha-game-pass/blob/main/README.de.md) · **Français** · [Español](https://github.com/DarthSonic/ha-game-pass/blob/main/README.es.md) · [Italiano](https://github.com/DarthSonic/ha-game-pass/blob/main/README.it.md)

Sachez quand des jeux arrivent dans votre abonnement Game Pass ou le quittent, sur console, sur PC,
dans EA Play et dans Ubisoft+ Classics, et recevez une notification sur les appareils de votre choix.
Un tableau de bord prêt à l'emploi montre les nouveaux jeux des dernières semaines avec leurs
jaquettes, ce qui arrive, ce qui part, des recommandations par genre et par note et, si vous utilisez
l'intégration Xbox de Home Assistant, votre propre Xbox.

<!-- ha-marketplace:exclude-start -->
[![Ouvrez votre instance Home Assistant et ouvrez ce dépôt dans le Marketplace.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=DarthSonic&repository=ha-game-pass&category=integration)
<!-- ha-marketplace:exclude-end -->
[![Ouvrez votre instance Home Assistant et commencez à configurer Xbox Game Pass.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=xbox_game_pass)
[![Ouvrez votre instance Home Assistant et importez le blueprint de notification.](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FDarthSonic%2Fha-game-pass%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fxbox_game_pass%2Fgame_pass_news.yaml)

![La vue Arrivées et départs du tableau de bord : les jeux qui arrivent dans le Game Pass avec leur date et la mention Day One, la liste de suivi et les jeux qui partent avec les jours restants, chacun marqué de l'abonnement qu'il nécessite](https://raw.githubusercontent.com/DarthSonic/ha-game-pass/main/docs/images/dashboard.jpg)

> [!TIP]
> **Gratuit et open source.** Si l'intégration vous dit à temps ce qui arrive dans le Game Pass et ce
> qui le quitte, vous pouvez soutenir son développement, sur GitHub ou, sans compte, sur Ko-fi :
>
> [![Me soutenir sur GitHub](https://raw.githubusercontent.com/DarthSonic/ha-game-pass/main/docs/images/sponsor-github.svg)](https://github.com/sponsors/DarthSonic) [![Me soutenir sur Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/darthsonic)

- **Aucun compte, aucune clé d'API.** L'intégration lit le catalogue public du Game Pass qu'utilisent
  xbox.com et les applications Xbox, pour votre région du Store et votre langue.
- **Pour votre abonnement.** Ultimate, PC Game Pass, Premium ou Essential : les capteurs, le
  calendrier, les notifications et le tableau de bord montrent les jeux de l'abonnement que vous avez.
  Les détails d'un jeu citent chaque abonnement qui le contient.
- **Par plateforme et ensemble.** Console, PC, EA Play et Ubisoft+ Classics ont chacun un appareil ;
  un autre les réunit sans doublons.
- **Filtre cloud.** Les recommandations et les notifications peuvent se limiter aux jeux jouables en
  streaming.
- **Des notifications partout.** Un blueprint envoie les nouveautés vers des téléphones (avec jaquette
  et lien vers le Store), des entités de notification, des téléviseurs, Alexa et d'autres actions de
  notification, la synthèse vocale, une notification persistante ou vos propres actions.
- **Tableau de bord inclus.** Il est dans la barre latérale dès la configuration et s'adapte aux
  écrans, du téléphone au téléviseur. Un clic sur un jeu affiche ses captures d'écran, sa
  bande-annonce et sa description. Vous pouvez aussi ajouter le vôtre, en prendre le contrôle et tout
  modifier.
- **Recherche.** Une vue du tableau de bord cherche dans le catalogue par titre, développeur ou
  éditeur, avec des filtres par plateforme, statut, abonnement, genre, appareils, éditeur, développeur,
  année, classification, note, taille, prix, cloud, Day One et votre liste de suivi, chacun avec
  plusieurs valeurs à la fois.
- **Demandez à Assist.** Un second blueprint répond à *Quoi de neuf dans le Game Pass ?*, *Qu'est-ce
  qui quitte le Game Pass ?* ou *Est-ce que Starfield est dans le Game Pass ?* en cinq langues, avec
  l'agent intégré de Home Assistant. Les agents IA ont leurs propres outils, et deux actions donnent
  aux scripts les listes et une recherche.
- **En cinq langues.** Anglais, allemand, français, espagnol et italien. Les entités, le tableau de
  bord, le calendrier et la liste de suivi suivent la langue de votre Home Assistant ; le blueprint a
  son propre réglage pour les notifications. Les corrections des textes français, espagnols et
  italiens, cette page comprise, sont les bienvenues dans une
  [issue](https://github.com/DarthSonic/ha-game-pass/issues).
- **Liste de suivi.** Suivez des jeux depuis leurs détails, ou laissez l'intégration ajouter les jeux
  du Game Pass installés sur votre Xbox. Vous êtes averti quand un jeu suivi arrive (sur les
  plateformes que vous choisissez), quand Microsoft annonce son départ, et quelques jours avant qu'il
  parte. La liste de suivi est aussi une liste de tâches.
- **L'abonnement qu'il faut pour un jeu.** Les listes et les détails marquent chaque jeu du plus petit
  abonnement qui le contient, dans la couleur de cet abonnement.
- **Mieux avec l'intégration Xbox.** Configurez aussi l'[intégration Xbox](#intégration-xbox-recommandée)
  de Home Assistant : la liste de suivi se remplit alors avec les jeux de votre console, et le tableau
  de bord gagne une vue de votre propre Xbox.

Nécessite Home Assistant 2026.11 ou plus récent.

**Vous jouez aussi sur PlayStation ?** [PlayStation Plus pour Home Assistant](https://github.com/DarthSonic/ha-playstation-plus) fait la même chose pour les jeux du PlayStation Plus.

**Le réseau Xbox est en panne ?** [Xbox Status pour Home Assistant](https://github.com/DarthSonic/ha-xbox-status) affiche l'état de tous les services Xbox et signale les pannes.

<!-- ha-marketplace:exclude-start -->
## Installation

**Marketplace :** utilisez le premier bouton ci-dessus, ou ouvrez *Paramètres → Marketplace* et
ajoutez `https://github.com/DarthSonic/ha-game-pass` comme dépôt personnalisé de type *Intégration*.
Le Marketplace vous demande d'abord de connecter un compte GitHub. Installez ensuite *Xbox Game Pass*
et redémarrez Home Assistant. Une fois le dépôt dans le catalogue du Marketplace, il suffit de le
rechercher.

**À la main :** copiez `custom_components/xbox_game_pass` dans le dossier `custom_components` de votre
configuration et redémarrez Home Assistant.
<!-- ha-marketplace:exclude-end -->

## Configuration

*Paramètres → Appareils et services → Ajouter une intégration → Xbox Game Pass.*

| Champ | Par défaut | Rôle |
|---|---|---|
| Région du Store | le pays de votre Home Assistant | Code à deux lettres comme `US`, `GB`, `DE`. Le catalogue, les prix et les dates en dépendent. |
| Langue | la langue de votre Home Assistant | Comme `en-US` ou `de-DE`. Les titres, les genres et les liens vers le Store l'utilisent. |
| Votre abonnement | Game Pass Ultimate | Ultimate, PC Game Pass, Premium ou Essential. Voir [Abonnements](#abonnements). |

Vous pouvez ajouter l'intégration une fois par région et par langue.

### Intégration Xbox recommandée

Cette intégration fonctionne seule, à partir du catalogue public.
L'[intégration Xbox](https://www.home-assistant.io/integrations/xbox/) fournie avec Home Assistant se
connecte à votre compte Xbox et ajoute ce que seul votre compte connaît. Avec les deux configurées :

- **La liste de suivi se remplit toute seule.** Les jeux du Game Pass installés sur vos consoles vont
  sur la [liste de suivi](#jeux-installés) : vous êtes averti quand l'un d'eux va bientôt partir, sans
  avoir à le suivre vous-même.
- **Le tableau de bord gagne *Ma Xbox* :** statut en ligne, jeu en cours, gamerscore, amis, temps de
  jeu, et l'espace libre de la console, avec l'indication si les nouveaux jeux y tiennent.

[![Ouvrez votre instance Home Assistant et commencez à configurer l'intégration Xbox.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=xbox)

Les deux peuvent être configurées dans n'importe quel ordre ; cette intégration trouve l'intégration
Xbox d'elle-même.

### Options

*Paramètres → Appareils et services → Xbox Game Pass → Configurer.* La première étape demande votre
abonnement, la seconde propose les plateformes de cet abonnement et les autres options.

| Option | Par défaut | Rôle |
|---|---|---|
| Votre abonnement | Game Pass Ultimate | L'abonnement dont les jeux sont affichés et signalés. |
| Plateformes | toutes les plateformes de l'abonnement | Les catalogues lus. Chacun a son appareil. Ce que vous avez choisi reste coché ; les plateformes qu'ajoute un abonnement nouvellement choisi sont cochées aussi. Les configurations antérieures à 0.3 gardent console, PC et EA Play jusqu'à ce que vous enregistriez ici ; avec Ultimate, Ubisoft+ Classics est coché. |
| Nouveaux jeux des dernières semaines | 4 | Jusqu'où remontent les capteurs *Nouveaux jeux*. Microsoft liste environ huit semaines. |
| Inclure les extensions et les season pass | désactivé | Les listes « récemment ajoutés » de Microsoft contiennent aussi des extensions. Elles sont exclues par défaut. |
| Vérifier toutes les | 6 h | Temps entre deux vérifications. Une vérification de plus a lieu peu après une heure d'arrivée ou de départ connue, si bien que les nouveautés n'ont jamais plus de quelques minutes de retard ces jours-là. |
| Charger les détails de tout le catalogue | activé | Nécessaire pour les recommandations, la liste des genres et la [vue Recherche](#recherche) sur tout le catalogue. Chargé une fois par jour en arrière-plan ; avec Premium et Essential toujours, car c'est là que se trouvent leurs jeux sur le départ. |
| Outils pour les agents IA d'Assist | activé | Permet à un agent de conversation IA de répondre aux questions sur le Game Pass et d'ajouter des jeux à votre liste de suivi ; voir [Assist](#assist). Les outils accompagnent chaque requête à l'agent et l'allongent un peu. Désactivée, l'option ne retire que ces outils : c'est l'exposition de la liste de suivi à Assist qui décide si un agent la voit comme liste de tâches. |
| Tableau de bord dans la barre latérale | activé | Affiche le [tableau de bord](#tableau-de-bord) prêt à l'emploi, sauf si vous en avez déjà ajouté un. Avec plusieurs entrées, il reste tant que l'option est activée dans l'une d'elles. |

Changer l'abonnement ou les plateformes supprime les appareils des plateformes qui ne sont plus lues,
avec leurs entités (et les noms que vous leur avez donnés). La première vérification après un
changement ne fait qu'apprendre les nouvelles listes ; elle n'envoie donc aucune nouveauté.

### Abonnements

| Abonnement | Plateformes | Cloud gaming |
|---|---|---|
| Game Pass Ultimate | console, PC, EA Play, Ubisoft+ Classics | oui |
| PC Game Pass | PC, EA Play | non |
| Game Pass Premium | console, PC | oui |
| Game Pass Essential | console, PC | oui |

Pour Ultimate et PC Game Pass, Microsoft a ses propres listes de jeux nouveaux, annoncés, sur le départ
et populaires. Pour Premium et Essential, l'intégration lit le catalogue propre de l'abonnement ainsi
que les jeux nouveaux et annoncés ; les jeux partent quand la liste des départs de Microsoft l'indique
ou quand la date de départ propre à l'abonnement approche, et la liste des jeux populaires est celle
d'Ultimate, restreinte à l'abonnement. Essential a peu de jeux annoncés ; sa liste est souvent vide.
Ubisoft+ Classics n'est complet qu'avec Ultimate ; PC Game Pass et Premium contiennent certains de ses
jeux, qui apparaissent dans leurs listes PC et console.

## Ce que vous obtenez

Chaque appareil de plateforme (*Game Pass Console*, *PC Game Pass*, *EA Play*, *Ubisoft+ Classics*,
*Game Pass Global* ; avec Premium et Essential, l'appareil PC s'appelle *Game Pass PC*) a :

| Entité | État | Attributs |
|---|---|---|
| Nouveaux jeux | nombre de jeux ajoutés dans la période | `games`, `window_weeks` |
| Bientôt disponibles | nombre de jeux annoncés | `games` (avec `date`, `date_tba`, `day_one`) |
| Quittent bientôt | nombre de jeux sur le point de partir | `games` (avec `exit`, `days_left`) |
| Prochaine arrivée | moment du prochain jeu annoncé | `title`, `image`, `url`, `days_left` |
| Prochain départ | moment où le prochain jeu part | `title`, `image`, `url`, `days_left` |
| Les plus populaires (console et PC) | titre du jeu en tête | `games` |
| Taille du catalogue | nombre de jeux du catalogue | |
| Valeur des nouveaux jeux | somme des prix dans le Store des nouveaux jeux | |
| Programme (calendrier) | arrivées et départs sous forme d'événements sur la journée entière | |
| Nouveautés (événement) | déclenche `added`, `announced`, `leaving`, `reminder` ou `watchlist` | `games`, `titles`, `count`, `platform` ; pour les rappels et la liste de suivi `reminder_platform` (sur *Game Pass Global* `reminder_platforms`), pour la liste de suivi `stage` |

L'appareil *Game Pass Global* a aussi le capteur *Recommandations* et ses filtres : *Filtre par genre*,
*Filtre par plateforme* et, pour les abonnements avec cloud gaming, l'interrupteur *Jeux Cloud
uniquement*. Les recommandations sont les meilleurs jeux qui correspondent, 100 au plus, chacun avec
une note pondérée d'au moins 4,0. La note pondérée tient compte du nombre de personnes qui ont noté,
pour que cinq étoiles sur deux notes ne passent pas devant 4,8 sur des millions : la note de chaque jeu
est tirée vers la moyenne du catalogue, comme si 100 personnes de plus lui avaient donné cette moyenne.
Les jeux sans note ne sont pas recommandés. Sans genre, ce sont les 100 meilleurs ; dans un genre, moins
de jeux atteignent souvent 4,0. L'état du capteur les compte, son attribut `games` contient les 20
premiers ; le tableau de bord parcourt le reste page par page. L'entité *Minimum rating* (note
minimale) de la version 0.3 n'existe plus : dans une liste qui commence par les meilleurs, elle ne
pouvait que couper la fin.
Il a aussi la [liste de suivi](#liste-de-suivi) :

| Entité | Ce que c'est |
|---|---|
| Liste de suivi (liste de tâches) | les jeux suivis ; cocher, retirer, ou en ajouter un par son titre |
| Jeux suivis (capteur) | nombre de jeux suivis non cochés ; `games` (chacun avec `watch` : `coming`, `available`, `leaving` ou `gone`, `reminders` : les plateformes avec un rappel d'arrivée, `source` : `manual` ou `installed`, `completed`, et `days_left` tant qu'il est sur le départ) et `plan`, votre abonnement. Avant 0.4, il s'appelait *Reminders* ; son identifiant d'entité reste le même. |
| Liste de suivi : dernier rappel avant le départ (nombre) | jours avant un départ pour le dernier rappel, de 0 à 14, 3 par défaut ; 0 n'en envoie aucun |
| Liste de suivi : ajouter les jeux installés (interrupteur) | seulement avec une plateforme console ; voir [Jeux installés](#jeux-installés) |

Chaque jeu d'un attribut `games` a `id`, `title`, `image` (jaquette, 300 px), `hero` (image large),
`url` (page du Store), `date`, `genres`, `rating` (0–5), `rating_count`, `platforms`, `cloud` (jouable
en streaming avec votre abonnement), `tiers` (les abonnements qui le contiennent), `size_gb`, `price`,
`price_formatted`, `release_date`, `ea_play`, `dlc`, `age_rating`, `xbox_title_id` et, dans la vue
combinée, `game_pass` (les plateformes où il se trouve). Les listes de jeux ne sont pas écrites dans la
base de données de l'enregistreur (recorder), elles ne la font donc pas grossir.

### Ce qui compte comme « nouveau »

Un jeu est nouveau quand Microsoft le liste comme *récemment ajouté* pour la plateforme et que sa date
d'arrivée dans le Game Pass tombe dans la période. Seule compte la date du pass de votre abonnement pour
cette plateforme, pour qu'une date plus récente d'un autre abonnement ne fasse pas paraître nouveau un
ancien jeu. La seule exception, avec Ultimate et PC Game Pass, est un jeu EA Play sans date propre : il
est arrivé dans le Game Pass avec EA Play et prend la date d'EA Play. Un jeu listé sans aucune date
compte comme nouveau et s'affiche sans date. Pour EA Play et Ubisoft+ Classics, qui n'ont pas de liste
*récemment ajoutés*, c'est leur propre date qui compte. La première vérification après la
configuration ne fait qu'apprendre les listes ; à partir de la deuxième, chaque changement déclenche un
événement *Nouveautés*. Une liste illisible garde son dernier contenu, si bien qu'une courte panne ne
fait jamais paraître des jeux nouveaux ou disparus.

## Notifications

Importez le blueprint avec le troisième bouton ci-dessus, ou sous *Paramètres → Automatisations et
scènes → Blueprints → Importer un blueprint* avec cette adresse :

```
https://github.com/DarthSonic/ha-game-pass/blob/main/blueprints/automation/xbox_game_pass/game_pass_news.yaml
```

Créez ensuite une automatisation à partir de celui-ci. Le blueprint s'appelle *Xbox Game Pass – news
notification* ; Home Assistant affiche ses réglages en anglais. Choisissez les entités *Nouveautés*
des plateformes voulues (ou celle de *Game Pass Global*, pas les deux, sinon un jeu sur console et PC
est signalé deux fois), les types de nouveautés (*Kinds of news*) et toute combinaison de
destinataires :

- **Entités de notification** (*Notify entities*) : les intégrations récentes en proposent.
- **Appareils avec l'application Companion** (*Companion app devices*) : avec jaquette, lien vers le
  Store, canal et regroupement.
- **Actions de notification par nom** (*Notify actions by name*) : pour les téléviseurs et d'autres
  services, par exemple `lg_webos_tv_living_room`.
- **Actions de notification qui lisent à voix haute** (*Notify actions that read aloud*) : par exemple
  `alexa_media_kitchen`, avec un court texte parlé.
- **Synthèse vocale** (*Text-to-speech engine*) : un moteur TTS et les haut-parleurs à utiliser.
- **Notification persistante** dans Home Assistant (*Persistent notification in Home Assistant*).
- **Vos propres actions** (*Your own actions*), avec les variables `title`, `message`,
  `message_short`, `games`, `image`, `url`, `platform`, `event_type` et `stage`.

*Reminders for single games* (rappels pour des jeux précis) et *Departures of watched games* (départs
des jeux suivis) sont activés par défaut ; voir [Liste de suivi](#liste-de-suivi). *Only games you can
stream* exclut les jeux qui doivent être installés (les messages de la liste de suivi sont toujours
envoyés ; PC Game Pass n'a pas de cloud gaming). Sous *More options*, vous pouvez ajouter des
conditions (par exemple seulement quand quelqu'un est à la maison). *Language of the notification*
règle la langue des messages : English, Deutsch, Français, Español ou Italiano.
Un blueprint importé avant 0.3 fonctionne toujours ; réimportez-le pour avoir l'option cloud et le nom
Ubisoft+ Classics dans le titre. Un blueprint importé avant 0.5 ne propose que l'anglais et l'allemand ;
réimportez-le pour les autres langues.

Sans le blueprint, utilisez vous-même l'entité d'événement comme déclencheur :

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

Les identifiants d'entité suivent la langue qu'avait Home Assistant lors de la configuration de
l'intégration : dans une installation en français, cette entité est `event.game_pass_console_nouveautes`.

## Liste de suivi

Ouvrez un jeu dans le tableau de bord et appuyez sur *Suivre*. La liste de suivi se trouve dans la vue
*Arrivées et départs* et, en tant que liste de tâches *Liste de suivi*, partout où Home Assistant
affiche des listes de tâches : cochez un jeu quand vous en avez fini avec lui (il reste sur la liste et
n'envoie plus rien), retirez-le, ou ajoutez un jeu en tapant son titre ; il est cherché dans les
catalogues de vos plateformes. Dans les autres listes, un marque-page 🔖 signale un jeu suivi, une
cloche 🔔 un jeu avec un rappel d'arrivée.

Un jeu suivi envoie :

- **À son arrivée,** pour les plateformes que vous choisissez sous *Me rappeler à son arrivée* (jeux
  annoncés seulement) : un message par plateforme, une seule fois, quand le jeu est dans le Game Pass de
  cette plateforme (*Rappel : maintenant dans le Game Pass (Console)*). Choisir une plateforme met le
  jeu sur la liste de suivi ; après le message, il y reste.
- **Quand Microsoft annonce son départ :** *Liste de suivi : départ du Game Pass*, avec la date.
- **Un dernier rappel** peu avant son départ : *Liste de suivi : derniers jours dans le Game Pass*,
  avec les jours restants. Le nombre de jours se règle sur le nombre *Liste de suivi : dernier rappel
  avant le départ* de l'appareil *Game Pass Global* (3 par défaut, 0 pour aucun). Un départ annoncé
  pendant ces jours ne reçoit que le dernier rappel. Si Microsoft déplace la date, vous en êtes de
  nouveau averti.

Un jeu que vous suivez alors que le tableau de bord affiche déjà son départ ne reçoit pas d'annonce,
seulement le dernier rappel, et aucun si vous le suivez pendant les derniers jours. Pour les jeux
ajoutés depuis votre console, un départ déjà connu compte comme nouveau.

Les messages partent par le blueprint de notification, vers les mêmes destinataires que les autres
nouveautés. Une automatisation qui écoute l'entité *Nouveautés* d'une plateforme et celle de *Game
Pass Global* envoie chaque message une fois ; avec la seule entité de *Game Pass Global*, un jeu qui
quitte la console et le PC reçoit un message pour les deux. Quand aucune automatisation ne les
enverrait, les détails du jeu le disent et proposent d'importer le blueprint. Un jeu suivi qui figure
aussi dans les nouveautés générales (les types *Added to Game Pass* et *Leaving soon* du blueprint)
reçoit les deux messages.

Un jeu est arrivé quand Microsoft le liste comme récemment ajouté pour la plateforme, ou dans son
catalogue une fois sa date venue ; un jeu listé en avance attend sa date. Pour EA Play, c'est la date
qui décide. Une vérification a lieu peu après une heure d'arrivée ou de départ connue, si bien qu'un
message a au plus quelques minutes de retard ce jour-là, et ce qui s'est passé pendant que Home
Assistant était éteint est signalé à la première vérification. La liste de suivi appartient à
l'installation Home Assistant, pas à une personne, et elle est conservée lors des redémarrages. Les rappels
définis avec 0.2 ou 0.3 sont sur la liste de suivi après la mise à jour.

### Jeux installés

Avec l'[intégration Xbox](https://www.home-assistant.io/integrations/xbox/) de Home Assistant
configurée et une plateforme console choisie, l'interrupteur *Liste de suivi : ajouter les jeux
installés* (sur l'appareil *Game Pass Global*, sous *Configuration*) est activé dès le départ. Toutes
les 15 minutes, l'intégration demande à l'intégration Xbox quels jeux sont installés sur vos consoles
(cela fonctionne même quand une console est éteinte) et met sur la liste de suivi ceux qui sont dans
vos catalogues Game Pass pour console (console, EA Play, Ubisoft+ Classics) : les jeux auxquels vous
pouvez jouer maintenant, ceux sur le point de partir, ou ceux qui sont annoncés (ceux-là reçoivent le
rappel d'arrivée pour la console). Un jeu dont le départ est déjà annoncé au moment de son ajout reçoit
son message tout de suite, puisque vous ne l'avez pas vu dans le tableau de bord. Un jeu désinstallé
quitte de nouveau la liste, sauf si vous l'avez suivi vous-même ; un jeu que vous retirez de la liste
n'y revient pas tant qu'il est installé. Quand une console ne répond pas, rien n'est retiré. Désactiver
l'interrupteur retire de la liste les jeux ajoutés, et il reste désactivé. Sans l'intégration Xbox,
l'interrupteur ne trouve aucune console et ne fait rien.

**Blueprint antérieur à la version 0.4 :** les automatisations créées à partir de celui-ci n'envoient
aucun message de la liste de suivi (avant 0.2, aucun rappel non plus). Home Assistant affiche alors une
réparation sous *Paramètres → Corrections*. Elle remplace le fichier du blueprint par la version fournie
avec l'intégration et recharge les automatisations ; leurs réglages restent, et les rappels et les
messages de la liste de suivi sont activés. Vous pouvez aussi réimporter le blueprint vous-même
(*Paramètres → Automatisations et scènes → Blueprints → ⋮ → Réimporter le Blueprint*).

Sans le blueprint, utilisez `event_type: [reminder, watchlist]` comme déclencheur. `reminder_platform` nomme la
plateforme ; sur l'entité de *Game Pass Global*, `reminder_platforms` les liste et `platform_entities`
associe à chacune l'entité de nouveautés de sa plateforme. Pour la liste de suivi, `stage` vaut
`announced` ou `final` (le dernier rappel).

## Tableau de bord

*Xbox Game Pass* apparaît dans la barre latérale dès que l'intégration est configurée. Si vous avez déjà
ajouté vous-même un tableau de bord Game Pass, le vôtre reste tel quel et aucun second n'apparaît. Le
tableau de bord trouve les entités de lui-même et a cinq vues :

- **Nouveautés :** les nouveaux jeux par plateforme avec jaquette, date, genres, note et jeu dans le
  cloud. Une plateforme sans nouveaux jeux vient en dernier.
- **Arrivées et départs :** les jeux annoncés (avec *Day One*), votre [liste de suivi](#liste-de-suivi)
  et les jeux sur le point de partir avec les jours restants, en trois colonnes de même largeur. Les
  entités de calendrier *Programme* restent disponibles pour une carte calendrier ou le calendrier de
  Home Assistant.
- **Découvrir :** une barre sur toute la largeur avec les filtres de genre, de plateforme et cloud, et
  en dessous les recommandations qu'ils sélectionnent, sur la même largeur et en colonnes, 20 par page
  avec des boutons en haut et en bas à droite pour parcourir toutes celles qui correspondent. En
  dessous, les jeux les plus populaires sur console et sur PC et les statistiques du catalogue, en
  trois colonnes de même largeur.
- **Ma Xbox** (seulement avec l'intégration Xbox de Home Assistant) : statut en ligne, jeu en cours,
  gamerscore, amis, temps de jeu de la dernière semaine, la console, l'espace libre et si les nouveaux
  jeux y tiennent.
- **Recherche :** tout le catalogue avec texte et filtres, voir [Recherche](#recherche). Sans
  l'intégration Xbox, c'est la quatrième vue.

Si le tableau de bord affiche *Timeout waiting for strategy element*, la page était déjà ouverte lors de la configuration,
ou elle a été chargée pendant le démarrage de Home Assistant. Rechargez-la une fois ; fermez et rouvrez l'application.

**Cliquez sur un jeu** (sa jaquette ou son titre) pour ouvrir ses détails : un carrousel de captures
d'écran et de bandes-annonces (avec le son, dans les navigateurs récents et les applications
Companion), la description complète, les genres, la note, les plateformes, les abonnements qui
contiennent le jeu, la taille, la classification et le prix dans le Store, un lien vers la page du
Store, et les boutons *Suivre* et *Me rappeler à son arrivée*. Les détails sont récupérés quand vous
ouvrez un jeu et gardés un jour, pour ne pas remplir la base de données. Balayez, utilisez les flèches
ou les touches fléchées pour passer d'une image à l'autre ; *Fermer*, Échap ou un clic à l'extérieur
les ferme. Sur les téléphones, les détails remplissent l'écran.

Les listes et les détails marquent chaque jeu du plus petit abonnement qui le contient : *dès
Essential*, *dès Premium*, *dès PC Game Pass*, *Ultimate / PC Game Pass* (sur console avec Ultimate,
sur PC avec PC Game Pass) ou *Ultimate uniquement*. Avec Essential, les listes omettent cette
étiquette, puisque tous leurs jeux y sont inclus. Les étiquettes ont les couleurs des abonnements sur
xbox.com, les jeux cloud reçoivent une étiquette *Cloud* bleu ciel, et la note s'affiche en étoiles.
Dans les listes, la note et les plateformes ont leur propre ligne sous la date et les genres, et les
étiquettes une de plus ; dans les détails, les genres, les abonnements et les plateformes sont aussi
des étiquettes. Console, PC et cloud portent leur icône. PC Game Pass ne compte que pour les jeux qui
tournent sur PC : Microsoft donne aussi son pass à certains jeux que le Store ne propose que pour
consoles. Une bande-annonce démarre d'un appui sur son bouton de lecture et ne se charge qu'à ce
moment-là.

Un thème peut changer les couleurs avec ces variables : `xgp-essential-color`, `xgp-premium-color`,
`xgp-pc-game-pass-color`, `xgp-ultimate-color`, `xgp-cloud-color` et `xgp-star-color`. Dans les
listes, les étiquettes sont un peu plus sombres que dans les détails, pour rester en retrait ;
`xgp-tag-brightness` règle de combien (par défaut `0.8`, `1` pour la couleur pleine).

![Les détails d'un jeu : bande-annonce et captures d'écran, le bouton Suivre et les rappels d'arrivée par plateforme, note, plateformes, abonnements, développeur, taille, classification et description](https://raw.githubusercontent.com/DarthSonic/ha-game-pass/main/docs/images/details.jpg)

![Sur un téléphone : la liste des nouveaux jeux, et les détails d'un jeu en plein écran](https://raw.githubusercontent.com/DarthSonic/ha-game-pass/main/docs/images/phone.jpg)

Les images montrent l'interface en anglais. Les vues sont de type *Sections*, les colonnes suivent
donc l'écran : une sur un téléphone, deux sur une tablette en portrait, davantage sur les moniteurs et
les téléviseurs.

Le tableau de bord de la barre latérale n'est pas modifiable. Pour en avoir un à vous, désactivez
*Tableau de bord dans la barre latérale* dans les options, puis choisissez *Paramètres → Tableaux de
bord → Ajouter un tableau de bord → Xbox Game Pass* (sous *Tableaux de bord communautaires*). Pour le
modifier, ouvrez-le, puis *⋮ → Modifier le tableau de bord → Prendre le contrôle*. Tout, sauf les listes
de jeux, se compose de cartes fournies avec Home Assistant.

En YAML, le tableau de bord s'écrit :

```yaml
strategy:
  type: custom:xbox-game-pass
  # entry_id: <id>     quelle entrée, si vous avez configuré plusieurs régions
  # my_xbox: false     sans la vue Ma Xbox
  # max_columns: 4     nombre maximal de colonnes sur les grands écrans (Arrivées et départs et Découvrir : trois au plus)
  # layout: grid       listes de jeux en grilles de jaquettes au lieu de listes
  # sponsor: false     sans le pied de page avec les liens pour soutenir le projet
  # search: false      sans la vue Recherche
```

En bas de l'écran, chaque vue a un pied de page étroit et semi-transparent avec deux petits liens pour
soutenir le projet, sur GitHub Sponsors et sur Ko-fi. Les boutons sont dessinés par le tableau de bord
lui-même, qui ne charge donc rien depuis d'autres sites. Le *x* masque le pied de page pendant
30 jours ; `sponsor: false` le retire complètement.

Avec `layout: grid`, les listes deviennent des grilles de jaquettes, ici la vue *Découvrir* :

![La vue Découvrir en grilles de jaquettes : les recommandations sur toute la largeur, 20 par page avec des boutons pour changer de page, et en dessous les jeux les plus populaires sur console et sur PC](https://raw.githubusercontent.com/DarthSonic/ha-game-pass/main/docs/images/grid.jpg)

### Carte de liste de jeux

L'intégration fournit la carte que son tableau de bord utilise pour les listes de jeux. Vous pouvez
l'ajouter à n'importe quel tableau de bord (*Ajouter une carte → Xbox Game Pass games*) :

```yaml
type: custom:xbox-game-pass-games
entity: sensor.game_pass_console_new_games   # tout capteur de cette intégration avec "games"
layout: list            # ou grid : une grille de jaquettes
limit: 10               # facultatif : au plus ce nombre de jeux
page_size: 20           # facultatif : ce nombre par page, avec des boutons pour parcourir le reste
show_platforms: true    # facultatif : sur quelles plateformes Game Pass se trouve chaque jeu
title: New on console   # facultatif
```

La carte déduit du capteur le type de liste qu'elle affiche (nouveaux, à venir, sur le départ,
populaires, recommandations, ou `reminders` pour la liste de suivi) ; `kind:` le fixe à la main. Une
carte d'au moins 640 px de large met la liste en colonnes, autant qu'il en tient. Avec `page_size`, la
carte affiche ce nombre de jeux à la fois et parcourt le reste page par page ; pour les
recommandations, elle demande chaque page suivante à Home Assistant, pour les filtres tels qu'ils sont
réglés.

### Recherche

La vue *Recherche* trouve des jeux dans les catalogues de vos plateformes : par des mots du titre, du
développeur ou de l'éditeur, et avec des filtres. Les titres identiques au texte ou qui commencent par
lui viennent d'abord, puis ceux qui ont tous les mots dans le titre, puis les autres ; à l'intérieur de
chaque groupe, l'ordre suit le titre, la note, les derniers ajouts au Game Pass ou la date de sortie,
selon votre choix.

![La vue Recherche : un champ de recherche et l'ordre de tri, les filtres choisis Shooter et Cloud sous forme de puces, les filtres avec le nombre de jeux que chaque valeur afficherait, et les jeux correspondants, triés par note](https://raw.githubusercontent.com/DarthSonic/ha-game-pass/main/docs/images/search.jpg)

| Filtre | Valeurs |
|---|---|
| Plateforme | console, PC, EA Play, Ubisoft+ Classics (les plateformes que vous avez choisies) |
| Statut | jouable maintenant, nouveau, quittent bientôt le Game Pass, bientôt disponibles |
| Abonnement | le plus petit abonnement qui contient le jeu, comme dans les étiquettes |
| Genre, Éditeur, Développeur | tels que le Store les nomme |
| Jouable sur | Xbox Series X\|S, Xbox One, PC, Handheld (consoles portables) |
| Année de sortie, Classification | telles que le Store les donne |
| Note | de 4,5 à 5, de 4 à 4,5, de 3 à 4, moins de 3, sans note |
| Taille | moins de 10 GB, de 10 à 50 GB, de 50 à 100 GB, 100 GB et plus |
| Prix dans le Store | gratuit, et jusqu'à quatre tranches aux limites arrondies, tirées des prix du catalogue, dans votre devise |
| Caractéristiques | cloud, Day One, dans votre liste de suivi |

Chaque filtre accepte plusieurs valeurs : un jeu s'affiche s'il a l'une d'elles. Les filtres se
restreignent mutuellement, et les caractéristiques doivent toutes correspondre. Chaque valeur indique
combien de jeux elle afficherait avec les autres filtres tels qu'ils sont. Les éditeurs et les
développeurs sont classés par nombre de jeux, et les noms que le Store écrit de plusieurs façons qui ne
diffèrent que par les majuscules ou les espaces (« Ubisoft », « UBISOFT ») comptent pour un seul ; les
autres variantes (« Ubisoft Entertainment ») restent séparées. Un filtre de plus de douze valeurs
affiche les douze premières, un bouton pour le reste et un champ pour restreindre la liste.
Les valeurs choisies figurent au-dessus des résultats, chacune avec un bouton pour la retirer. Avec une
plateforme choisie, le statut, les dates et l'abonnement sont ceux de cette plateforme.

Sur les grands écrans, les filtres sont à côté des jeux ; sur les téléphones et les tablettes, le
bouton *Filtres* les ouvre au-dessus des jeux. La vue affiche 20 jeux par page. Un produit qui a sa
propre version PC occupe sa propre ligne, comme dans les autres listes. Ce que vous avez cherché est
gardé dans le navigateur, si bien que chaque appareil a sa propre recherche. Sans l'option *Charger les
détails de tout le catalogue*, seuls les jeux des listes (nouveaux, à venir, sur le départ, populaires)
sont trouvés ; la vue l'indique.

La recherche est une carte que vous pouvez aussi ajouter à d'autres tableaux de bord (*Ajouter une
carte → Xbox Game Pass search*) :

```yaml
type: custom:xbox-game-pass-search
entity: sensor.game_pass_overall_recommendations   # n'importe quel capteur de l'entrée à parcourir
layout: list            # ou grid : une grille de jaquettes
title: Search           # facultatif
```

**Temps de jeu :** une entrée *Statistiques d'historique* sur le capteur *En jeu* de l'intégration
Xbox compte vos heures par jour ou par semaine (*Paramètres → Appareils et services → Entrées → Créer
une entrée → Statistiques d'historique*).

## Assist

**Blueprint :** importez *Xbox Game Pass – Assist* et créez une automatisation à partir de celui-ci :

[![Ouvrez votre instance Home Assistant et importez le blueprint Assist.](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FDarthSonic%2Fha-game-pass%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fxbox_game_pass%2Fgame_pass_assist.yaml)

```
https://github.com/DarthSonic/ha-game-pass/blob/main/blueprints/automation/xbox_game_pass/game_pass_assist.yaml
```

Choisissez sous *Platform* la plateforme sur laquelle portent les questions (par défaut toutes les
vôtres), et sous *Games named in an answer* le nombre de titres qu'une réponse cite. Puis demandez à
Assist, à la voix ou par écrit :

| Question | English | Français |
|---|---|---|
| Nouveautés | *What's new on Game Pass?* | *Quoi de neuf dans le Game Pass ?* |
| Arrivées | *What's coming to Game Pass?* | *Qu'est-ce qui arrive dans le Game Pass ?* |
| Départs | *What's leaving Game Pass?* | *Qu'est-ce qui quitte le Game Pass ?* |
| Un jeu | *Is Starfield on Game Pass?* | *Est-ce que Starfield est dans le Game Pass ?* |

En français, Assist comprend aussi par exemple *Est-ce qu'il y a Starfield dans le Game Pass ?* et
*Est-ce qu'il y a du nouveau dans le Game Pass ?*. L'allemand, l'espagnol et l'italien fonctionnent
également, par exemple *Was ist neu im Game Pass?*, *¿Qué llega a Game Pass?* ou *Cosa lascia il Game
Pass?* ; la réponse vient dans la langue de votre Assist. Pour un jeu, Assist dit s'il est dans le Game
Pass et sur quelles plateformes, ou quand il arrive ou part ; pour un titre qu'il ne connaît pas, il en
cite de semblables. Le blueprint fonctionne avec l'agent de conversation intégré de Home Assistant, qui
tourne sur votre propre matériel, et aussi quand un agent IA s'occupe de tout le reste, car les phrases
comme celles-ci reçoivent une réponse en premier. Une nouvelle version du blueprint s'obtient en le
réimportant (*Paramètres → Automatisations et scènes → Blueprints → ⋮ → Réimporter le Blueprint*).

**Agents IA :** un agent de conversation IA autorisé à contrôler Home Assistant (l'option *Assist* de
son intégration, par exemple OpenAI ou Google Gemini) reçoit trois outils de cette intégration : les
jeux nouveaux, à venir et sur le départ, si un jeu est dans le Game Pass, et l'ajout d'un jeu à la
liste de suivi. Il peut alors répondre à des questions plus libres comme *À quels nouveaux jeux de tir
puis-je jouer en streaming ?* Les outils accompagnent chaque requête à l'agent et l'allongent un peu ;
l'option *Outils pour les agents IA d'Assist* les désactive. L'agent intégré ne les utilise pas.
L'option ne concerne que ces trois outils : la liste de suivi est aussi une liste de tâches, et le fait
qu'un agent la voie comme telle se règle là où les entités sont exposées à Assist (*Paramètres →
Assistants vocaux → Exposer*).

**Actions** pour les scripts et les automatisations, toutes deux avec une réponse :

```yaml
action: xbox_game_pass.get_games   # list: new, coming ou leaving
data:
  list: leaving
  platform: all                    # ou console, pc, ea_play, ubisoft
  limit: 5
response_variable: answer          # answer.total, answer.games: title, date, exit, game_pass, plan, cloud, watched …
```

```yaml
action: xbox_game_pass.search
data:
  title: Starfield
response_variable: answer          # answer.found, answer.status, answer.game_pass; sinon answer.matches
```

Un jeu avec une version console et une version PC est une seule entrée dans les deux réponses, avec
les deux plateformes. Avec plusieurs entrées (régions), `config_entry_id` en choisit une.

## Données et confidentialité

L'intégration lit uniquement des données publiques du catalogue sur `catalog.gamepass.com` ; elle
n'envoie aucune donnée personnelle et ne demande aucune connexion. Les images et les bandes-annonces du
tableau de bord se chargent dans votre navigateur directement depuis les serveurs d'images et de vidéos
de Microsoft. Le lecteur de bandes-annonces ([hls.js](https://github.com/video-dev/hls.js)) est fourni
avec l'intégration et se charge depuis votre Home Assistant, pas depuis Internet. Ces points d'accès ne
sont pas documentés par Microsoft et peuvent changer ; dans ce cas, les entités gardent leurs dernières
données et les journaux indiquent ce qui a échoué. Avec *Liste de suivi : ajouter les jeux installés*
activé, la liste des jeux installés vient de l'intégration Xbox de Home Assistant, qui la lit avec
votre compte Microsoft ; cette intégration se contente de la comparer aux catalogues et ne l'envoie
nulle part.

Ce projet n'est ni affilié à Microsoft ni approuvé par Microsoft. Xbox et Game Pass sont des marques de
Microsoft. Les titres et les images des jeux appartiennent à leurs propriétaires et sont affichés tels
que le Store les affiche.

## Aide et soutien

Vous avez trouvé un bug ou vous avez une idée ? [Ouvrez une issue](https://github.com/DarthSonic/ha-game-pass/issues)
et, pour un bug, joignez les diagnostics (*Paramètres → Appareils et services → Xbox Game Pass → ⋮ →
Télécharger les diagnostics*).

Si l'intégration vous est utile, vous pouvez soutenir son développement via
[GitHub Sponsors](https://github.com/sponsors/DarthSonic) ou, sans compte GitHub, sur
[Ko-fi](https://ko-fi.com/darthsonic).

<!-- ha-marketplace:exclude-start -->
## Développement

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-test.txt
.\run_tests.ps1
```

Sous Linux, lancez `pytest`. Les tests du tableau de bord nécessitent Node.js. Les tests s'exécutent
sur des réponses enregistrées du catalogue dans `tests/fixtures` ;
`python -I scripts/capture_fixtures.py tests/fixtures` en enregistre de nouvelles. `sideload.ps1` copie
l'intégration et le blueprint vers un Home Assistant par SSH, pour un test avant une publication. Ce
README existe en cinq langues ; une modification va dans toutes, et `tests/test_readme.py` échoue tant
qu'à l'une d'elles manque une section, un lien, une image, un tableau ou un bloc de code des autres.

## Licence

[Apache License 2.0](LICENSE). L'intégration inclut hls.js 1.7.5 (Apache License 2.0), voir
[frontend/vendor](custom_components/xbox_game_pass/frontend/vendor/README.md).
<!-- ha-marketplace:exclude-end -->
