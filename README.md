# Gehlen

**English** | [Deutsch](README.de.md) | [Русский](README.ru.md)

Gehlen (internal package name: `schat`) — a Tor messenger for small groups
with information-theoretic message confidentiality.

![license](https://img.shields.io/badge/license-AGPL--3.0-blue.svg)
![status](https://img.shields.io/badge/status-production%201.1.0-brightgreen.svg)

A Tor messenger prototype with **information-theoretic confidentiality for
message content**, small-group support, and no central server.

Every message block is encrypted with the Vernam cipher (one-time pad) drawn
from a pre-shared, never-reused random pool, and authenticated with a
Carter–Wegman one-time MAC drawn from the same pool.  There is **no shared
group key**: a group message is encrypted separately under the pairwise pool
shared with each recipient and delivered to each recipient's own node — the
same topology principle as [Cwtch](https://cwtch.im) (onion-service
identities, untrusted intermediaries), implemented here as a clean-room
prototype so the OTP layer can be studied in isolation.

> **Status: production application 1.1.0** (desktop GUI + CLI, packaged
> builds; unsigned binaries, external audit not yet performed). The
> cryptography of the *content* layer is information-theoretic under
> explicit assumptions (honest entropy, physical key ceremony,
> uncompromised endpoints). The system as a whole is **not** "unbreakable":
> metadata, endpoint compromise, insider leakage and implementation bugs
> remain. Read [SECURITY.md](SECURITY.md) and
> [docs/THREAT_MODEL.md](docs/THREAT_MODEL.md) before trusting it with anything.

## Features

- **Vernam (one-time pad) encryption** of every block, fixed-size padding.
- **Carter–Wegman one-time MAC** (polynomial universal hash mod \(2^{127}-1\))
  from the same single-use pool — tamper-evident without computational
  assumptions on the content layer.
- **Strict single-use pools**: the cursor is persisted before a segment is
  handed out, consumed bytes are zeroed, replays are rejected, gaps from
  lost messages are burned — reuse is structurally prevented.
- **Anti-rollback storage**: pool files are encrypted at rest under a
  master key kept *outside* the token directory (DPAPI-sealed on Windows),
  a MAC-protected external anchor records monotonic cursor maxima (local
  burns + peer-witnessed ACK checkpoints), and an OS-backed monotonic
  counter (registry on Windows, pluggable hardware interface) anchors the
  same maxima outside every token file. Restoring old copies — even
  directory + anchor + key together — is detected and refused at load
  (proven by tests); a lone directory copy cannot even be decrypted.
- **Pairwise directional pools** for every relationship (A→B and B→A are
  independent), `renew` reserve pools for automated renewal.
- **Key ceremony** between two tokens: commitment–reveal entropy combining
  (\(K = R_A \oplus R_B\)), 8-digit SAS confirmation on both screens,
  sacrificial-segment liveness proof.
- **Automated renewal**: message pools are replaced over the existing
  connection using the pre-shared reserve; the old pools are destroyed.
  Renewal spends pre-shared entropy and cannot run forever — when the
  reserve is exhausted a new physical ceremony is required (entropy
  conservation, see [docs/KEY_CEREMONY.md](docs/KEY_CEREMONY.md)).
- **Groups without group keys**: group send = one pairwise envelope per
  member. For 6 people: 15 pairwise relationships, 30 directional message
  pools, 15 ceremonies.
- **Tor transport**: nodes serve on loopback only; reach them through a Tor
  hidden service and talk to onion addresses via a SOCKS5 proxy
  ([docs/TOR.md](docs/TOR.md)). Direct TCP mode exists for local testing.
  The application generates the torrc, locates/launches a `tor` binary
  (bundled via `python scripts/fetch_tor.py`, included in packaged builds),
  and reads your onion address (`schat torrc`, GUI *Start Tor*).  A real
  two-hidden-service exchange is exercised by `scripts/onion_e2e.py`.
- **Desktop application**: Tkinter GUI (`schat gui` / packaged `.exe`) with
  contacts, group chat, file transfer (chunked over individual OTP
  segments), ceremony wizard, node/Tor controls, and merged
  sent+received history.
- **Reliability and UX** (since 1.1.0): persistent outbox with retry,
  chunked long messages, named groups, history search/pin/TTL/unread state,
  pool-budget reporting and ceremony sizing planner, peer ping and
  revocation, and SHA-256 V2 file integrity with persistent transfer state.
- **Zero runtime dependencies**: Python ≥ 3.11 standard library only
  (PyInstaller is needed only to *build* the packaged application).

## How it works

```
Alice's token ── envelopes A→B ──▶ Bob's node (Tor onion service)
      │                                 decrypts with in-pool B←A side,
      │                                 burns segment, stores in inbox
      └── envelopes A→C ──▶ Carol's node (same, different pool)
```

Each envelope consumes exactly one pool *stride*:
`block_size` bytes of pad + 32 bytes of MAC key. The plaintext is
length-prefixed and padded with random bytes to the fixed block size, so
ciphertexts are always the same size.

## Quickstart

### Demo (no install)

```bash
python examples/demo.py
```

Creates three tokens in a temp directory, runs ceremonies in-process,
starts two nodes, delivers a group message, renews Alice↔Bob pools, and
prints the inboxes.

### Install

```bash
pip install -e .
schat --version
schat gui            # desktop application (optionally: schat gui --dir token-alice)
```

Build a packaged desktop application:

```bash
pip install pyinstaller
python scripts/build_app.py            # dist/gehlen/gehlen.exe (Windows) or dist/gehlen/
python scripts/build_app.py --mode zipapp   # dependency-free fallback: dist/gehlen.pyz
```

### Two tokens + chat over local TCP (testing)

Terminal 1 and 2 (same machine is fine for a first run):

```bash
schat init --dir token-alice --name Alice
schat init --dir token-bob   --name Bob
```

```bash
# terminal A
schat ceremony-host --dir token-alice --port 7801
# terminal B
schat ceremony-guest --dir token-bob --host 127.0.0.1 --port 7801
```

Both terminals show an 8-digit SAS code. Compare the codes shown on the two
terminals/tokens and type the *other* side's code at each prompt. (In a real
deployment the two tokens are connected by cable/dock in person; the TCP
link here only simulates that local channel — see
[docs/KEY_CEREMONY.md](docs/KEY_CEREMONY.md).)

```bash
# terminal B — Bob's node
schat serve --dir token-bob --listen 127.0.0.1:7778

# terminal A
schat address --dir token-alice --peer Bob --value 127.0.0.1:7778
schat send --dir token-alice --peer Bob --message "hello Bob"
schat status --dir token-alice
```

```bash
# terminal B
schat inbox --dir token-bob
```

### Over Tor

1. Run a standalone Tor daemon with a hidden service in front of
   `schat serve` (torrc snippet in [docs/TOR.md](docs/TOR.md)).
2. Give your peer the `.onion` address from
   `$HiddenServiceDir/hostname`.
3. Set it and send through Tor's SOCKS listener:

```bash
schat address --dir token-alice --peer Bob --value <bob-onion>:7777
schat send --dir token-alice --peer Bob --message "hello via Tor" --socks 127.0.0.1:9050
schat group-send --dir token-alice --message "hi all" --socks 127.0.0.1:9050
schat renew --dir token-alice --peer Bob --socks 127.0.0.1:9050
```

Tor Browser's built-in proxy is **not** usable this way; use a standalone
`tor` daemon (details in [docs/TOR.md](docs/TOR.md)).

## Platforms

- **Windows (x86_64)** — primary, fully verified here: GUI, DPAPI key
  sealing, registry counter, packaged exe with bundled Tor, real `.onion`
  exchange.
- **Linux (x86_64)** — supported in code: CLI/headless and GUI (Tkinter),
  XDG file counter instead of registry/DPAPI, Tor bundle via
  `scripts/fetch_tor.py`, PyInstaller/zipapp builds. Run the full check
  on a Linux host with `bash scripts/linux_check.sh` (unit tests + real
  Tor onion exchange). On the development machine this currently waits on
  a reboot (WSL features enabled, exit 3010) — see
  [docs/TOR.md](docs/TOR.md) / RELEASING notes.
- **macOS** — same code paths as Linux where applicable; not yet verified
  on hardware here.

## Sizing a group

Ceremony defaults (`--block-size 4096 --blocks 128`) handle only 128
messages per direction — a demo scale. Size pools for your real traffic:
each message costs one stride (`block_size + 32` bytes) of pad, and group
traffic multiplies by (group size − 1) peers per sender.

| Scenario (block = 4096 B) | Strides needed per direction / year | Pad per direction / year |
|---|---|---|
| 5 msgs/day to each peer | 1 825 | ≈ 7.5 MB |
| 20 msgs/day to each peer | 7 300 | ≈ 30 MB |
| 100 msgs/day to each peer | 36 500 | ≈ 150 MB |

Details, formulas and the renewal-reserve cost: [docs/KEY_CEREMONY.md](docs/KEY_CEREMONY.md).

## Project layout

```
src/schat/
  crypto.py     Vernam XOR, block codec, Carter–Wegman one-time MAC
  pool.py       single-use pad pools, monotonic persisted cursors
  token.py      token directory: identity, peers, pools, inbox
  protocol.py   envelopes (encrypt/decrypt, replay & gap handling)
  ceremony.py   pairwise key ceremony (SAS, commit–reveal, liveness proof)
  renewal.py    reserve-funded pool renewal handshake
  transport.py  framed TCP, SOCKS5/Tor client, onion address validation
  tor_manager.py tor discovery, torrc generation, process control, onion addr
  node.py       serve loop + pairwise/group/file sending helpers
  gui.py        desktop application (Tkinter)
  cli.py        `schat` command line interface
packaging/      PyInstaller launcher
scripts/        cross-platform application build scripts
docs/           ARCHITECTURE / PROTOCOL / KEY_CEREMONY / TOR / THREAT_MODEL
tests/          unittest suite (55 tests, incl. opt-in real-Tor e2e gate)
examples/       runnable demo
```

## Development

```bash
pip install -e .
python -m unittest discover -s tests -v
python examples/demo.py
```

No third-party dependencies: everything runs on the standard library, which
keeps the trusted computing base small and auditable.

## Security summary

**Guaranteed by construction** (assuming the pools are truly random, secret,
and never reused — the ceremony and pool code exist to enforce exactly
that): a passive observer who records all ciphertexts, forever, learns
nothing about plaintexts beyond the fixed block-size class; tampering is
detected by the one-time MAC.

**Not guaranteed**: metadata (who talks to whom, when, how much) is visible
to network observers despite Tor; a compromised endpoint or a group member
can always leak plaintext; deleting the OS counter namespace for a token
defeats that layer (the peer's cursor and ultimately a hardware monotonic
counter remain the backstop); the RNG and hardware are trusted.
Full analysis: [docs/THREAT_MODEL.md](docs/THREAT_MODEL.md).

## Releasing

`python scripts/make_release.py --sign-key <your-key>` builds deterministic
artifacts (zipapp + packaged app with bundled Tor) and a signed
`SHA256SUMS`; publishing a tagged GitHub Release is automated by
`.github/workflows/release.yml`. See [docs/RELEASING.md](docs/RELEASING.md).

## License

AGPL-3.0-or-later — see [LICENSE](LICENSE).
