#!/bin/sh
# Interop (plan §4 component 7, P2): an independent witness, litewitness (filippo.io/torchwood), cosigns Asol's
# checkpoint. Run in Linux or WSL with litewitness and witnessctl built (go build filippo.io/torchwood/cmd/...):
#
#     sh src/witness/litewitness-interop.sh <dir with the two binaries> <checkpoint.txt> <log vkey> <out file>
#
# A throwaway witness: a fresh key and database in a temporary directory, deleted at the end. Prints the
# witness's cosignature/v1 key; writes the checkpoint with its cosignature to <out file>, for
# src/witness/witness.py's verify_cosigned to check.
set -eu
BIN=$(realpath "$1"); CP=$(realpath "$2"); VKEY=$3; OUT=$(realpath -m "$4")
ORIGIN=${VKEY%%+*}
W=$(mktemp -d); trap 'kill $LW $AGENT 2>/dev/null; rm -rf "$W"' EXIT
cd "$W"
ssh-keygen -q -t ed25519 -N "" -f lw.key -C witness.local/lw
FP=$(ssh-keygen -lf lw.key.pub | cut -d" " -f2)
eval "$(ssh-agent -a "$W/lw.sock" -s)" >/dev/null; AGENT=$SSH_AGENT_PID
ssh-add -q lw.key
"$BIN/witnessctl" add-log -db lw.db -origin "$ORIGIN"
"$BIN/witnessctl" add-key -db lw.db -origin "$ORIGIN" -key "$VKEY"
"$BIN/litewitness" -db lw.db -name witness.local/lw -key "$FP" -listen localhost:7390 -ssh-agent "$W/lw.sock" \
    >lw.log 2>&1 &
LW=$!
sleep 2
{ printf 'old 0\n\n'; cat "$CP"; } > req.txt
curl -sS --fail-with-body -X POST --data-binary @req.txt http://localhost:7390/add-checkpoint > cosig.txt \
    || { echo "witness said: $(cat cosig.txt)"; tail -5 lw.log; exit 1; }
cat "$CP" cosig.txt > "$OUT"
echo "pubkey $(cut -d" " -f2 lw.key.pub)"
echo "cosignature lines: $(wc -l < cosig.txt)"
