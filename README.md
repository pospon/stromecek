# Stromeček

Webové ovládání [3D RGB vánočního stromečku](https://rpishop.cz/led-karty/3186-3d-rgb-vanocni-stromecek-pro-raspberry-pi.html)
(The Pi Hut, 25 LED) na Raspberry Pi 3 Model B.

Ovládání (jen z domácí sítě, bez hesla):

- **http://10.0.0.168**: funguje všude, na iPhonu a iPadu použij tuto adresu
- http://stromecek.local a http://stromecek.lan: fungují na Macu

Umí 16 světelných režimů, ruční barvení každé LED, jas, rychlost, časovač vypnutí a denní rozvrh.
Poslední nastavení se po restartu obnoví.

## Přístup přes SSH

| | |
|---|---|
| Adresa | `stromecek.local` nebo `10.0.0.168` |
| Uživatel | `stromecek` |
| Přihlášení | jen SSH klíčem, heslo server nepřijímá |
| Klíč na Macu | `~/.ssh/raspberry_pi` (veřejná část `~/.ssh/raspberry_pi.pub`) |
| `sudo` | bez hesla, pravidlo `/etc/sudoers.d/010_stromecek-nopasswd` |

```bash
ssh -i ~/.ssh/raspberry_pi stromecek@stromecek.local
```

Soukromý klíč, heslo uživatele ani heslo k WiFi v repozitáři nejsou a nepatří sem.
Bez soukromého klíče se na Raspberry přes SSH nedostaneš, proto si ho zálohuj.

Zrušení `sudo` bez hesla (nasazení přes `deploy.sh` pak přestane fungovat):

```bash
ssh -t -i ~/.ssh/raspberry_pi stromecek@stromecek.local "sudo rm /etc/sudoers.d/010_stromecek-nopasswd"
```

## Instalace od nuly

### 1. SD karta

V Raspberry Pi Imageru vyber **Raspberry Pi 3** a **Raspberry Pi OS Lite (64-bit)**. Zápis smaže celou kartu. Nastav:

- hostname `stromecek`, uživatel `stromecek`, vlastní heslo
- WiFi v pásmu **2,4 GHz** (5 GHz tato deska neumí), země CZ
- SSH jen s veřejným klíčem, vlož obsah `~/.ssh/raspberry_pi.pub`

### 2. Stromeček

Nasaď ho na GPIO piny **při odpojeném napájení** a správným směrem podle návodu výrobce. Pak připoj zdroj.

### 3. `sudo` bez hesla

Jednou zadáš heslo z Imageru:

```bash
ssh -t -i ~/.ssh/raspberry_pi stromecek@stromecek.local "echo 'stromecek ALL=(ALL) NOPASSWD: ALL' | sudo tee /etc/sudoers.d/010_stromecek-nopasswd && sudo chmod 440 /etc/sudoers.d/010_stromecek-nopasswd"
```

Kdo má klíč `raspberry_pi`, má pak na Raspberry plná práva správce.

### 4. Pevná adresa

Na routeru Turris je adresa `10.0.0.168` rezervovaná pro MAC `b8:27:eb:4c:24:cf` (záznam `stromecek` v `/etc/config/dhcp`).
S jinou deskou je potřeba MAC v rezervaci změnit.

### 5. Nahrání aplikace z Macu

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
```

```bash
deploy/deploy.sh
```

Skript spustí testy, zkopíruje projekt na Raspberry, doinstaluje balíčky a spustí službu.
Stejným příkazem se nahrává i každá další změna.

## Provoz

```bash
ssh -i ~/.ssh/raspberry_pi stromecek@stromecek.local "systemctl status stromecek"
```

```bash
ssh -i ~/.ssh/raspberry_pi stromecek@stromecek.local "sudo journalctl -u stromecek -n 50"
```

Raspberry vypínej příkazem, ne vytažením ze zásuvky. Služba při ukončení pošle stromečku povel ke zhasnutí:

```bash
ssh -i ~/.ssh/raspberry_pi stromecek@stromecek.local "sudo poweroff"
```

Na Raspberry je aplikace v `/opt/stromecek`, nastavení v `/var/lib/stromecek/state.json`
a služba v `/etc/systemd/system/stromecek.service`.

### Když stránka neodpovídá

Službu `wifi-watch` spouští časovač každou minutu. Když router neodpovídá, obnoví spojení, při každém druhém neúspěchu
vypne a zapne WiFi čip a po deseti neúspěších Raspberry restartuje (nejdřív hodinu po startu). Počkej proto asi 3 minuty.

Když se web nevrátí:

1. Odpoj od Raspberry všechna USB zařízení, odebírají proud ze stejného zdroje jako stromeček.
2. Zkontroluj, že všechny díly stromečku drží a nic se nedotýká pinů. S díly manipuluj jen při odpojeném napájení.
3. Odpoj Raspberry na 10 sekund od napájení a zapni ho.
4. Přečti si log z doby před restartem:

```bash
ssh -i ~/.ssh/raspberry_pi stromecek@10.0.0.168 "sudo journalctl -b -1 -n 200"
```

Záznamy `wifi-watch` přibývají každou minutu. Když končí náhle, zastavilo se celé Raspberry (napájení, zkrat, karta), ne jen WiFi.

## Struktura

| Soubor | Obsah |
|---|---|
| `stromecek/effects.py` | světelné režimy |
| `stromecek/driver.py` | odesílání dat do LED (GPIO 12 data, GPIO 25 hodiny) a omezení jasu |
| `stromecek/controller.py` | smyčka 25 snímků za sekundu, časovač, rozvrh |
| `stromecek/state.py` | kontrola a ukládání nastavení |
| `stromecek/web.py`, `stromecek/static/index.html` | API a stránka |
| `deploy/` | nasazení, systemd služba a hlídání WiFi |

100 % jasu na webu odpovídá zhruba polovině možností LED (`MAX_LEVEL` v `driver.py`),
aby stromeček neoslňoval a nepřetěžoval zdroj.

## API

```bash
curl -X POST http://stromecek.local/api/state -H 'Content-Type: application/json' -d '{"effect":"candle","brightness":40,"on":true}'
```

- `GET /api/state`: celé nastavení a právě zobrazené barvy
- `POST /api/state`: změna libovolných položek (`on`, `effect`, `brightness`, `speed`, `colors`, `pixels`, `schedule`)
- `POST /api/timer`: `{"minutes": 30}`, `0` časovač zruší
- `GET /api/effects`: seznam režimů

## Testy

```bash
.venv/bin/pytest -q
```
