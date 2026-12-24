# Xbox Game Pass para Home Assistant

[English](https://github.com/DarthSonic/ha-game-pass/blob/main/README.md) · [Deutsch](https://github.com/DarthSonic/ha-game-pass/blob/main/README.de.md) · [Français](https://github.com/DarthSonic/ha-game-pass/blob/main/README.fr.md) · **Español** · [Italiano](https://github.com/DarthSonic/ha-game-pass/blob/main/README.it.md)

Entérate de cuándo llegan juegos a tu plan de Game Pass y cuándo salen de él, en consola, en PC, en
EA Play y en Ubisoft+ Classics, y recibe una notificación en los dispositivos que elijas. Un panel
listo para usar muestra los juegos nuevos de las últimas semanas con sus portadas, lo que llega, lo
que sale, recomendaciones por género y valoración y, si usas la integración Xbox de Home Assistant,
tu propia Xbox.

<!-- ha-marketplace:exclude-start -->
[![Abre tu instancia de Home Assistant y este repositorio en el Marketplace.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=DarthSonic&repository=ha-game-pass&category=integration)
<!-- ha-marketplace:exclude-end -->
[![Abre tu instancia de Home Assistant y empieza a configurar Xbox Game Pass.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=xbox_game_pass)
[![Abre tu instancia de Home Assistant e importa el blueprint de notificación.](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FDarthSonic%2Fha-game-pass%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fxbox_game_pass%2Fgame_pass_news.yaml)

![La vista Llegadas y salidas del panel: juegos que llegan a Game Pass con sus fechas y la marca Day One, la lista de seguimiento y los juegos que salen con los días que quedan, cada uno con la etiqueta del plan que necesita](https://raw.githubusercontent.com/DarthSonic/ha-game-pass/main/docs/images/dashboard.jpg)

> [!TIP]
> **Gratuito y de código abierto.** Si la integración te avisa a tiempo de lo que llega a Game Pass y
> de lo que sale, puedes apoyar su desarrollo, en GitHub o, sin cuenta, en Ko-fi:
>
> [![Patrocíname en GitHub](https://raw.githubusercontent.com/DarthSonic/ha-game-pass/main/docs/images/sponsor-github.svg)](https://github.com/sponsors/DarthSonic) [![Apóyame en Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/darthsonic)

- **Sin cuenta ni clave de API.** La integración lee el catálogo público de Game Pass que usan
  xbox.com y las apps de Xbox, para tu región de la Store y tu idioma.
- **Para tu plan.** Ultimate, PC Game Pass, Premium o Essential: los sensores, el calendario, las
  notificaciones y el panel muestran los juegos del plan que tienes. Los detalles de un juego nombran
  todos los planes en los que está.
- **Por plataforma y en conjunto.** Consola, PC, EA Play y Ubisoft+ Classics tienen cada una un
  dispositivo; otro más las reúne sin duplicados.
- **Filtro de nube.** Las recomendaciones y las notificaciones se pueden limitar a los juegos que
  puedes jugar en streaming.
- **Notificaciones en cualquier parte.** Un blueprint envía las novedades a teléfonos (con portada y
  enlace a la Store), entidades de notificación, televisores, Alexa y otras acciones de notificación,
  texto a voz, una notificación persistente o tus propias acciones.
- **Panel incluido.** Está en la barra lateral nada más configurar la integración y se adapta a
  pantallas desde teléfonos hasta televisores. Un clic en un juego muestra sus capturas de pantalla, su
  tráiler y su descripción. También puedes añadir uno propio, tomar el control y cambiarlo todo.
- **Búsqueda.** Una página del panel busca en el catálogo por título, desarrollador o editor, con
  filtros de plataforma, estado, plan, género, dispositivos, editor, desarrollador, año, clasificación
  por edad, valoración, tamaño, precio, nube, Day One y tu lista de seguimiento, cada uno con varios
  valores a la vez.
- **Pregunta a Assist.** Un segundo blueprint responde a *¿Qué hay de nuevo en Game Pass?*, *¿Qué sale
  de Game Pass?* o *¿Está Starfield en Game Pass?* en cinco idiomas, con el agente integrado de Home
  Assistant. Los agentes de IA reciben herramientas propias, y dos acciones dan a los scripts las
  listas y una búsqueda.
- **En cinco idiomas.** Inglés, alemán, francés, español e italiano. Las entidades, el panel, el
  calendario y la lista de seguimiento siguen el idioma de tu Home Assistant; el blueprint tiene su
  propio ajuste para las notificaciones. Las correcciones de los textos en francés, español e
  italiano, también los de esta página, son bienvenidas en un
  [issue](https://github.com/DarthSonic/ha-game-pass/issues).
- **Lista de seguimiento.** Sigue juegos desde sus detalles, o deja que la integración añada los juegos
  de Game Pass instalados en tu Xbox. Recibes un aviso cuando llega un juego seguido (en las
  plataformas que elijas), cuando Microsoft anuncia que sale y unos días antes de que se vaya. La
  lista de seguimiento también es una lista de tareas.
- **Qué plan necesita un juego.** Las listas y los detalles marcan cada juego con el plan más pequeño
  que lo incluye, en el color del plan.
- **Mejor con la integración Xbox.** Configura también la [integración Xbox](#recomendado-la-integración-xbox)
  de Home Assistant: la lista de seguimiento se llena sola con los juegos de tu consola, y el panel
  recibe una vista de tu propia Xbox.

Requiere Home Assistant 2026.11 o posterior.

**¿También juegas en PlayStation?** [PlayStation Plus para Home Assistant](https://github.com/DarthSonic/ha-playstation-plus) hace lo mismo con los juegos de PlayStation Plus.

**¿Está caída la red de Xbox?** [Xbox Status para Home Assistant](https://github.com/DarthSonic/ha-xbox-status) muestra el estado de todos los servicios de Xbox y avisa de las interrupciones.

<!-- ha-marketplace:exclude-start -->
## Instalación

**Marketplace:** usa el primer botón de arriba, o abre *Configuración → Marketplace* y añade
`https://github.com/DarthSonic/ha-game-pass` como repositorio personalizado del tipo *Integración*.
El Marketplace te pide primero que conectes una cuenta de GitHub. Después instala *Xbox Game Pass* y
reinicia Home Assistant. Cuando el repositorio esté en el catálogo del Marketplace, bastará con
buscarlo.

**Manual:** copia `custom_components/xbox_game_pass` en la carpeta `custom_components` de tu
configuración y reinicia Home Assistant.
<!-- ha-marketplace:exclude-end -->

## Configuración inicial

*Configuración → Dispositivos y servicios → Añadir integración → Xbox Game Pass.*

| Campo | Predeterminado | Qué hace |
|---|---|---|
| Región de la Store | el país de tu Home Assistant | Código de dos letras como `US`, `GB`, `DE`. El catálogo, los precios y las fechas dependen de él. |
| Idioma | el idioma de tu Home Assistant | Como `en-US` o `de-DE`. Lo usan los títulos, los géneros y los enlaces a la Store. |
| Tu plan | Game Pass Ultimate | Ultimate, PC Game Pass, Premium o Essential. Consulta [Planes](#planes). |

Puedes añadir la integración una vez por región e idioma.

### Recomendado: la integración Xbox

Esta integración funciona por sí sola, a partir del catálogo público. La
[integración Xbox](https://www.home-assistant.io/integrations/xbox/) que viene con Home Assistant
inicia sesión en tu cuenta de Xbox y añade lo que solo sabe tu cuenta. Con las dos configuradas:

- **La lista de seguimiento se llena sola.** Los juegos de Game Pass instalados en tus consolas pasan
  a la [lista de seguimiento](#juegos-instalados): recibes un aviso cuando uno de ellos está a punto
  de salir, sin tener que seguirlo tú.
- **El panel recibe *Mi Xbox*:** estado en línea, a qué estás jugando, gamerscore, amigos, tiempo de
  juego y el espacio libre de la consola, con la indicación de si los juegos nuevos caben en ella.

[![Abre tu instancia de Home Assistant y empieza a configurar la integración Xbox.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=xbox)

Las dos se pueden configurar en cualquier orden; esta integración encuentra la integración Xbox por
sí sola.

### Opciones

*Configuración → Dispositivos y servicios → Xbox Game Pass → Configurar.* El primer paso pregunta por
tu plan; el segundo ofrece las plataformas de ese plan y las demás opciones.

| Opción | Predeterminado | Qué hace |
|---|---|---|
| Tu plan | Game Pass Ultimate | De qué plan se muestran y se notifican los juegos. |
| Plataformas | todas las plataformas del plan | Qué catálogos se leen. Cada uno recibe un dispositivo. Lo que elegiste sigue marcado; las plataformas que añade un plan recién elegido también se marcan. Las configuraciones anteriores a 0.3 conservan consola, PC y EA Play hasta que guardes aquí; con Ultimate, Ubisoft+ Classics queda marcado. |
| Juegos nuevos de las últimas semanas | 4 | Hasta cuándo miran atrás los sensores *Juegos nuevos*. Microsoft muestra unas ocho semanas. |
| Incluir complementos y pases de temporada | desactivado | Las listas de «añadidos recientemente» de Microsoft también contienen complementos. Por defecto se dejan fuera. |
| Comprobar cada | 6 h | Tiempo entre dos comprobaciones. Poco después de una hora conocida de llegada o de salida se hace una comprobación más, así que esos días las novedades nunca llegan con más de unos minutos de retraso. |
| Cargar los detalles de todo el catálogo | activado | Necesario para las recomendaciones, la lista de géneros y la [página de búsqueda](#búsqueda) en todo el catálogo. Se carga una vez al día en segundo plano; con Premium y Essential siempre, porque ahí se encuentran los juegos que salen. |
| Herramientas para agentes de IA en Assist | activado | Permite que un agente de conversación de IA responda preguntas sobre Game Pass y añada juegos a tu lista de seguimiento; consulta [Assist](#assist). Las herramientas acompañan cada petición al agente y la alargan un poco. Desactivada, solo se quitan estas herramientas: si un agente ve la lista de seguimiento como lista de tareas depende de si está expuesta a Assist. |
| Panel en la barra lateral | activado | Muestra el [panel](#panel-de-control) listo para usar, salvo que ya hayas añadido uno propio. Con varias entradas, se mantiene mientras una de ellas tenga la opción activada. |

Si cambias el plan o las plataformas, se eliminan los dispositivos de las plataformas que ya no se
leen, con sus entidades (y los nombres que les hayas dado). La primera comprobación tras un cambio
solo aprende las listas nuevas, así que no envía novedades.

### Planes

| Plan | Plataformas | Juego en la nube |
|---|---|---|
| Game Pass Ultimate | consola, PC, EA Play, Ubisoft+ Classics | sí |
| PC Game Pass | PC, EA Play | no |
| Game Pass Premium | consola, PC | sí |
| Game Pass Essential | consola, PC | sí |

Para Ultimate y PC Game Pass, Microsoft tiene listas propias de juegos nuevos, anunciados, que salen
y populares. Para Premium y Essential, la integración lee el catálogo propio del plan y los juegos
nuevos y anunciados; los juegos salen cuando lo indica la lista de salidas de Microsoft o cuando se
acerca la fecha de salida propia del plan, y la lista de populares es la de Ultimate, limitada al
plan. Essential tiene pocos juegos anunciados; a menudo su lista está vacía. Ubisoft+ Classics solo
viene completo con Ultimate; PC Game Pass y Premium incluyen algunos de sus juegos, que aparecen en
sus listas de PC y de consola.

## Qué obtienes

Cada dispositivo de plataforma (*Game Pass Consola*, *PC Game Pass*, *EA Play*, *Ubisoft+ Classics*,
*Game Pass General*; con Premium y Essential, el dispositivo de PC es *Game Pass PC*) tiene:

| Entidad | Estado | Atributos |
|---|---|---|
| Juegos nuevos | número de juegos añadidos en el periodo | `games`, `window_weeks` |
| Próximamente | número de juegos anunciados | `games` (con `date`, `date_tba`, `day_one`) |
| Salen pronto | número de juegos a punto de salir | `games` (con `exit`, `days_left`) |
| Próxima llegada | fecha y hora del próximo juego anunciado | `title`, `image`, `url`, `days_left` |
| Próxima salida | fecha y hora a la que sale el próximo juego | `title`, `image`, `url`, `days_left` |
| Más populares (consola y PC) | título del juego más popular | `games` |
| Tamaño del catálogo | número de juegos del catálogo | |
| Valor de los juegos nuevos | suma de los precios en la Store de los juegos nuevos | |
| Calendario (entidad de calendario) | llegadas y salidas como eventos de día completo | |
| Novedades (entidad de evento) | emite `added`, `announced`, `leaving`, `reminder` o `watchlist` | `games`, `titles`, `count`, `platform`; para los recordatorios y la lista de seguimiento, `reminder_platform` (en *Game Pass General*, `reminder_platforms`); para la lista de seguimiento, `stage` |

El dispositivo *Game Pass General* tiene además el sensor *Recomendaciones* y sus filtros: *Filtro de
género*, *Filtro de plataforma* y, en los planes con juego en la nube, el interruptor *Solo juegos en
la nube*. Las recomendaciones son los mejores juegos que coinciden, como máximo 100, cada uno con una
valoración ponderada de al menos 4,0. La valoración ponderada tiene en cuenta cuántas personas
valoraron el juego, para que cinco estrellas de dos valoraciones no queden por delante de 4,8 de
millones: la valoración de cada juego se acerca a la media del catálogo como si 100 personas más le
hubieran dado esa media. Los juegos sin valoración no son recomendaciones. Sin género aparecen los 100
mejores; dentro de un género, normalmente son menos los que llegan a 4,0. El estado del sensor los
cuenta y su atributo `games` contiene los 20 primeros; el panel pasa páginas por el resto. *Minimum
rating*, de la versión 0.3, ya no existe: en una lista que empieza por los mejores, solo podía recortar
el final.
Y tiene la [lista de seguimiento](#lista-de-seguimiento):

| Entidad | Qué es |
|---|---|
| Lista de seguimiento (lista de tareas) | los juegos seguidos; márcalos como completados, quítalos o añade uno por su título |
| Juegos seguidos (sensor) | número de juegos seguidos sin completar; `games` (cada uno con `watch`: `coming`, `available`, `leaving` o `gone`, `reminders`: las plataformas con un recordatorio de llegada, `source`: `manual` o `installed`, `completed`, y `days_left` mientras sale) y `plan`, tu plan. Antes de 0.4 se llamaba *Reminders*; su ID de entidad no cambia. |
| Lista de seguimiento: último aviso antes de la salida (número) | días antes de una salida para el último aviso, de 0 a 14, 3 por defecto; con 0 no se envía ninguno |
| Lista de seguimiento: añadir los juegos instalados (interruptor) | solo con una plataforma de consola; consulta [Juegos instalados](#juegos-instalados) |

Cada juego de un atributo `games` tiene `id`, `title`, `image` (portada, 300 px), `hero` (imagen
ancha), `url` (página de la Store), `date`, `genres`, `rating` (0–5), `rating_count`, `platforms`,
`cloud` (se puede jugar en streaming con tu plan), `tiers` (los planes que lo incluyen), `size_gb`,
`price`, `price_formatted`, `release_date`, `ea_play`, `dlc`, `age_rating`, `xbox_title_id` y, en la
vista combinada, `game_pass` (las plataformas en las que está). Las listas de juegos no se escriben
en la base de datos del recorder, así que no la hacen crecer.

### Cuándo un juego cuenta como «nuevo»

Un juego es nuevo cuando Microsoft lo muestra como *añadido recientemente* para la plataforma y su
fecha de Game Pass cae dentro del periodo. Solo cuenta la fecha del pase de tu plan para esa
plataforma, para que una fecha más reciente de otro plan no haga parecer nuevo un juego antiguo. La
única excepción, con Ultimate y PC Game Pass, es un juego de EA Play sin fecha propia: llegó a Game
Pass con EA Play y toma la fecha de EA Play. Un juego listado sin ninguna fecha cuenta como nuevo y se
muestra sin fecha. Para EA Play y Ubisoft+ Classics, que no tienen lista de *añadidos recientemente*,
cuenta su propia fecha. La primera comprobación tras la configuración solo aprende las listas; a
partir de la segunda, cada cambio dispara un evento *Novedades*. Una lista que no se puede leer
conserva su último contenido, así que una interrupción breve nunca hace que los juegos parezcan
nuevos o desaparecidos.

## Notificaciones

Importa el blueprint (Home Assistant en español lo llama «plano») con el tercer botón de arriba, o en
*Configuración → Automatizaciones y escenas → Planos → Importar plano* con esta dirección:

```
https://github.com/DarthSonic/ha-game-pass/blob/main/blueprints/automation/xbox_game_pass/game_pass_news.yaml
```

Después crea una automatización a partir de él. El blueprint se llama *Xbox Game Pass – news
notification*; Home Assistant muestra sus ajustes en inglés. Elige las entidades *Novedades* de las
plataformas que quieras (o la de *Game Pass General*, no ambas, o un juego en consola y en PC se
notifica dos veces), los tipos de novedades y cualquier combinación de destinos:

- **Entidades de notificación** (*Notify entities*): las integraciones más recientes las ofrecen.
- **Dispositivos con la app Companion** (*Companion app devices*): con portada, enlace a la Store,
  canal y agrupación.
- **Acciones de notificación por nombre** (*Notify actions by name*): para televisores y otros
  servicios, por ejemplo `lg_webos_tv_living_room`.
- **Acciones de notificación que leen en voz alta** (*Notify actions that read aloud*): por ejemplo
  `alexa_media_kitchen`, con un texto hablado corto.
- **Texto a voz** (*Text-to-speech engine*): un motor TTS y los altavoces que se usan.
- **Notificación persistente** en Home Assistant (*Persistent notification in Home Assistant*).
- **Tus propias acciones** (*Your own actions*), con las variables `title`, `message`,
  `message_short`, `games`, `image`, `url`, `platform`, `event_type` y `stage`.

*Reminders for single games* (recordatorios de juegos concretos) y *Departures of watched games*
(salidas de los juegos seguidos) están activados por defecto; consulta
[Lista de seguimiento](#lista-de-seguimiento). *Only games you can stream* deja fuera los juegos que
hay que instalar (los mensajes de la lista de seguimiento se envían siempre; PC Game Pass no tiene
juego en la nube). En *More options* puedes añadir condiciones (por ejemplo, solo cuando hay alguien
en casa). *Language of the notification* fija el idioma de los mensajes: English, Deutsch, Français,
Español o Italiano.
Un blueprint importado antes de 0.3 sigue funcionando; vuelve a importarlo para tener la opción de la
nube y el nombre Ubisoft+ Classics en el título. Un blueprint importado antes de 0.5 solo ofrece
inglés y alemán; vuelve a importarlo para tener los demás idiomas.

Sin el blueprint, usa tú mismo la entidad de evento como desencadenante:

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

Los ID de entidad siguen el idioma que tenía Home Assistant cuando se configuró la integración: en
una instalación en español, esta entidad es `event.game_pass_consola_novedades`.

## Lista de seguimiento

Abre un juego en el panel y pulsa *Seguir*. La lista de seguimiento está en la vista *Llegadas y
salidas* y, como lista de tareas *Lista de seguimiento*, en todos los sitios donde Home Assistant
muestra listas de tareas pendientes: marca un juego como completado cuando hayas terminado con él
(sigue en la lista y ya no envía nada), quítalo, o añade un juego escribiendo su título; se busca en
los catálogos de tus plataformas. En las demás listas, un marcador 🔖 señala un juego seguido, y una
campana 🔔, uno con recordatorio de llegada.

Un juego seguido envía:

- **Cuando llega,** para las plataformas que elijas en *Recordarme cuando llegue* (solo juegos
  anunciados): un mensaje por plataforma, una sola vez, cuando el juego ya está en Game Pass en esa
  plataforma (*Recordatorio: ya en Game Pass (Consola)*). Al elegir una plataforma, el juego pasa a la
  lista de seguimiento; después del mensaje, se queda en ella.
- **Cuando Microsoft anuncia que sale:** *Lista de seguimiento: salida de Game Pass*, con la fecha.
- **Un último aviso** poco antes de que salga: *Lista de seguimiento: últimos días en Game Pass*, con
  los días que quedan. Cuántos días antes se ajusta en el número *Lista de seguimiento: último aviso
  antes de la salida* del dispositivo *Game Pass General* (3 por defecto, 0 para ninguno). Una salida
  anunciada dentro de esos días solo recibe el último aviso. Si Microsoft cambia la fecha, vuelves a
  recibir un aviso.

Un juego que sigues cuando el panel ya muestra su salida no recibe el anuncio, solo el último aviso,
y ninguno si lo sigues dentro de los últimos días. En los juegos añadidos desde tu consola, una salida
ya conocida cuenta como nueva.

Los mensajes se envían a través del blueprint de notificación, a los mismos destinos que las demás
novedades. Una automatización que escucha la entidad *Novedades* de una plataforma y la de *Game Pass
General* envía cada mensaje una vez; solo con la entidad de *Game Pass General*, un juego que sale de
consola y de PC recibe un mensaje para ambas. Cuando ninguna automatización los enviaría, los detalles
del juego lo indican y ofrecen importar el blueprint. Un juego seguido que también está en las
novedades generales (*Added to Game Pass*, *Leaving soon*) recibe los dos mensajes.

Un juego ha llegado cuando Microsoft lo muestra como añadido recientemente para la plataforma, o en su
catálogo una vez llegada su fecha; un juego listado antes de tiempo espera a su fecha. En EA Play
decide la fecha. Poco después de una hora conocida de llegada o de salida se hace una comprobación,
así que ese día un mensaje llega como mucho con unos minutos de retraso, y lo que ocurrió mientras
Home Assistant estaba apagado se notifica en la primera comprobación. La lista de seguimiento
pertenece a la instalación de Home Assistant, no a una persona, y se conserva tras los reinicios. Los
recordatorios creados con 0.2 o 0.3 están en la lista de seguimiento después de la actualización.

### Juegos instalados

Con la [integración Xbox](https://www.home-assistant.io/integrations/xbox/) de Home Assistant
configurada y una plataforma de consola elegida, el interruptor *Lista de seguimiento: añadir los
juegos instalados* (en el dispositivo *Game Pass General*, en *Configuración*) está activado desde el
principio. Cada 15 minutos, la integración pregunta a la integración Xbox qué juegos están instalados
en tus consolas (funciona aunque la consola esté apagada) y pone en la lista de seguimiento los que
están en tus catálogos de Game Pass de consola (consola, EA Play, Ubisoft+ Classics): juegos a los que
puedes jugar ya, a punto de salir o anunciados (estos reciben el recordatorio de llegada para la
consola). Un juego cuya salida ya está anunciada cuando se añade recibe su mensaje enseguida, ya que
no lo has visto en el panel. Un juego desinstalado vuelve a salir de la lista, salvo que lo siguieras
tú; un juego que quitas de la lista no vuelve mientras esté instalado. Cuando una consola no responde,
no se quita nada. Al desactivar el interruptor se quitan de la lista los juegos añadidos, y el
interruptor sigue desactivado. Sin la integración Xbox, el interruptor no encuentra ninguna consola y
no hace nada.

**Blueprint anterior a la versión 0.4:** las automatizaciones creadas con él no envían mensajes de la
lista de seguimiento (con uno anterior a 0.2, tampoco recordatorios). Home Assistant muestra entonces
una reparación en *Configuración → Reparaciones*. Esta sustituye el archivo del blueprint por la
versión que trae la integración y recarga las automatizaciones; sus ajustes se mantienen, y los
recordatorios y los mensajes de la lista de seguimiento quedan activados. También puedes volver a
importar el blueprint tú mismo (*Configuración → Automatizaciones y escenas → Planos → ⋮ → Volver a
importar el plano*).

Sin el blueprint, usa como desencadenante `event_type: [reminder, watchlist]`. `reminder_platform`
nombra la plataforma; en la entidad de *Game Pass General*, `reminder_platforms` las enumera y
`platform_entities` asigna a cada una la entidad de novedades de su plataforma. Para la lista de
seguimiento, `stage` es `announced` o `final` (el último aviso).

## Panel de control

*Xbox Game Pass* aparece en la barra lateral en cuanto configuras la integración. Si ya añadiste por tu
cuenta un panel de Game Pass, el tuyo se queda como está y no aparece un segundo. El panel encuentra las
entidades por sí solo y tiene cinco vistas:

- **Novedades:** los juegos nuevos por plataforma con portada, fecha, géneros, valoración y juego en
  la nube. Una plataforma sin juegos nuevos va al final.
- **Llegadas y salidas:** los juegos anunciados (con *Day One*), tu
  [lista de seguimiento](#lista-de-seguimiento) y los juegos a punto de salir con los días que quedan,
  en tres columnas del mismo ancho. Las entidades de calendario *Calendario* quedan para una tarjeta de
  calendario o el calendario de Home Assistant.
- **Descubrir:** una barra a todo el ancho con los filtros de género, plataforma y nube, y debajo las
  recomendaciones que eligen, igual de anchas y en columnas, 20 por página con botones arriba y abajo
  a la derecha para recorrer todas las que coinciden. Debajo, los juegos más populares en consola y
  en PC y las estadísticas del catálogo, en tres columnas del mismo ancho.
- **Mi Xbox** (solo con la integración Xbox de Home Assistant): estado en línea, a qué estás jugando,
  gamerscore, amigos, tiempo de juego de la última semana, la consola, el espacio libre y si los
  juegos nuevos caben en ella.
- **Buscar:** todo el catálogo con texto y filtros; consulta [Búsqueda](#búsqueda). Sin la
  integración Xbox, es la cuarta vista.

Si en el panel aparece *Timeout waiting for strategy element*, la página ya estaba abierta al configurar la
integración, o se cargó mientras Home Assistant arrancaba. Recárgala una vez; cierra la app y vuelve a abrirla.

**Haz clic en un juego** (en su portada o en su título) para abrir sus detalles: un carrusel de
capturas y tráileres (con sonido, en los navegadores actuales y en las apps Companion), la
descripción completa, géneros, valoración, plataformas, los planes que incluyen el juego, tamaño,
clasificación por edad y precio en la Store, un enlace a la página de la Store y los botones *Seguir*
y *Recordarme cuando llegue*. Los detalles se obtienen al abrir un juego y se guardan durante un día,
así que no llenan la base de datos. Desliza, usa las flechas o las teclas de flecha para pasar por las
imágenes; *Cerrar*, Esc o un clic fuera los cierra. En los teléfonos, los detalles ocupan toda la
pantalla.

Las listas y los detalles marcan cada juego con el plan más pequeño que lo incluye: *desde Essential*,
*desde Premium*, *desde PC Game Pass*, *Ultimate / PC Game Pass* (en consola con Ultimate, en PC con
PC Game Pass) o *solo Ultimate*. Con Essential, las listas no muestran la etiqueta, ya que todos sus
juegos están en él. Las etiquetas tienen los colores de los planes en xbox.com, los juegos en la nube
reciben una etiqueta *Cloud* azul cielo y la valoración aparece como estrellas. En las listas, la
valoración y las plataformas tienen una línea propia bajo la fecha y los géneros, y las etiquetas otra
más; en los detalles, también los géneros, los planes y las plataformas son etiquetas. Consola, PC y
nube llevan su icono. PC Game Pass solo cuenta para los juegos que funcionan en PC: Microsoft también
da su pase a algunos juegos que la Store solo tiene para consolas. Un tráiler empieza con un toque en
su botón de reproducción y solo entonces se carga.

Un tema puede cambiar los colores con estas variables: `xgp-essential-color`, `xgp-premium-color`,
`xgp-pc-game-pass-color`, `xgp-ultimate-color`, `xgp-cloud-color` y `xgp-star-color`. En las listas,
las etiquetas son un poco más oscuras que en los detalles, para que destaquen menos;
`xgp-tag-brightness` fija cuánto (por defecto `0.8`, `1` para el color completo).

![Los detalles de un juego: tráiler y capturas, el botón Seguir y los recordatorios de llegada por plataforma, valoración, plataformas, planes, desarrollador, tamaño, clasificación por edad y descripción](https://raw.githubusercontent.com/DarthSonic/ha-game-pass/main/docs/images/details.jpg)

![En un teléfono: la lista de juegos nuevos y los detalles de un juego a pantalla completa](https://raw.githubusercontent.com/DarthSonic/ha-game-pass/main/docs/images/phone.jpg)

Las imágenes muestran la interfaz en inglés. Las vistas son del tipo *Secciones*, así que las columnas
se adaptan a la pantalla: una en un teléfono, dos en una tableta en vertical, más en monitores y
televisores.

El panel de la barra lateral no se puede editar. Para tener uno propio, desactiva *Panel en la barra
lateral* en las opciones y elige después *Configuración → Paneles de control → Añadir panel de control →
Xbox Game Pass* (en *Paneles de control de la comunidad*). Para cambiarlo, ábrelo y elige *⋮ → Editar
panel de control → Tomar el control*. Todo, salvo las listas de juegos, son tarjetas que vienen con Home
Assistant.

En YAML, el panel es:

```yaml
strategy:
  type: custom:xbox-game-pass
  # entry_id: <id>     qué entrada, si has configurado varias regiones
  # my_xbox: false     sin la vista Mi Xbox
  # max_columns: 4     máximo de columnas en pantallas anchas (Llegadas y salidas y Descubrir: tres como máximo)
  # layout: grid       listas de juegos como cuadrículas de portadas en lugar de listas
  # sponsor: false     sin el pie con los enlaces para apoyar el proyecto
  # search: false      sin la vista Buscar
```

En la parte inferior de la pantalla, cada vista tiene un pie estrecho y semitransparente con dos
pequeños enlaces para apoyar el proyecto, en GitHub Sponsors y en Ko-fi. Los botones los dibuja el
propio panel, así que no carga nada de otros sitios. La *x* oculta el pie durante 30 días;
`sponsor: false` lo quita del todo.

Con `layout: grid`, las listas se convierten en cuadrículas de portadas; aquí, la vista *Descubrir*:

![La vista Descubrir como cuadrículas de portadas: las recomendaciones a todo el ancho, 20 por página con botones para pasar de página, y debajo los juegos más populares en consola y en PC](https://raw.githubusercontent.com/DarthSonic/ha-game-pass/main/docs/images/grid.jpg)

### Tarjeta de lista de juegos

La integración trae la tarjeta que usa su panel para las listas de juegos. Puedes añadirla a cualquier
panel (*Añadir tarjeta → Xbox Game Pass games*):

```yaml
type: custom:xbox-game-pass-games
entity: sensor.game_pass_console_new_games   # cualquier sensor de esta integración con "games"
layout: list            # o grid: una cuadrícula de portadas
limit: 10               # opcional: como máximo esta cantidad de juegos
page_size: 20           # opcional: esta cantidad por página, con botones para recorrer el resto
show_platforms: true    # opcional: en qué plataformas de Game Pass está cada juego
title: New on console   # opcional
```

La tarjeta averigua por el sensor qué tipo de lista muestra (nuevos, llegan, salen, populares,
recomendaciones, o `reminders` para la lista de seguimiento); `kind:` lo fija a mano. Una tarjeta de
al menos 640 px de ancho pone la lista en columnas, tantas como quepan. Con `page_size`, la tarjeta
muestra esa cantidad de juegos a la vez y pasa páginas por el resto; para las recomendaciones, pide a
Home Assistant cada página siguiente, con los filtros tal como estén.

### Búsqueda

La vista *Buscar* encuentra juegos en los catálogos de tus plataformas: por palabras del título, del
desarrollador o del editor, y con filtros. Primero van los títulos que son el texto o empiezan por él,
después los que tienen todas las palabras en el título y luego los demás; dentro de cada grupo, el
orden es por título, valoración, últimos en Game Pass o fecha de lanzamiento, como elijas.

![La vista Buscar: un cuadro de búsqueda y el orden, los filtros elegidos Shooter y Cloud como chips, los filtros con el número de juegos que mostraría cada valor, y los juegos que coinciden, ordenados por valoración](https://raw.githubusercontent.com/DarthSonic/ha-game-pass/main/docs/images/search.jpg)

| Filtro | Valores |
|---|---|
| Plataforma | consola, PC, EA Play, Ubisoft+ Classics (las plataformas que elegiste) |
| Estado | se puede jugar ya, nuevo, salen pronto de Game Pass, próximamente |
| Suscripción | el plan más pequeño que incluye el juego, como en las etiquetas |
| Género, Editor, Desarrollador | como los nombra la Store |
| Disponible en | Xbox Series X\|S, Xbox One, PC, dispositivos portátiles (*Handheld*) |
| Año de lanzamiento, Clasificación | como los indica la Store |
| Valoración | 4,5 a 5, 4 a 4,5, 3 a 4, menos de 3, sin valoración |
| Tamaño | menos de 10 GB, 10 a 50 GB, 50 a 100 GB, 100 GB o más |
| Precio en la Store | gratis, y hasta cuatro rangos con límites redondos a partir de los precios del catálogo, en tu moneda |
| Características | Cloud, Day One, en tu lista de seguimiento |

Cada filtro admite varios valores: un juego aparece cuando tiene uno de ellos. Los filtros se acotan
entre sí, y las características tienen que cumplirse todas. Cada valor indica cuántos juegos
mostraría con los demás filtros tal como están. Los editores y los desarrolladores se ordenan por su
número de juegos, y los nombres que la Store escribe de varias formas que solo se diferencian en
mayúsculas o espacios («Ubisoft», «UBISOFT») cuentan como uno; otras variantes («Ubisoft
Entertainment») quedan aparte. Un filtro con más de doce valores muestra los doce primeros, un botón
para el resto y un cuadro para acotar la lista. Los valores elegidos aparecen encima de los
resultados, cada uno con un botón para quitarlo. Con una plataforma elegida, el estado, las fechas y
el plan son los de esa plataforma.

En pantallas anchas, los filtros están junto a los juegos; en teléfonos y tabletas, el botón
*Filtros* los abre encima de los juegos. La vista muestra 20 juegos por página. Un producto con su
propia versión para PC ocupa una fila propia, como en las demás listas. Lo que buscaste se guarda en
el navegador, así que cada dispositivo tiene su propia búsqueda. Sin la opción *Cargar los detalles de
todo el catálogo*, solo se encuentran los juegos de las listas (nuevos, llegan, salen, populares); la
vista lo indica.

La búsqueda es una tarjeta que también puedes añadir a otros paneles (*Añadir tarjeta → Xbox Game Pass
search*):

```yaml
type: custom:xbox-game-pass-search
entity: sensor.game_pass_overall_recommendations   # cualquier sensor de la entrada en la que buscar
layout: list            # o grid: una cuadrícula de portadas
title: Search           # opcional
```

**Tiempo de juego:** un ayudante *Estadísticas históricas* sobre el sensor *En el juego* de la
integración Xbox cuenta tus horas por día o por semana (*Configuración → Dispositivos y servicios →
Ayudantes → Crear ayudante → Estadísticas históricas*).

## Assist

**Blueprint:** importa *Xbox Game Pass – Assist* y crea una automatización a partir de él:

[![Abre tu instancia de Home Assistant e importa el blueprint de Assist.](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FDarthSonic%2Fha-game-pass%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fxbox_game_pass%2Fgame_pass_assist.yaml)

```
https://github.com/DarthSonic/ha-game-pass/blob/main/blueprints/automation/xbox_game_pass/game_pass_assist.yaml
```

Elige en *Platform* la plataforma sobre la que son las preguntas (por defecto, todas las tuyas) y en
*Games named in an answer* cuántos títulos nombra una respuesta. Después pregunta a Assist, por voz o
por escrito:

| Pregunta | English | Español |
|---|---|---|
| Nuevos | *What's new on Game Pass?* | *¿Qué hay de nuevo en Game Pass?* |
| Llegan | *What's coming to Game Pass?* | *¿Qué llega a Game Pass?* |
| Salen | *What's leaving Game Pass?* | *¿Qué sale de Game Pass?* |
| Un juego | *Is Starfield on Game Pass?* | *¿Está Starfield en Game Pass?* |

En español, Assist también entiende, por ejemplo, *¿Hay Starfield en Game Pass?* y *¿Hay algo nuevo
en Game Pass?*. El alemán, el francés y el italiano también funcionan, por ejemplo *Was ist neu im
Game Pass?*, *Quoi de neuf dans le Game Pass ?* o *Cosa lascia il Game Pass?*; la respuesta llega en
el idioma de tu Assist. Sobre un juego, Assist dice si está en Game Pass y en qué plataformas, o
cuándo llega o sale; para un título que no conoce, nombra otros parecidos. El blueprint funciona con
el agente de conversación integrado de Home Assistant, que se ejecuta en tu propio hardware, y también
cuando un agente de IA se encarga de todo lo demás, porque frases como estas se responden primero.
Una versión nueva del blueprint llega al volver a importarlo (*Configuración → Automatizaciones y
escenas → Planos → ⋮ → Volver a importar el plano*).

**Agentes de IA:** un agente de conversación de IA que puede controlar Home Assistant (la opción
*Assist* de su integración, por ejemplo OpenAI o Google Gemini) recibe tres herramientas de esta
integración: los juegos nuevos, los que llegan y los que salen; si un juego está en Game Pass; y
añadir un juego a la lista de seguimiento. Así puede responder preguntas más libres, como *¿Qué
shooters nuevos puedo jugar en streaming?* Las herramientas acompañan cada petición al agente y la
alargan un poco; la opción *Herramientas para agentes de IA en Assist* las desactiva. El agente
integrado no las usa. La opción solo afecta a estas tres herramientas: la lista de seguimiento también
es una lista de tareas, y si un agente la ve como tal se decide donde se exponen las entidades a
Assist (*Configuración → Asistentes de voz → Exponer*).

**Acciones** para scripts y automatizaciones, ambas con respuesta:

```yaml
action: xbox_game_pass.get_games   # list: new, coming o leaving
data:
  list: leaving
  platform: all                    # o console, pc, ea_play, ubisoft
  limit: 5
response_variable: answer          # answer.total, answer.games: title, date, exit, game_pass, plan, cloud, watched …
```

```yaml
action: xbox_game_pass.search
data:
  title: Starfield
response_variable: answer          # answer.found, answer.status, answer.game_pass; si no, answer.matches
```

Un juego con versión de consola y versión de PC es una sola entrada en ambas respuestas, con las dos
plataformas. Con varias entradas (regiones), `config_entry_id` elige una.

## Datos y privacidad

La integración solo lee datos públicos del catálogo de `catalog.gamepass.com`; no envía datos
personales y no necesita iniciar sesión. Las imágenes y los tráileres del panel se cargan en tu
navegador directamente desde los servidores de imágenes y vídeo de Microsoft. El reproductor de
tráileres ([hls.js](https://github.com/video-dev/hls.js)) viene con la integración y se carga desde tu
Home Assistant, no desde internet. Microsoft no documenta estos endpoints y pueden cambiar; si
cambian, las entidades conservan sus últimos datos y los registros indican qué falló. Con *Lista de
seguimiento: añadir los juegos instalados* activado, la lista de juegos instalados viene de la
integración Xbox de Home Assistant, que la lee con tu cuenta de Microsoft; esta integración solo la
compara con los catálogos y no la envía a ninguna parte.

Este proyecto no está afiliado a Microsoft ni cuenta con su respaldo. Xbox y Game Pass son marcas
comerciales de Microsoft. Los títulos y las imágenes de los juegos pertenecen a sus propietarios y se
muestran tal como los muestra la Store.

## Ayuda y apoyo

¿Has encontrado un error o tienes una idea? [Abre un issue](https://github.com/DarthSonic/ha-game-pass/issues)
y, si es un error, adjunta los diagnósticos (*Configuración → Dispositivos y servicios → Xbox Game
Pass → ⋮ → Descargar diagnósticos*).

Si la integración te resulta útil, puedes apoyar su desarrollo a través de
[GitHub Sponsors](https://github.com/sponsors/DarthSonic) o, sin cuenta de GitHub, en
[Ko-fi](https://ko-fi.com/darthsonic).

<!-- ha-marketplace:exclude-start -->
## Desarrollo

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-test.txt
.\run_tests.ps1
```

En Linux, ejecuta `pytest`. Las pruebas del panel necesitan Node.js. Las pruebas se ejecutan con
respuestas del catálogo grabadas en `tests/fixtures`; `python -I scripts/capture_fixtures.py tests/fixtures`
graba otras nuevas. `sideload.ps1` copia la integración y el blueprint a un Home Assistant por SSH para
probarlos antes de publicar una versión. Este README está en cinco idiomas; un cambio va a todos ellos,
y `tests/test_readme.py` falla mientras a uno le falte una sección, un enlace, una imagen, una tabla o
un bloque de código de los demás.

## Licencia

[Apache License 2.0](LICENSE). La integración incluye hls.js 1.7.5 (Apache License 2.0); consulta
[frontend/vendor](custom_components/xbox_game_pass/frontend/vendor/README.md).
<!-- ha-marketplace:exclude-end -->
