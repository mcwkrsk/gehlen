# Changelog

All notable changes to this project will be documented in this file.
The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [1.1.0] - 2026-12-26

### Fixed

- Renewal reserve sizing: `pool_layout` now accounts for the 1-byte renewal
  tag when computing chunk capacity, so renewal no longer exhausts the
  reserve pool mid-transfer at larger ceremony parameters.
- Path traversal via peer-supplied `msg_id` / transfer ids in inbox and
  download writes; file-chunk parsing now validates header, transfer id,
  index/total bounds, filename length, duplicates and total changes.
- `default_counter` no longer falls back to a no-op counter when an
  external counter file fails MAC verification — tampering is refused.
- `parse_address` handles bracketed and bare IPv6 literals.

### Added

- Reliability and UX batch: persistent outbox with retry, chunked long
  messages, pool-budget reporting and ceremony sizing planner, file
  progress/SHA-256 V2 integrity with persistent transfer state, history
  search/pin/TTL/local delete/unread state, named groups, peer ping and
  revocation protocol, multi-device alias registry, and a hardware-counter
  interface.  GUI gains a multi-line composer, search, view/send to named
  groups (create/edit via CLI), budget and outbox controls.
- `docs/FORMAL_MODEL.md` (pool state-machine invariants) and
  `docs/AUDIT_CHECKLIST.md` for independent review.

## [1.0.0] - 2026-12-26

Production application release on top of the 0.1.0 protocol core.

### Added

- Desktop application (`schat gui` / `schat-gui`): contacts, group chat,
  merged sent+received history, ceremony wizard with SAS confirmation,
  in-process node toggle, pool renewal, peer address editing.
- File transfer: files are chunked into individual OTP envelopes and
  reassembled into the receiver's `downloads/` directory.
- Tor manager: finds a system `tor` binary, generates a loopback-only
  torrc (SOCKS + hidden service), starts/stops the daemon, waits for the
  onion hostname, and checks SOCKS reachability
  (`schat torrc` / `schat tor-onion` / `schat tor-check`, GUI Start/Stop Tor).
- Single-writer token lock (pid + heartbeat lock file, stale reclaim) so a
  node/GUI process exclusively owns its token's pool cursors.
- Application packaging: PyInstaller windowed build
  (`scripts/build_app.py`, `scripts/build_windows.ps1`,
  `packaging/launcher.py`) with a dependency-free zipapp fallback.
- Tests: application-layer suite (history, locking, file round-trip,
  torrc/onion handling, headless GUI smoke test) — 44 tests total.
- POSIX `FileCounter` (XDG data dir, MAC-protected) as the default external
  monotonic counter off Windows, with persistence/tamper/default-selection
  tests; `scripts/linux_check.sh` runs the full suite plus a real Tor
  onion exchange on Linux.
- Product renamed to **Gehlen** (aliases `gehlen`/`gehlen-gui`; internal
  package remains `schat`), minimalist GUI redesign, English-primary docs
  with German and Russian supplements (`README.de.md`, `README.ru.md`,
  `docs/de/`, `docs/ru/`).
- Slim packaged builds: only the `tor` binary is bundled from the Expert
  Bundle (~65 MiB of extras excluded) and unused stdlib modules are
  excluded — Windows build ≈35 MiB unpacked (was ≈100 MiB).
- Verifiable release process: `scripts/make_release.py` builds a
  deterministic zipapp plus the PyInstaller bundle (with bundled Tor),
  writes `SHA256SUMS`, and signs it (GPG or SSH; the 1.0.0 release is
  SSH-signed, public key in `release-signing-ssh.pub`/`allowed_signers`).
  Includes `--verify` mode, a GitHub Actions release workflow
  (`.github/workflows/release.yml`), and `docs/RELEASING.md`.
- OS-backed key storage and external monotonic counter: the token master
  key is DPAPI-sealed on Windows (`dpapi.py`), and pool cursor maxima are
  anchored in a pluggable external counter (`counter.py` — registry-backed
  on Windows, in-memory/hardware implementations behind the same
  interface). Loading a token whose files were all rolled back together
  (directory + anchor + key) is now rejected; covered by tests including
  a real registry-counter rollback case.
- Anti-rollback pool storage: pool files encrypted at rest under a token
  master key stored outside the token directory (`.schatkey` sibling),
  plus an external MAC-protected monotonic anchor (`.anchor.json`
  sibling) fed by local cursor checkpoints (hash-chained per pool) and
  peer-witnessed checkpoints carried in delivery ACKs. Loading a
  directory-only rollback raises `RollbackDetectedError`; tests prove
  encrypted-at-rest, dir-only rollback rejection, full-rollback peer
  rejection, and anchor tamper rejection.
- `scripts/fetch_tor.py`: downloads the official Tor Expert Bundle into
  `tools/tor/`; the manager prefers the bundled binary and packaged
  builds include it when present.
- `schat send-file` CLI command (chunked OTP file transfer).
- `scripts/onion_e2e.py`: real-Tor end-to-end verification — two tor
  daemons, two hidden services, CLI ceremony, text + file + reply solely
  over `.onion` addresses (file verified by SHA-256). Opt-in unittest
  gate via `SCHAT_ONION_E2E=1`.

### Changed

- `serve` and the GUI now hold the token lock for their whole lifetime.
- Inbox records gained unified `kind`/`ts` fields; sent messages are logged
  for conversation history.

## [0.1.0] - 2026-12-26

Initial research prototype.

### Added

- Vernam (one-time pad) message encryption with fixed-size blocks.
- Carter–Wegman one-time MAC (polynomial universal hash mod 2^127−1) drawn
  from the same single-use pool segments.
- Directional pairwise pools (`msg` + `renew` reserve kinds) with persisted
  monotonic cursors, burn-before-send semantics, gap burning, and replay
  rejection.
- Pairwise key ceremony: SAS confirmation, commitment–reveal entropy
  combining, sacrificial-segment liveness proof.
- Automated pool renewal spending the pre-shared reserve, with DONE
  verification under the new pools and destruction of old pools.
- Group sending as separately encrypted pairwise envelopes (no group key).
- Transport: length-prefixed JSON frames over direct TCP or SOCKS5 to Tor
  onion services; loopback-only node serving; v3 onion address validation.
- CLI: `init`, `ceremony-host/guest`, `serve`, `send`, `group-send`,
  `inbox`, `status`, `peers`, `address`, `renew`.
- Documentation: architecture, protocol, key ceremony, Tor setup, threat
  model.
- Test suite (35 tests) and a runnable end-to-end demo.
