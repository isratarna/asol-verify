// node --test src/verify.test.ts — the same vectors the Python tests check (tests/vectors/qr.json).
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { b45decode, leafBytes, leafHash, unpack, verify, type Pins } from "./verify.ts";

const V = JSON.parse(readFileSync(new URL("../../../tests/vectors/qr.json", import.meta.url), "utf-8"));
const pins: Pins = { log_vkeys: [V.log_vkey], witness_vkeys: V.witness_vkeys, quorum: V.quorum, issuers: V.issuers };
const hex = (b: Uint8Array) => Array.from(b, (x) => x.toString(16).padStart(2, "0")).join("");

test("rebuilds every leaf byte for byte", () => {
  for (const c of V.cases) {
    const p = unpack(b45decode(c.payload), V.issuers);
    assert.equal(new TextDecoder().decode(leafBytes(p)), c.leaf);
    assert.equal(hex(leafHash(leafBytes(p))), c.leaf_hash);
    assert.deepEqual([p.memo_no, p.issued_on], [c.memo_no, c.issued_on]);
  }
});

test("every payload verifies through all six steps", () => {
  for (const c of V.cases) {
    const r = verify(c.payload, [V.checkpoint], pins);
    assert.ok(r.fields, JSON.stringify(r.trace));
    assert.deepEqual(r.trace.map((s) => s[0]), [1, 2, 3, 4, 5, 6]);
  }
});

const B45 = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ $%*+-./:";
function b45encode(raw: Uint8Array) {
  let text = "";
  for (let i = 0; i + 1 < raw.length; i += 2) {
    const n = raw[i] * 256 + raw[i + 1];
    text += B45[n % 45] + B45[Math.floor(n / 45) % 45] + B45[Math.floor(n / 2025)];
  }
  if (raw.length % 2) text += B45[raw[raw.length - 1] % 45] + B45[Math.floor(raw[raw.length - 1] / 45)];
  return text;
}

test("an edited number fails at step 3", () => {
  const raw = b45decode(V.cases[0].payload);
  const at = 6 + ((raw[5] + 1) >> 1) + 3 + 32 + 1;
  raw[at + 2] ^= 1;
  const r = verify(b45encode(raw), [V.checkpoint], pins);
  assert.equal(r.fields, null);
  assert.deepEqual(r.trace.at(-1)!.slice(0, 2), [3, false]);
});

test("no single-bit edit of any receipt verifies (E7)", () => {
  for (const c of V.cases) {
    const raw = b45decode(c.payload);
    for (let i = 0; i < raw.length; i++) {
      for (let bit = 0; bit < 8; bit++) {
        const bad = raw.slice();
        bad[i] ^= 1 << bit;
        const r = verify(b45encode(bad), [V.checkpoint], pins);
        assert.equal(r.fields, null, `byte ${i} bit ${bit}`);
        assert.ok([1, 3, 4].includes(r.trace.at(-1)![0] as number), `byte ${i} bit ${bit}: ${r.trace.at(-1)}`);
      }
    }
  }
});

test("too few witnesses, no checkpoint, garbage", () => {
  assert.deepEqual(verify(V.cases[0].payload, [V.checkpoint], { ...pins, witness_vkeys: [V.witness_vkeys[0]] })
    .trace.at(-1)!.slice(0, 2), [5, false]);
  assert.deepEqual(verify(V.cases[0].payload, [], pins).trace.at(-1)!.slice(0, 2), [4, false]);
  assert.deepEqual(verify("not a payload", [V.checkpoint], pins).trace.at(-1)!.slice(0, 2), [1, false]);
});

test("a forged cosignature is rejected", () => {
  const lines = V.checkpoint.split("\n");
  const last = lines.length - 2; // the last signature line (the file ends with a newline)
  const [dash, name, b64] = lines[last].split(" ");
  const raw = Uint8Array.from(atob(b64), (c) => c.charCodeAt(0));
  raw[raw.length - 1] ^= 1;
  lines[last] = [dash, name, btoa(String.fromCharCode(...raw))].join(" ");
  const r = verify(V.cases[0].payload, [lines.join("\n")], pins);
  assert.deepEqual(r.trace.at(-1)!.slice(0, 2), [5, false]);
});

test("portable receipts verify with no cached checkpoint, byte for byte as Python packs them", () => {
  for (const [i, payload] of V.portable.entries()) {
    const r = verify(payload, [], pins);
    assert.ok(r.fields, JSON.stringify(r.trace));
    assert.deepEqual(r.trace.map((s) => s[0]), [1, 2, 3, 4, 5, 6]);
    assert.equal(r.fields!.memo_no, V.cases[i].memo_no);
    assert.ok(r.carried && r.trace[3][2].endsWith("carried in the QR"));
    assert.equal(verify(payload, [r.carried!], pins).carried, null); // once kept, the cached one is used
  }
});

test("no single-bit edit of a portable receipt verifies (E7)", () => {
  const raw = b45decode(V.portable[0]);
  for (let i = 0; i < raw.length; i++) {
    for (let bit = 0; bit < 8; bit++) {
      const bad = raw.slice();
      bad[i] ^= 1 << bit;
      assert.equal(verify(b45encode(bad), [], pins).fields, null, `byte ${i} bit ${bit}`);
    }
  }
});
