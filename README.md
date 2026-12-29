# MusicCast Extras for Home Assistant

[![Marketplace][marketplace-badge]][marketplace-url]
[![Validate][validate-badge]][validate-url]

Extra features for the built-in [Yamaha MusicCast](https://www.home-assistant.io/integrations/yamaha_musiccast/)
integration:

- **Media browsing that plays what you clicked**, for Server (DLNA), net radio, USB, Tidal, Qobuz,
  Deezer, Amazon Music and the other list sources, with search and "continue where you left off".
- **Search box** on MusicCast players.
- **Title, artist, cover, duration and seeking** for media pushed from Home Assistant
  media sources that provide metadata (e.g. [Radio Nowy Świat](https://github.com/adorobis/ha-nowyswiat)).
- **Resume after a Home Assistant restart, and when a speaker switched off mid-episode is
  switched on again**, for such media.
- **A queue for such media** (e.g. podcast episodes): Play next / Add to queue, and the next
  episode starts when one ends.
- **The device's own lists in the media browser**: play queue, recently played, MusicCast playlists,
  tuner presets.
- **Play next / Add to queue** for tracks and folders from the device's sources, right in the media
  browser.
- **Seeking in streaming services and media servers** where the speaker allows it.
- **CD control**: play, pause, stop, skip and track info when a zone plays the CD.
- **Entities for what each device supports**: signal info, Wi-Fi signal, tuner station and
  RDS/DAB text, the preset playing now (by number or name, recalls the one you pick), alarm, scenes, balance, volume in dB, Surround:AI, Auro-3D, HDMI outputs,
  speaker pattern, firmware updates, restart, IP address, connection type, MAC address.
- **"Visit" link** on each MusicCast device page, to the device's own web page: the advanced
  "Web Setup" (`/Setup/`) where the device serves one (AV receivers), else the basic settings
  page at its IP address. Checked per device when the integration starts.

Everything is detected per device from what it reports (`system/getFeatures` and its
status), not from a list of models: a device only gets the entities and folders it supports.

It does not replace the MusicCast integration: it adds to it, so you keep getting
Home Assistant's own MusicCast updates. [Po polsku ↓](#po-polsku)

## Features

### Browsing that plays what you clicked

The core integration's browse IDs only say "item *n* at menu level *m*". The speaker has a single
menu cursor, and the media browser re-opens parent folders for its header and back button, so the
cursor can end up on a different list than the one on screen. Then the wrong folder, album or
track plays. The core integration also doesn't list Tidal at all.

MusicCast Extras gives every item an ID with its **full path** from the source's root menu (and
search text, if any). Before every browse or play it walks the speaker's cursor to exactly that
list and waits for the speaker to get there. This covers every list source the core integration
browses (**Server** / DLNA media servers, **net radio**, **USB**, Qobuz, Deezer, Amazon Music,
Napster, Juke, …) plus **Tidal**, on the devices that have them.

- Browse folders, playlists, albums (all sort orders), artists, stations, …
- **Search** the source you are in from the media browser's search box (sources whose menu has a
  search entry, e.g. Tidal, Qobuz, Deezer, net radio).
- **Continue: <list>**: the list you last played from, at the top of that source's folder. The
  player card's *Browse media* opens it directly while the speaker is on that source, with
  **Library (all sources)**, **Up one level** and **Previous page** entries.
- Dashboard link to the last list of a source:
  `/media-browser/<entity_id>/music%2Cmctidal%3A<source>%3A%40last%3A0`
  (e.g. `<source>` = `tidal` or `server`).
- Tidal covers are loaded over HTTPS, so they also show when Home Assistant is served over HTTPS.

### Search

MusicCast players get the *search* feature. Searching in a source's folder searches that source
(if its menu has a search entry); searching inside a media source folder uses that source's
search, if it has one. Outside a folder, the source the player is on is searched.

### Pushed media with title, cover and seeking

When Home Assistant plays a URL on MusicCast, the core integration sends it to the speaker's
DLNA renderer titled "HomeAssistant", without cover or duration, and the speaker can't seek in it.

For media sources that publish metadata (see [For developers](#for-developers)), MusicCast Extras
instead sends:

- **title, artist, album and cover**, shown on the speaker, in the MusicCast app and in Home Assistant;
- **duration**, so Home Assistant shows a progress bar;
- **seeking**: drag the progress bar.

If the speaker rejects the metadata, the item still plays the core way.

### Seeking in streaming services and media servers

The core integration offers no seeking for what a speaker plays itself (Tidal, Qobuz, Deezer, a
media server, USB, ...). MusicCast Extras offers it whenever the speaker reports that the track
playing allows it, whatever the source. Whether it does depends on the model and source: on a
WX-021 and an RX-A8A (API 2.17) Tidal and media servers can be seeked, on a CD-NT670D (API 2.08)
Tidal can't, nor can the MusicCast app seek there.

For media-server tracks some speakers report no duration. Then Home Assistant shows no progress
bar, but the `media_player.media_seek` action (e.g. in an automation or script) still works.

### Readable titles from internet radio

Some internet radio stations send HTML entities in the stream title, and the device passes them
on, so the player showed e.g. "Bielszy odcie&#324; bluesa". Title, artist and album are decoded
("Bielszy odcień bluesa", "&amp;" becomes "&").

### A party mode switch that shows the right state

The MusicCast integration reads party mode from each zone, so a zone that party mode doesn't
include (e.g. Zone 4 of an RX-A8A) made the switch show "off" while party mode was on, and it
could not be turned off from Home Assistant. The switch now shows what the receiver itself
reports.

### Resume after a Home Assistant restart

A restart cuts the speaker's connection to Home Assistant. It plays on from its buffer (about
1.5 minutes) and then stops, and the Play button can't restart such a stream. MusicCast Extras
remembers what each speaker was playing and where (saved every 30 s), and:

- right after Home Assistant starts, pushes the stream again on speakers that are still playing
  it, at their live position (a gap of a second or two);
- resumes speakers that stopped less than 10 minutes ago, unless you stopped or paused them yourself;
- **Play** in Home Assistant on a stopped speaker resumes at the saved position.

### Resume after switching a speaker off and on

A speaker switched off while it plays such media, and switched on again within 12 hours on the
Server input, gets it pushed again at the saved position. It doesn't matter how it is switched on
(Home Assistant, the remote, the MusicCast app). The speaker can't do this itself: its own
auto-play replays the last item it browsed on a media server, not media pushed to it. A speaker
switched on to another input, or one you paused or stopped before switching it off, is left alone.
On a receiver, the zone that was switched off is the one that resumes.

While the push runs (a few seconds) the player has the attribute `resuming: true`. Automations
that react to a speaker being switched on, e.g. by recalling a preset, can skip it:

```yaml
conditions:
  - condition: template
    value_template: "{{ not state_attr(trigger.entity_id, 'resuming') }}"
```

### The device's own lists in the media browser

At the top of a MusicCast player's media browser, next to the inputs:

- **Play queue**: what the device plays next, with the current track marked ▶. Click an entry to
  play it (`netusb/managePlayQueue?type=play`).
- **Recently played**: the device's playback history across all network sources (radio
  stations, Tidal tracks, …). Click to play it again (`netusb/recallRecentItem`).
- **MusicCast playlists**: the five playlists you build in the MusicCast app. Play a whole
  playlist or start at a track (`netusb/manageMcPlaylist`).
- **Tuner presets**: the stations stored in the device, per band (FM, DAB, AM) or as one list,
  as the device organises them, with RDS/DAB names (`tuner/recallPreset`).

Each folder only appears on devices that report the function (`recent_info`, `mc_playlist`, a
tuner input).

### CD

While a zone plays the **CD** input, its media player gets play, pause, stop, next and previous
(the core integration only offers them for network sources), shows the track title, artist,
album, position and length, and the device gets an **Eject CD** button (`cd/toggleTray`).

### Entities

Created when the device reports the function, directly on the existing MusicCast device (or zone
device), next to its own entities. Their entity IDs follow the device name, e.g.
`sensor.living_room_wi_fi_signal`.

| Entity | Type | Created when the device reports | API |
| --- | --- | --- | --- |
| Audio format, Sample rate, Bit depth, Bitrate, Signal error | sensor (one per parameter, per zone) | `signal_info`; only the parameters the zone returns | `<zone>/getSignalInfo` |
| IP address (attributes: DHCP, subnet mask, gateway, DNS, IPv6, `web_settings` and `web_setup` URLs, network name) | sensor, diagnostic | always | `system/getNetworkStatus` |
| Connection (wired, Wi-Fi, Wireless Direct, MusicCast extend; SSID and channel attributes on Wi-Fi) | sensor, diagnostic | always | `system/getNetworkStatus` |
| MAC address (of the interface in use; all MACs as attributes) | sensor, diagnostic, disabled by default | always | `system/getNetworkStatus` |
| Wi-Fi signal (%, with SSID and channel attributes) | sensor | a Wi-Fi connection | `system/getNetworkStatus` |
| Tuner band, Tuner station, Tuner text (RDS radio text / DAB DLS; station attributes: ensemble, bit rate, quality) | sensor | a tuner (`fm`/`am`/`dab`, text with `rds`/`dab`) | `tuner/getPlayInfo` |
| Preset (number of the preset the zone plays now, 0 if none; attribute `preset_name`; setting a number recalls that preset: the tuner preset of the current band while the zone plays the tuner, else the network/USB preset, 0 does nothing). The device does not report which preset was recalled: for network sources (net radio, media server, streaming) the preset with the same input and the name of the station, album or track playing is taken, the lowest number if several match; for the tuner the device's own preset number | number (per zone, box) | network/USB inputs or a tuner | `netusb/recallPreset`, `tuner/recallPreset`; reads the core integration's play and preset info and `tuner/getPlayInfo` |
| Preset name (the network/USB presets by name, as stored on the device; a name stored twice for one input is listed once; unknown while none plays; attribute `preset_number`; selecting one recalls it) | select (per zone) | network/USB inputs | `netusb/recallPreset` |
| Scene 1 … *n* | button (per zone) | `scene`, `scene_num` | `<zone>/recallScene` |
| Balance | number (per zone, device's range) | `balance` | `<zone>/setBalance` |
| Volume (dB) | number (per zone, device's range) | `actual_volume` in dB mode | `<zone>/setActualVolume` |
| Audio delay (0–100 ms; delays the zone's sound, to play in time with another room) | number (Zone 2 and 3) | the zone's setting in the receiver's Web Setup (`/Setup/`) | XML API: `Sound_Video/Audio_Delay` |
| Surround:AI, Adaptive DSP level, Mono | switch (per zone) | `surround_ai`, `adaptive_dsp_level`, `mono` | `<zone>/setSurroundAI`, `setAdaptiveDspLevel`, `setMono` |
| Auro-3D listening mode, Auro-Matic preset, Auro-Matic strength | select / number | Auro-3D in the zone status | `<zone>/setAuro3dListeningMode`, `setAuroMaticPreset`, `setAuroMaticStrength` |
| HDMI out 1 … 3 | switch | `hdmi_out_1` … `hdmi_out_3` | `system/setHdmiOut<n>` |
| Speaker pattern | select (1 … *n*) | `speaker_pattern`, `speaker_pattern_num` | `system/setSpeakerPattern` |
| Alarm (on/off) | switch | clock `alarm` or `multi_alarm` | `clock/setAlarmSettings` |
| Alarm time, Alarm source, Alarm volume, Alarm enabled, Alarm beep, Alarm snooze | time / select / number / switch | clock `alarm` (single alarm), `snooze` | `clock/setAlarmSettings` |
| Alarm 1 … *n* (time, days, source, volume as attributes) | sensor, read-only | clock `multi_alarm` | `clock/getSettings` |
| Firmware (installed version, and whether there is a newer one) | update | the device answers the check | `system/isNewFirmwareAvailable`, `getDeviceInfo` |
| Restart, Restart network module | button | `system_reboot`, `network_reboot` | `system/requestSystemReboot`, `requestNetworkReboot` |

Some of these are also built into newer aiomusiccast versions: Surround:AI and the speaker
pattern since 0.16.0; HDMI out, balance, volume (dB), adaptive DSP level, mono and the Auro-3D
settings since 0.17.0. Once Home Assistant ships such a version, its Yamaha MusicCast integration
creates these entities itself (the speaker pattern options are then named `pattern_1` …
`pattern_n`, and the volume in dB has no unit). MusicCast Extras then
stops creating its own and gives their entity IDs, names, icons and areas to the core entities,
so automations and dashboards keep working.

The same goes for Audio format, Wi-Fi signal and the "Visit" link, which are proposed for the
Yamaha MusicCast integration itself. Its Wi-Fi signal sensor is disabled by default; if you used the
one of MusicCast Extras, it is enabled for you and shows values after about half a minute. It has
no SSID and channel attributes; the Connection sensor has them.

The Firmware entity shows devices with newer firmware in Settings → Updates, checked every 6 hours.
The device only says that there is an update, not which version, so the latest version reads
"newer than 2.12". Install it in the MusicCast app or from the device's own menu: there is no
documented request for that, so the entity has no Install button.

The Yamaha Extended Control API can restart a device or only its network module, which handles
streaming, MusicCast and DLNA. Restarting the network module helps when streaming hangs while
the amplifier itself still works.

The values are read every minute and a few seconds after the device reports a change (the core
integration's push updates), so changes made on the device or in the MusicCast app show up
quickly. A device that is offline when the integration starts, or a MusicCast device added
later, gets its entities as soon as the Yamaha MusicCast integration has set it up, without
reloading MusicCast Extras. When a MusicCast device is removed or its entry unloaded, its extra
entities go with it.

### Play next / Add to queue

Home Assistant's media browser only *plays* what you click; it has no Play next / Add to queue
menu. So every list with tracks (an album, a playlist, a folder on a media server, …) of the
device's list sources gets extra entries at the top:

- **Click: ▶ Play now (tap to change)**: tap it to switch what clicking a track does, cycling
  through **▶ Play now**, **⏭ Play next** and **➕ Add to queue**. The mode is remembered per
  player (until Home Assistant restarts), so you can add several tracks in a row.
- **⏭ Play this folder next** and **➕ Add this folder to the queue**: queue the whole album or
  playlist.

Behind it is the call the MusicCast app uses (`netusb/manageList` with `play_next` /
`add_to_queue`). The **Play queue** folder shows the result.

The same is available to automations and scripts through `media_player.play_media` with
`enqueue`, using an item ID from the media browser:

```yaml
action: media_player.play_media
target:
  entity_id: media_player.living_room
data:
  media_content_id: "<id of a track or folder from the media browser>"
  media_content_type: music
  enqueue: next   # or: add
```

For items of media sources, see the next section.

### A queue for podcasts and other media-source items

The device's play queue only takes items of its own lists. Items from Home Assistant media sources
(for example the episodes of [Radio Nowy Świat](https://github.com/adorobis/ha-nowyswiat) or
[Radio 357](https://github.com/adorobis/ha-radio357)) are pushed to the speaker one at a time, so
MusicCast Extras keeps a queue for them in Home Assistant, per speaker:

- Folders of a media source with metadata get the same entries on top as the device's lists:
  **Click: …**, **⏭ Play this folder next**, **➕ Add this folder to the queue**, and
  **📋 Media queue (N)** once something is queued. Live streams can't be queued (they never end), and
  items your account can't play are skipped.
- When an episode **plays to its end**, the next one starts (with a gap of a second or two). A
  stop in the middle of an episode does not move on. **Next** on the player card skips to the
  next queued item.
- If nothing of the queue is playing, adding to it starts playing right away.
- **📋 Media queue** is also at the top of the player's media browser (next to the device's own
  *Play queue*) while something is queued or a pushed item plays; the browser then opens there
  instead of in the last played list. It shows what plays now (▶) and what comes next. Click an
  item to play from there (the items before it are dropped), or **🗑 Clear the queue**. The queue
  survives a Home Assistant restart.
- `media_player.play_media` with `enqueue: next` / `add` and a media-source item ID queues it.

Which items qualify is decided by the media source: it must register a metadata provider (see
[For developers](#for-developers)), since the end of an item is told by its duration.

### Known limits

- **Several alarms** (`multi_alarm`, e.g. TSX-N237D): only the overall on/off switch can be
  changed; the individual alarms are shown read-only, because the format to change them is not
  documented.
- **YPAO volume** (`ypao_volume`) is not included: the device does not report its current state.

## Requirements

- Home Assistant 2026.11 or newer, with the Yamaha MusicCast integration set up.
- Tidal browsing: a MusicCast device with Tidal signed in (in the MusicCast app).

## Installation

### Marketplace (recommended)

Install it from the Home Assistant **Marketplace** as a custom repository:

1. Settings → **Marketplace**. Adding custom repositories needs the Marketplace to be connected
   to GitHub; it asks for that the first time.
2. ⋮ → **Custom repositories** → add `https://github.com/adorobis/ha-musiccast-extras`, type
   **Integration**.
3. Open **MusicCast Extras**, **Download** it and restart Home Assistant.
4. Settings → Devices & services → **Add integration** → **MusicCast Extras** → Submit.

Or open the repository in your Marketplace directly:

[![Open in your Home Assistant Marketplace][my-badge]][my-url]

Updates then show up in Home Assistant like any other update. Restart Home Assistant after
installing or updating, before using the new version.

### Manual

Copy `custom_components/musiccast_extras` into `config/custom_components/`, restart, then add the
integration as above.

## Removal

1. Settings → Devices & services → **MusicCast Extras** → ⋮ → **Delete**. This removes the extra
   entities and undoes the changes to the MusicCast media players right away, without a restart.
   The Yamaha MusicCast integration and its devices stay as they are.
2. To remove the files too: Settings → **Marketplace** → **MusicCast Extras** → ⋮ → **Remove**
   (or delete `config/custom_components/musiccast_extras` after a manual install), then restart
   Home Assistant.

What MusicCast Extras remembers (last played lists, positions of pushed media, the media queue)
is kept in `.storage/musiccast_extras.*`; delete those files if you won't install it again.

## How it works, and what if Home Assistant changes

MusicCast Extras replaces a few methods of the core MusicCast media player at runtime
([`patch.py`](custom_components/musiccast_extras/patch.py)). Before doing so it checks that
everything it relies on exists. If a Home Assistant update changes the MusicCast integration,
the extras **stay off** and a repair issue says what is missing, while MusicCast itself keeps
working. A weekly CI job runs the same check against the newest Home Assistant release.

## For developers

A media source can provide metadata by registering an async function:

```python
hass.data.setdefault("media_info_providers", {})[DOMAIN] = async_media_info

async def async_media_info(hass, media_content_id: str) -> dict | None:
    # None if the id isn't yours or there is no metadata
    return {
        "title": "Episode 12",
        "artist": "Host name",            # optional
        "album": "Show",                  # optional
        "image": "/api/my_source/cover",  # optional; path on HA or absolute URL
        "duration": 3540.9,               # seconds, optional
        "size": 141636480,                # bytes, optional
        "mime": "audio/mpeg",
        "seekable": True,                 # the server honours HTTP Range requests
    }
```

The speaker fetches the image itself, without Home Assistant credentials, so the image URL
must not require authentication.

### Tests

The tests set up the core Yamaha MusicCast integration with aiomusiccast's device mocked,
and a fake device API (`tests/conftest.py`) that answers from the JSON fixtures in
`tests/fixtures` and records every request, so they run without any MusicCast device:

```bash
python3.14 -m venv .venv && . .venv/bin/activate
pip install -r requirements_test.txt
pip install $(python scripts/ha_requirements.py)
pytest --cov
```

After a change to what the entities show, update the snapshots with
`pytest --snapshot-update` and review the diff of `tests/snapshots`.

## Notes

- Some settings use API calls that are newer than the published Yamaha specification (Surround:AI,
  Auro-3D, adaptive DSP level, mono, playlists). Their names were checked against the devices, but
  if a setting does not take on your device, please open an issue.
- Zones of one receiver share a single network player (DLNA renderer), so pushed media and its
  resume point are per device, not per zone.
- Tested with Home Assistant 2026.11 and aiomusiccast 0.15.0.

## Troubleshooting

- **Diagnostics:** Settings → Devices & services → **MusicCast Extras** → ⋮ → **Download
  diagnostics** gives what each device reports (its features and last data) and what is kept for
  it, with network details, MAC addresses, serial numbers and media IDs removed. Attach it to an
  issue.
- **Debug log:**

  ```yaml
  logger:
    logs:
      custom_components.musiccast_extras: debug
  ```

---

## Po polsku

Dodatki do wbudowanej integracji Yamaha MusicCast:

- **Przeglądanie mediów, które zawsze gra to, co kliknięto**: Server (serwery DLNA), radio
  internetowe, USB, Tidal, Qobuz, Deezer, Amazon Music i pozostałe źródła z listami, z
  wyszukiwaniem i pozycją „Continue” z ostatnio odtwarzaną listą.
- **Wyszukiwarka** na odtwarzaczach MusicCast.
- **Czytelne tytuły z radia internetowego**: encje HTML, które niektóre stacje wysyłają w
  tytule strumienia („Bielszy odcie&#324; bluesa”), są zamieniane na litery w tytule,
  wykonawcy i albumie.
- **Przełącznik Party Mode pokazuje prawdziwy stan** amplitunera, więc da się nim też wyłączyć
  tryb party.
- **Tytuł, wykonawca, okładka, czas trwania i przewijanie** dla mediów wysyłanych z Home Assistant
  przez źródła z metadanymi, np. [Radio Nowy Świat](https://github.com/adorobis/ha-nowyswiat).
- **Wznawianie po restarcie Home Assistant**: od razu, od bieżącego miejsca. Także po wyłączeniu
  głośnika w trakcie odcinka i ponownym włączeniu (w ciągu 12 h, na wejściu Server). W tym czasie
  odtwarzacz ma atrybut `resuming: true`, żeby automatyzacje reagujące na włączenie mogły go pominąć.
- **Własne listy urządzenia w przeglądarce mediów**: kolejka odtwarzania, ostatnio odtwarzane,
  playlisty MusicCast, zapisane stacje tunera.
- **Odtwórz następne / Dodaj do kolejki** dla utworów i folderów ze źródeł urządzenia: wpisy na
  górze folderu („⏭ Play this folder next”, „➕ Add this folder to the queue”) oraz przełącznik
  „Click: …”, który zmienia działanie kliknięcia utworu (odtwórz / następny / do kolejki).
- **Kolejka dla podcastów** i innych pozycji ze źródeł mediów z metadanymi (np. Radio Nowy Świat,
  Radio 357): te same wpisy na górze folderów z odcinkami oraz „📋 Media queue”, widoczne też na
  najwyższym poziomie przeglądarki mediów odtwarzacza (co gra teraz i co dalej). Kolejka jest trzymana w
  HA dla każdego głośnika. Gdy odcinek dojdzie do końca, startuje następny, a przycisk „Następny”
  przeskakuje do kolejnej pozycji. Kolejka przetrwa restart HA.
- **Przewijanie w serwisach streamingowych i na serwerach mediów** (Tidal, Qobuz, Deezer, Server,
  USB…), gdy głośnik na to pozwala; zależy to od modelu (np. WX-021 i RX-A8A tak, CD-NT670D nie dla
  Tidala). Jeśli głośnik nie podaje czasu trwania (niektóre serwery mediów), nie ma paska postępu,
  ale akcja `media_player.media_seek` działa.
- **Sterowanie CD**: odtwarzanie, pauza, stop, przewijanie utworów i informacje o płycie.
- **Encje dla funkcji obsługiwanych przez urządzenie**: parametry sygnału (osobno format,
  częstotliwość, rozdzielczość, przepływność), sygnał Wi-Fi, stacja tunera i tekst RDS/DAB, aktualnie grany preset jako numer (0, gdy nic nie pasuje) i jako lista nazw – wybór wywołuje preset na urządzeniu, budzik,
  sceny, balans, głośność w dB, Surround:AI, Auro-3D, wyjścia HDMI, konfiguracja głośników,
  przyciski restartu, adres IP, rodzaj połączenia, adres MAC.
- **Informacja o nowym oprogramowaniu urządzenia** w Ustawienia → Aktualizacje, sprawdzana co 6
  godzin. Urządzenie nie podaje numeru nowej wersji, a instaluje się ją w aplikacji MusicCast lub
  z menu urządzenia.
- **Link „Odwiedź”** na stronie każdego urządzenia MusicCast, do jego strony WWW: zaawansowane
  „Web Setup” (`/Setup/`), jeśli urządzenie ją ma (amplitunery AV), w przeciwnym razie podstawowe
  ustawienia pod adresem IP. Sprawdzane osobno dla każdego urządzenia przy starcie integracji.

Wszystko jest wykrywane osobno dla każdego urządzenia, na podstawie tego, co ono zgłasza, a nie z
listy modeli.
Nowe encje pojawiają się bezpośrednio na istniejących urządzeniach MusicCast (i strefach), obok
ich własnych encji.

Instalacja: Ustawienia → **Marketplace** (przy pierwszym dodawaniu repozytorium trzeba
połączyć Marketplace z GitHubem) → ⋮ → *Custom repositories* →
`https://github.com/adorobis/ha-musiccast-extras` (typ *Integration*) → pobierz **MusicCast Extras**
→ restart HA → Ustawienia → Urządzenia i usługi → *Dodaj integrację* → **MusicCast Extras**.
Po każdej instalacji i aktualizacji zrestartuj HA, zanim zaczniesz używać nowej wersji.

Urządzenie, które było wyłączone przy starcie HA (albo dodane później), dostaje swoje encje, gdy
tylko integracja Yamaha MusicCast je skonfiguruje, bez przeładowania MusicCast Extras.

Usunięcie: Ustawienia → Urządzenia i usługi → **MusicCast Extras** → ⋮ → *Usuń*. Encje dodatku
znikają, a odtwarzacze MusicCast wracają do zwykłego działania od razu, bez restartu. Pliki usuwa
się w Marketplace (⋮ → *Remove*), a potem restartuje HA. Zapamiętane dane (ostatnie listy, pozycje,
kolejka) są w `.storage/musiccast_extras.*`.

Diagnostyka: Ustawienia → Urządzenia i usługi → **MusicCast Extras** → ⋮ → *Pobierz diagnostykę*
(bez adresów IP i MAC, nazw sieci, numerów seryjnych i identyfikatorów mediów).

Dodatek nie zastępuje integracji MusicCast, tylko ją rozszerza. Jeśli aktualizacja Home Assistant
zmieni integrację MusicCast, dodatki się wyłączą (z komunikatem w naprawach), a sam MusicCast będzie
działał dalej.

## License

[MIT](LICENSE)

This project is not affiliated with or endorsed by Yamaha. Yamaha, MusicCast and their logos are
trademarks of Yamaha Corporation; the license does not cover the images in the `brand` folder.

[marketplace-badge]: https://img.shields.io/badge/Marketplace-custom%20repository-41BDF5.svg
[marketplace-url]: https://www.home-assistant.io/integrations/marketplace
[validate-badge]: https://github.com/adorobis/ha-musiccast-extras/actions/workflows/validate.yml/badge.svg
[validate-url]: https://github.com/adorobis/ha-musiccast-extras/actions/workflows/validate.yml
[my-badge]: https://my.home-assistant.io/badges/marketplace_repository.svg
[my-url]: https://my.home-assistant.io/redirect/marketplace_repository/?owner=adorobis&repository=ha-musiccast-extras&category=integration
