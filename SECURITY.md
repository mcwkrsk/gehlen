# Security policy

## Status

schat 1.1.0 is a production application built on the 0.1.0 protocol core.
Binaries are unsigned and no external security audit has been performed
yet; treat the cryptography as well-specified and tested, but not
independently audited. The threat model — including everything schat does
*not* guarantee — is in [docs/THREAT_MODEL.md](docs/THREAT_MODEL.md).
Please keep that document in mind before reporting or relying on anything.

## Verifying releases

Release artifacts ship with `SHA256SUMS` and a detached signature over it.
Verify before installing:

```bash
python scripts/make_release.py --verify release
ssh-keygen -Y verify -f allowed_signers -I schat-release \
  -n schat-release -s SHA256SUMS.sig < SHA256SUMS
```

The signing public key (fingerprint
`SHA256:jWj4xFNqR2GOos8HsqjWbnVv/+SNik9DX46ktcG7+KQ`) is committed as
`release-signing-ssh.pub`. See [docs/RELEASING.md](docs/RELEASING.md).
Binaries are not Authenticode-signed; SmartScreen warnings are expected.

## Reporting a vulnerability

Use GitHub's private vulnerability reporting (**Security → Report a
vulnerability**) on the repository. Please do not open a public issue for
suspected vulnerabilities in the cryptography or pool handling, and do not
attach real pool material or token directories to any report.

Useful report contents:

- affected component (`crypto.py`, `pool.py`, `protocol.py`, `ceremony.py`,
  `renewal.py`, `transport.py`, `node.py`);
- a minimal reproduction (tests are appreciated — see CONTRIBUTING.md);
- whether the issue breaks pad secrecy, single-use semantics, MAC
  authenticity, or only availability/usability.

## Scope notes for researchers

Highest-value audit targets, in order:

1. `pool.py` consumption semantics — can any path reuse a segment,
   resurrect a cursor, or burn out of order?
2. `protocol.py` — can a forged/replayed envelope burn segments or
   desynchronise a stream?
3. `crypto.py` — MAC construction and block codec edge cases.
4. `ceremony.py` / `renewal.py` — commitment verification, SAS binding,
   state-machine deadlocks or partial-install leftovers.
5. `transport.py` — SOCKS5 parsing and frame-length handling.
