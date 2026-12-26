# Releasing schat

## Artifacts

`python scripts/make_release.py` produces, under `release/`:

| File | Contents |
|---|---|
| `schat-<version>.zipapp.pyz` | deterministic source zipapp (sorted entries, fixed 1980 timestamps) |
| `schat-<version>-windows-x86_64.zip` | packaged desktop app (PyInstaller onedir) with bundled Tor when `tools/tor/` was fetched |
| `SHA256SUMS` | `<sha256>  <filename>` for every artifact |
| `SHA256SUMS.sig` / `.asc` | detached signature over SHA256SUMS (when a signing key is configured) |

Reproducibility: two independent zipapp builds from the same tree produce
byte-identical files (verified by building twice and comparing SHA-256).
The PyInstaller zip uses the same deterministic container; PE bytes can
still vary between environments, which is exactly why the published
SHA256SUMS + signature exist. The Tor binary is bundled *slim* (only
`tor` itself, ~10 MiB — pluggable transports/gencert/geoip data from the
Expert Bundle are excluded): a slim Windows build is ≈35 MiB unpacked,
vs ≈100 MiB bundling the whole Expert Bundle.

## Verify a download

```bash
python scripts/make_release.py --verify release
# or, with coreutils:
sha256sum -c SHA256SUMS
# SSH signature (public key committed in this repo):
ssh-keygen -Y verify -f allowed_signers -I schat-release \
  -n schat-release -s SHA256SUMS.sig < SHA256SUMS
```

## Signing

The build never invents trust: without a configured key it prints an
**UNSIGNED** warning. Two backends are supported:

- **SSH (used for 1.0.0):** a dedicated ed25519 key
  (`~/.ssh/schat_release_ed25519`, fingerprint
  `SHA256:jWj4xFNqR2GOos8HsqjWbnVv/+SNik9DX46ktcG7+KQ`); its public half is
  committed as `release-signing-ssh.pub` + `allowed_signers`.
  Build with: `python scripts/make_release.py --sign-key <path-to-private-key>`
- **GPG:** `--sign-key-id <id>` (or env `SCHAT_GPG_KEY_ID`), needs `gpg`.

Key custody (important): the private signing key lives only on the
maintainer machine (`~/.ssh/schat_release_ed25519`, passphrase-less for CI
use). Back it up encrypted, consider adding a passphrase and rotating if
it ever leaks, and to rotate: generate a new key, replace
`release-signing-ssh.pub`/`allowed_signers`, and note the change in the
CHANGELOG. Old releases keep verifying against the key that signed them
only if you keep their `allowed_signers` snapshot — the GitHub Release
assets include their own sums+signature.

## Build + tag + publish

```bash
python scripts/fetch_tor.py                 # bundle real tor (tools/tor/)
python -m unittest discover -s tests        # full suite green
SCHAT_ONION_E2E=1 python -m unittest tests.test_onion_e2e_script   # optional, slow
python scripts/make_release.py --sign-key ~/.ssh/schat_release_ed25519
git tag -a v1.1.0 -m "schat 1.1.0"
git push origin main
git push origin v1.1.0                       # triggers .github/workflows/release.yml
```

The workflow (`.github/workflows/release.yml`, windows-latest) fetches Tor,
builds artifacts, verifies them, and publishes a GitHub Release on tag
pushes. Signing in CI is optional: set the `SCHAT_SIGN_KEY` repository
secret to the ed25519 private key contents; without it the workflow
release is unsigned and says so in its log.

## Current state (1.1.0)

- Version bumped to 1.1.0 in `pyproject.toml` / `src/schat/__init__.py`,
  README/SECURITY status lines, and `CHANGELOG.md` (1.0.0 entries that had
  been left under *Unreleased* were moved into the 1.0.0 section).
- The release is published by pushing the annotated tag `v1.1.0` to the
  upstream `main` — `.github/workflows/release.yml` builds the artifacts
  (unsigned unless the `SCHAT_SIGN_KEY` secret is set) and publishes the
  GitHub Release. See `gh release list` / the Actions run for the result.
- Binaries are not OS-code-signed (no Authenticode certificate); integrity
  comes from SHA256SUMS + the SSH signature above, not from platform
  trust. Windows SmartScreen may warn on first launch.
