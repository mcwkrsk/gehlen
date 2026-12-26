# Gehlen

[English](README.md) | **Deutsch** | [Русский](README.ru.md)

Gehlen (interner Paketname: `schat`) — ein Messenger über Tor für kleine
Gruppen mit informationstheoretisch vertraulichem Nachrichteninhalt.

Jeder Nachrichtenblock wird mit dem Vernam-Cipher (One-Time Pad) aus einem
vorab geteilten, niemals wiederverwendeten Zufallspool verschlüsselt und mit
einem Carter–Wegman-One-Time-MAC aus demselben Pool authentifiziert. Es gibt
**keinen** gemeinsamen Gruppenschlüssel: Eine Gruppennachricht wird separat
unter dem paarweisen Pool mit jedem Empfänger verschlüsselt und an dessen
eigenen Knoten geliefert — dieselbe Topologie wie bei Cwtch, hier als eigen-
ständige, prüfbare Implementierung der OTP-Schicht.

> **Status: Produktionsanwendung 1.1.0** (GUI + CLI, paketierte Builds;
> Binaries nicht Authenticode-signiert, kein externes Audit). Die
> *Inhalts*-Kryptographie ist informationstheoretisch unter expliziten
> Annahmen (ehrliche Entropie, physische Schlüsselzeremonie,
> unkompromittierte Endpunkte). Das System als Ganzes ist **nicht**
> „unbrechbar": Metadaten, kompromittierte Endpunkte und Insider-Lecks
> bleiben. Lesen Sie [SECURITY.md](SECURITY.md) und
> [docs/THREAT_MODEL.md](docs/THREAT_MODEL.md).

## Funktionen

- **Vernam-Cipher (One-Time Pad)** für jeden Block, Padding auf feste Größe.
- **Carter–Wegman-One-Time-MAC** aus demselben Einweg-Pool.
- **Strikt einmalige Pools**: Der Cursor wird persistiert, *bevor* ein
  Segment ausgegeben wird; verbrauchte Bytes werden genullt, Replays
  abgelehnt, Lücken aus verlorenen Nachrichten werden verbrannt.
- **Anti-Rollback-Speicher**: Pool-Dateien sind unter einem Master-Key
  verschlüsselt, der *außerhalb* des Token-Verzeichnisses liegt (unter
  Windows DPAPI-versiegelt); ein externer, MAC-geschützter Anker und ein
  OS-gestützter monotoner Zähler (Registrierung unter Windows, XDG-Datei
  unter Linux) fixieren Cursor-Maxima. Das Wiederherstellen alter
  Token-Kopien wird beim Laden abgelehnt; eine einzelne Verzeichnis-Kopie
  lässt sich nicht einmal entschlüsseln.
- **Richtungsgebundene Paar-Pools** pro Beziehung plus `renew`-Reserve für
  automatisierte Pool-Erneuerung. Erneuerung verbraucht vorab geteilte
  Entropie und kann nicht ewig laufen (Entropieerhaltung).
- **Gruppen ohne Gruppenschlüssel**: 6 Personen = 15 Paar-Beziehungen,
  30 gerichtete Nachrichten-Pools, 15 Zeremonien.
- **Tor-Transport**: Knoten lauschen nur auf Loopback; erreichbar über eine
  Hidden Service, `.onion`-Ziele über SOCKS5. Die Anwendung findet/startet
  ein System-`tor` oder das gebündelte (`scripts/fetch_tor.py`), erzeugt
  die torrc und liest die Onion-Adresse. Ein echter Austausch über zwei
  Hidden Services ist per `scripts/onion_e2e.py` verifiziert.
- **Desktop-Anwendung**: Tkinter-GUI (`gehlen gui` / `schat gui`) mit
  Kontakten, Gruppenchat, Verlauf, Dateiübertragung (in OTP-Segmente
  gechunkt), Zeremonie-Assistent, Knoten-/Tor-Steuerung. Dieselben Befehle
  per CLI.
- **Zuverlässigkeit und UX** (seit 1.1.0): persistente Outbox mit Retry,
  lange Nachrichten in Chunks, benannte Gruppen, Verlaufssuche/Pin/TTL/
  ungelesen, Pool-Budgetbericht und Zeremonien-Planer, Peer-Ping und
  Widerruf, SHA-256-V2-Dateien mit persistentem Transferstatus.
- **Keine Laufzeit-Abhängigkeiten**: nur Python ≥ 3.11 Standardbibliothek
  (PyInstaller wird nur zum *Bauen* benötigt).

## Schnellstart

Demo ohne Installation (aus dem Repo-Root):

```bash
python examples/demo.py
```

Installation und Start:

```bash
pip install -e .
gehlen --version
gehlen gui            # oder: schat gui
```

Anwendung paketieren (Tor wird *schlank* gebündelt — nur das Binary):

```bash
pip install pyinstaller
python scripts/fetch_tor.py
python scripts/build_app.py            # dist/gehlen/
python scripts/build_app.py --mode zipapp   # dist/gehlen.pyz (47 KB)
```

Zwei Token + Chat über lokales TCP (Testen):

```bash
gehlen init --dir token-alice --name Alice
gehlen init --dir token-bob   --name Bob
```

```bash
# Terminal A
gehlen ceremony-host --dir token-alice --port 7801
# Terminal B
gehlen ceremony-guest --dir token-bob --host 127.0.0.1 --port 7801
```

Beide Terminals zeigen einen 8-stelligen SAS-Code. Vergleichen Sie die
Codes auf beiden Tokens und geben Sie jeweils den Code des anderen Tokens ein.

```bash
# Terminal B — Bobs Knoten
gehlen serve --dir token-bob --listen 127.0.0.1:7778
# Terminal A
gehlen address --dir token-alice --peer Bob --value 127.0.0.1:7778
gehlen send --dir token-alice --peer Bob --message "hello Bob"
gehlen inbox --dir token-bob
```

Über Tor: `tor` mit Hidden Service vor `gehlen serve` starten (torrc-
Snippet in [docs/TOR.md](docs/TOR.md) oder generieren mit `gehlen torrc …`),
die `.onion`-Adresse des Peers eintragen und mit `--socks 127.0.0.1:9050`
senden:

```bash
gehlen send --dir token-alice --peer Bob --message "hello via Tor" --socks 127.0.0.1:9050
gehlen group-send --dir token-alice --message "hi all" --socks 127.0.0.1:9050
gehlen renew --dir token-alice --peer Bob --socks 127.0.0.1:9050
```

## Pool-Größen

Jede Nachricht kostet einen Stride (`block_size + 32` Bytes Pad), auch eine
kurze Begrüßung. Bei Block 4096 B und einem Jahr Traffic pro Peer:
5 Nachrichten/Tag ≈ 7,5 MB Pad pro Richtung; 20/Tag ≈ 30 MB; 100/Tag ≈ 150 MB.
Formeln und Reserve-Kosten: [docs/KEY_CEREMONY.md](docs/KEY_CEREMONY.md).
Die Zeremonie-Defaults (`--blocks 128`) sind Demo-Maßstab.

## Projektstruktur

```
src/schat/
  crypto.py      Vernam-XOR, Block-Codec, One-Time-MAC
  pool.py        Einweg-Pools, monotone Cursor
  anchor.py      externer Anti-Rollback-Anker
  counter.py     pluggable monotonic counter (Registry / XDG-Datei / In-Memory)
  dpapi.py       DPAPI-Versiegelung des Master-Keys (Windows)
  token.py       Token: Identität, Peers, Pools, Verlauf, Lock
  protocol.py    Envelopes (Verschlüsselung, Replay-/Gap-Semantik)
  ceremony.py    paarweise Schlüsselzeremonie
  renewal.py     Pool-Erneuerung aus der Reserve
  transport.py   Frames, TCP/SOCKS5-Tor, Onion-Validierung
  tor_manager.py Tor-Erkennung, torrc-Erzeugung, Prozess, Onion-Adresse
  node.py        Server + Senden (Text/Dateien/Gruppen)
  gui.py         Desktop-Anwendung (Tkinter)
  cli.py         Kommandozeilenoberfläche
docs/            ARCHITECTURE / PROTOCOL / KEY_CEREMONY / TOR / THREAT_MODEL (EN)
tests/           unittest-Suite
examples/        lauffähige Demo
scripts/         fetch_tor / onion_e2e / build_app / make_release
```

## Entwicklung

```bash
pip install -e .
python -m unittest discover -s tests -v
python examples/demo.py
```

## Sicherheit in Kürze

**Per Konstruktion garantiert** (unter der Annahme wirklich zufälliger,
geheimer, niemals wiederverwendeter Pools — genau dafür existieren
Zeremonie und Pool-Code): Ein passiver Beobachter, der alle Ciphertexte
für immer aufzeichnet, erfährt nichts über Klartexte außer der
Blockgrößenklasse; Integrität liefert der One-Time-MAC.

**Nicht garantiert**: Metadaten (wer mit wem, wann) bleiben für
Netzbeobachter trotz Tor sichtbar; ein kompromittierter Endpunkt oder ein
Gruppenmitglied kann Klartexte immer leaken; das Löschen des
OS-Zähler-Namespaces schaltet diese Schicht ab (Peer-Cursor und zuletzt
ein Hardware-Zähler bleiben der Rückhalt); RNG und Hardware werden
vertraut. Vollständige Analyse: [docs/THREAT_MODEL.md](docs/THREAT_MODEL.md).

## Releases

`python scripts/make_release.py --sign-key <Ihr-Schlüssel>` baut
deterministische Artefakte (Zipapp + paketierte Anwendung mit gebündeltem
Tor) und signierte `SHA256SUMS`; Veröffentlichung per Tag erfolgt über
`.github/workflows/release.yml`. Details: [docs/RELEASING.md](docs/RELEASING.md).

## Lizenz

AGPL-3.0-or-later — siehe [LICENSE](LICENSE).
