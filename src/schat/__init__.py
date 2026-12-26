"""Gehlen (internal package name: schat) — Tor messenger with one-time-pad (Vernam) confidentiality.

Message content is protected information-theoretically: every block is
XORed with a never-reused segment of a pre-shared random pool and
authenticated with a Carter–Wegman one-time MAC drawn from the same pool.
Groups are handled by encrypting a separate copy of each message under the
pairwise pool shared with each recipient.

This is a research prototype, not a hardened production system.  Read
SECURITY.md and docs/THREAT_MODEL.md before relying on it for anything.
"""

__version__ = "1.1.0"

__all__ = ["__version__"]
