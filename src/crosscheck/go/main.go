// Cross-check of the Asol log with the Go team's reference code (golang.org/x/mod/sumdb/tlog and note).
//
//	go run . ../../../data/cache/crosscheck.json      (written by src/crosscheck/export.py)
//
// Checks: the checkpoint's signature under the log key; the root recomputed from every leaf; every inclusion proof
// and every consistency proof that Python produced. Then it breaks one bit of a proof and expects a refusal, so a
// checker that accepts everything cannot pass. Exit status 0 only if all of it holds.
package main

import (
	"bufio"
	"encoding/base64"
	"encoding/json"
	"fmt"
	"os"
	"strconv"
	"strings"

	"golang.org/x/mod/sumdb/note"
	"golang.org/x/mod/sumdb/tlog"
)

type export struct {
	Vkey       string   `json:"vkey"`
	Checkpoint string   `json:"checkpoint"`
	Leaves     []string `json:"leaves"`
	Inclusion  []struct {
		Index int64    `json:"index"`
		Proof []string `json:"proof"`
	} `json:"inclusion"`
	Consistency []struct {
		Old     int64    `json:"old"`
		OldRoot string   `json:"old_root"`
		Proof   []string `json:"proof"`
	} `json:"consistency"`
}

func hash(s string) tlog.Hash {
	b, err := base64.StdEncoding.DecodeString(s)
	if err != nil || len(b) != tlog.HashSize {
		fail("bad hash %q", s)
	}
	var h tlog.Hash
	copy(h[:], b)
	return h
}

func hashes(ss []string) []tlog.Hash {
	out := make([]tlog.Hash, len(ss))
	for i, s := range ss {
		out[i] = hash(s)
	}
	return out
}

func fail(format string, args ...any) {
	fmt.Fprintf(os.Stderr, "FAIL: "+format+"\n", args...)
	os.Exit(1)
}

func main() {
	if len(os.Args) != 2 {
		fail("usage: go run . <crosscheck.json>")
	}
	raw, err := os.ReadFile(os.Args[1])
	if err != nil {
		fail("%v", err)
	}
	var e export
	if err := json.Unmarshal(raw, &e); err != nil {
		fail("%v", err)
	}

	// 1. The checkpoint is signed by the log key (witness cosignatures are other algorithms; note skips them).
	v, err := note.NewVerifier(e.Vkey)
	if err != nil {
		fail("log key: %v", err)
	}
	n, err := note.Open([]byte(e.Checkpoint), note.VerifierList(v))
	if err != nil {
		fail("checkpoint signature: %v", err)
	}
	sc := bufio.NewScanner(strings.NewReader(n.Text))
	var lines []string
	for sc.Scan() {
		lines = append(lines, sc.Text())
	}
	if len(lines) < 3 {
		fail("checkpoint body has %d lines", len(lines))
	}
	size, err := strconv.ParseInt(lines[1], 10, 64)
	if err != nil {
		fail("checkpoint size: %v", err)
	}
	root := hash(lines[2])

	// 2. The root, recomputed by tlog from the leaves themselves.
	if int64(len(e.Leaves)) != size {
		fail("checkpoint size %d, %d leaves", size, len(e.Leaves))
	}
	var stored []tlog.Hash
	records := make([]tlog.Hash, size)
	for i, l := range e.Leaves {
		data, err := base64.StdEncoding.DecodeString(l)
		if err != nil {
			fail("leaf %d: %v", i, err)
		}
		records[i] = tlog.RecordHash(data)
		more, err := tlog.StoredHashes(int64(i), data, tlog.HashReaderFunc(func(idx []int64) ([]tlog.Hash, error) {
			out := make([]tlog.Hash, len(idx))
			for k, x := range idx {
				out[k] = stored[x]
			}
			return out, nil
		}))
		if err != nil {
			fail("stored hashes %d: %v", i, err)
		}
		stored = append(stored, more...)
	}
	reader := tlog.HashReaderFunc(func(idx []int64) ([]tlog.Hash, error) {
		out := make([]tlog.Hash, len(idx))
		for k, x := range idx {
			out[k] = stored[x]
		}
		return out, nil
	})
	got, err := tlog.TreeHash(size, reader)
	if err != nil {
		fail("tree hash: %v", err)
	}
	if got != root {
		fail("root from leaves %s, checkpoint says %s", got, root)
	}

	// 3. Every inclusion and consistency proof Python made.
	for _, p := range e.Inclusion {
		if err := tlog.CheckRecord(hashes(p.Proof), size, root, p.Index, records[p.Index]); err != nil {
			fail("inclusion of leaf %d: %v", p.Index, err)
		}
	}
	for _, p := range e.Consistency {
		if err := tlog.CheckTree(hashes(p.Proof), size, root, p.Old, hash(p.OldRoot)); err != nil {
			fail("consistency from size %d: %v", p.Old, err)
		}
	}

	// 4. The checker must refuse a broken proof.
	if len(e.Inclusion) > 1 && len(e.Inclusion[1].Proof) > 0 {
		bad := hashes(e.Inclusion[1].Proof)
		bad[0][0] ^= 1
		if tlog.CheckRecord(bad, size, root, 1, records[1]) == nil {
			fail("a proof with one bit changed was accepted")
		}
	}
	fmt.Printf("OK: signature, root of %d leaves, %d inclusion and %d consistency proofs agree with x/mod/sumdb; a broken proof is refused\n",
		size, len(e.Inclusion), len(e.Consistency))
}
