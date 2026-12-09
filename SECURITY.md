# Security

## Reporting a problem

Use the repository's private vulnerability report (GitHub: Security → Report a vulnerability). Please do not open
a public issue for anything that could make Asol show a fake as genuine, leak what a user sent, or let someone
sign for the log or a witness.

What counts most: any way to get VERIFIED, MATCHES OFFICIAL or a green QR for something the office did not publish
([threat model](./docs/threat-model.md)).

## Keys

| Key | Where it lives | Who can use it |
|---|---|---|
| Log signing key | `keys/log.skey` on the machine that runs `src/ingest.py`; gitignored, never committed | The operator |
| Witness keys | Each witness's own machine (`keys/witness-*.seed` for the two local dev witnesses) | Each witness |
| Telegram bot token | The `TELEGRAM_BOT_TOKEN` environment variable only | The operator |

The public keys are on the [trust card](./README.md#trust-card-published-at-first-release) and pinned in the
offline verifier (`src/verifier-pwa/src/pins.json`, written by `src/ingest.py pins`). The keys in this repository
today are development keys.

## Rotating the log key

Use this when the log key may be exposed, and on a schedule. The origin stays the same; only the key changes, and
the log goes on as one history. `tests/test_witness.py::test_log_key_rotation_keeps_one_history` runs these
steps against the witness code.

1. Stop `src/ingest.py update`. Append the old public key (from `pins.json`) to `src/ledger/retired_log_vkeys.txt`.
   Move `keys/log.skey` off the machine; do not delete it until the steps below are done.
2. Run `python -I src/ingest.py pins`. With no `keys/log.skey`, this makes a new key and writes `pins.json`
   with the new key first and every retired key after it.
3. Ask every witness to trust both keys for the origin (`src/witness/witness.py serve <name> <port> <old vkey>
   <new vkey>`), keeping its state. Never reset a witness's state (plan §4.7).
4. Run `python -I src/ingest.py update`, then `publish` to the witnesses. Each witness cosigns the first
   checkpoint signed with the new key only if it extends the last one the old key signed.
5. Rebuild and release the offline verifier (`make web`), and update the trust card. Phones that have not updated
   yet refuse the new checkpoints: that window is the cost of pinned keys.
6. Ask every witness to drop the old key. From then on, a checkpoint signed with it gets no cosignatures, so
   it fails at step 5 on every phone, even though the retired key stays pinned so old receipts still verify.

If the key was stolen, the witnesses are the defence until step 6: they refuse any checkpoint that rewrites history
(`tests/test_witness.py::test_fork_is_refused`), and phones refuse a checkpoint without the quorum.

## Rotating a witness key

The witness makes a new key and tells the operator. Add its public key to the pinned witness keys next to the old
one, release the verifier, then remove the old one. The quorum counts witness names, so a witness with two pinned
keys still counts once.

## Outside witnesses

- **Ed25519 keys only, for now.** The verifiers (Python and TypeScript) check timestamped Ed25519 cosignatures
  (C2SP tlog-cosignature, key type 0x04) and skip every other key type. litewitness (filippo.io/torchwood) makes
  ML-DSA-44 keys by default, as the C2SP witness spec recommends; a witness using one would never count toward
  the quorum on any phone. A litewitness operator must give it an Ed25519 key (its `-key` flag takes the SSH
  fingerprint of an Ed25519 key held by an ssh-agent) until the verifiers support ML-DSA-44.
- **Platform.** litewitness v0.11.0 does not build on Windows (it uses Unix-only signals); run it on Linux or WSL.
  **Run on 2026-12-09 (WSL, Ubuntu):** `sh src/witness/litewitness-interop.sh <bin dir> data/cache/checkpoint.txt
  <log vkey> <out>` starts a throwaway litewitness with a fresh Ed25519 key, registers the log's origin and key,
  and posts the current checkpoint (tree size 328, `old 0`). It cosigned, and `verify_cosigned` accepted the
  cosignature against the witness key built from its public key; with the tree size changed, the checkpoint was
  refused. Only the first checkpoint (`old 0`) was sent; a consistency proof to litewitness is not yet tested.
- **Line endings.** Signed notes must be byte-exact. Windows had written the checkpoint files with CRLF, which
  litewitness rejected as an unknown log; they are now written with LF on every OS (tests/test_tiles.py).

## Not done yet

- No outside witnesses: both dev witnesses run on the operator's machine.
- No hardware or offline storage for the log key.
- Limits are per client address (API, 10 checks a minute) and per chat (bot, 5), in memory, not shared between processes ([threat model](./docs/threat-model.md)).
