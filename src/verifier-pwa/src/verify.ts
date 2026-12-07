// Offline QR verification (plan §4.7 steps 1-6). Mirrors src/ledger/qr.py's verify(); both are held to
// tests/vectors/qr.json, so a leaf rebuilt here is byte-identical to the one the log hashed.
import { ed25519 } from "@noble/curves/ed25519.js";
import { sha256 } from "@noble/hashes/sha2.js";

const B45 = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ $%*+-./:";
const NIBBLES = "0123456789./";
const EPOCH = Date.UTC(1900, 0, 1);
const DASH = String.fromCharCode(0x2014) + " ";
const ED25519 = 0x01;
const COSIGNATURE_V1 = 0x04;
const enc = new TextEncoder();
const dec = new TextDecoder("utf-8", { fatal: true });

export type Pins = { log_vkeys: string[]; witness_vkeys: string[]; quorum: number; issuers: string[] };
export type Payload = {
  issuer: string;
  memo_no: string;
  issued_on: string;
  match_sha256: string;
  nums: string[];
  meta_sha256: string;
  leaf_index: number;
  tree_size: number;
  proof: Uint8Array[];
  root_prefix: Uint8Array;
  signatures: Uint8Array[]; // portable mode only: the checkpoint's signatures, each led by its 4-byte key id
};
export type Step = [number, boolean, string];

const hex = (b: Uint8Array) => Array.from(b, (x) => x.toString(16).padStart(2, "0")).join("");
const fromB64 = (s: string) => {
  if (!/^[A-Za-z0-9+/]*={0,2}$/.test(s) || s.length % 4) throw new Error("bad base64");
  return Uint8Array.from(atob(s), (c) => c.charCodeAt(0));
};
const concat = (...parts: Uint8Array[]) => {
  const out = new Uint8Array(parts.reduce((n, p) => n + p.length, 0));
  let at = 0;
  for (const p of parts) out.set(p, (at += p.length) - p.length);
  return out;
};
const equal = (a: Uint8Array, b: Uint8Array) => a.length === b.length && a.every((x, i) => x === b[i]);

export function b45decode(text: string): Uint8Array {
  const vals = Array.from(text, (c) => {
    const v = B45.indexOf(c);
    if (v < 0) throw new Error("not base45");
    return v;
  });
  if (vals.length % 3 === 1) throw new Error("bad base45 length");
  const out: number[] = [];
  for (let i = 0; i < vals.length; i += 3) {
    const chunk = vals.slice(i, i + 3);
    const n = chunk.reduce((acc, v, k) => acc + v * 45 ** k, 0);
    if (chunk.length === 3) {
      if (n > 0xffff) throw new Error("base45 value out of range");
      out.push(n >> 8, n & 0xff);
    } else {
      if (n > 0xff) throw new Error("base45 value out of range");
      out.push(n);
    }
  }
  return Uint8Array.from(out);
}

class Reader {
  at = 0;
  data: Uint8Array;
  constructor(data: Uint8Array) {
    this.data = data;
  }
  take(n: number) {
    if (this.at + n > this.data.length) throw new Error("payload too short");
    return this.data.slice(this.at, (this.at += n));
  }
  u(n: number) {
    return this.take(n).reduce((acc, b) => acc * 256 + b, 0);
  }
  varint() {
    let n = 0;
    for (let shift = 0; shift <= 49; shift += 7) {
      const b = this.u(1);
      n += (b & 0x7f) * 2 ** shift;
      if (!(b & 0x80)) {
        if (b === 0 && shift) throw new Error("varint not minimal");
        return n;
      }
    }
    throw new Error("varint too long");
  }
}

const MAX_DAYS = (Date.UTC(9999, 11, 31) - EPOCH) / 86400000;
const day = (days: number) => {
  if (days > MAX_DAYS) throw new Error("date out of range");
  return new Date(EPOCH + days * 86400000).toISOString().slice(0, 10);
};

export function unpack(data: Uint8Array, issuers: string[]): Payload {
  const r = new Reader(data);
  const version = r.u(1);
  const mode = r.u(1);
  if (version !== 1 || (mode !== 1 && mode !== 2)) throw new Error("unsupported payload version or mode");
  const issuer = issuers[r.u(2)];
  if (issuer === undefined) throw new Error("unknown issuer");
  const kind = r.u(1);
  const n = r.u(1);
  let memo_no: string;
  if (kind === 0) {
    const nib = Array.from(r.take((n + 1) >> 1), (b) => [b >> 4, b & 15]).flat();
    if (n % 2 && nib.pop() !== 15) throw new Error("memo padding must be F");
    if (nib.some((x) => x >= NIBBLES.length)) throw new Error("bad memo digit");
    memo_no = nib.map((x) => NIBBLES[x]).join("");
  } else if (kind === 1) {
    memo_no = dec.decode(r.take(n));
  } else throw new Error("unknown memo encoding");
  const issued_on = day(r.u(3));
  const match_sha256 = hex(r.take(32));
  const nums = Array.from({ length: r.u(1) }, () => day(r.u(3)));
  const meta_sha256 = hex(r.take(32));
  const leaf_index = r.varint();
  const tree_size = r.varint();
  const proof = Array.from({ length: r.u(1) }, () => r.take(32));
  const root_prefix = r.take(8);
  const signatures = mode === 2 ? Array.from({ length: r.u(1) }, () => r.take(r.u(1))) : [];
  if (signatures.some((x) => x.length < 4)) throw new Error("signature too short");
  if (r.at !== data.length) throw new Error("trailing bytes");
  return { issuer, memo_no, issued_on, match_sha256, nums, meta_sha256, leaf_index, tree_size, proof, root_prefix,
    signatures };
}

// RFC 8785 for this leaf: string, integer and string-array values, ASCII keys sorted. JSON.stringify is the
// reference serialisation RFC 8785 builds on, so it gives the same bytes as src/ledger/leaf.py.
export function leafBytes(p: Payload): Uint8Array {
  const obj: Record<string, unknown> = {
    v: 1, issuer: p.issuer, memo_no: p.memo_no, issued_on: p.issued_on, match_sha256: p.match_sha256,
    nums: p.nums, meta_sha256: p.meta_sha256,
  };
  const sorted = Object.fromEntries(Object.keys(obj).sort().map((k) => [k, obj[k]]));
  return enc.encode(JSON.stringify(sorted));
}

export const leafHash = (leaf: Uint8Array) => sha256(concat(Uint8Array.of(0), leaf));
const nodeHash = (l: Uint8Array, r: Uint8Array) => sha256(concat(Uint8Array.of(1), l, r));

export function verifyInclusion(index: number, size: number, leafH: Uint8Array, proof: Uint8Array[], root: Uint8Array) {
  const r = inclusionRoot(index, size, leafH, proof);
  return r !== null && equal(r, root);
}

/** The root an inclusion proof folds to, or null if the proof has the wrong shape for this tree. */
export function inclusionRoot(index: number, size: number, leafH: Uint8Array, proof: Uint8Array[]) {
  // RFC 9162 §2.1.3.2, with BigInt so trees past 2^31 leaves still shift correctly.
  if (!(index >= 0 && index < size)) return null;
  let fn = BigInt(index), sn = BigInt(size - 1), r = leafH;
  for (const p of proof) {
    if (sn === 0n) return null;
    if (fn & 1n || fn === sn) {
      r = nodeHash(p, r);
      while (fn && !(fn & 1n)) [fn, sn] = [fn >> 1n, sn >> 1n];
    } else r = nodeHash(r, p);
    [fn, sn] = [fn >> 1n, sn >> 1n];
  }
  return sn === 0n ? r : null;
}

type Key = { name: string; id: Uint8Array; type: number; pub: Uint8Array };

export function parseVkey(vkey: string): Key {
  const first = vkey.indexOf("+");
  const second = vkey.indexOf("+", first + 1);
  const name = vkey.slice(0, first);
  const id = Uint8Array.from((vkey.slice(first + 1, second).match(/../g) ?? []).map((h) => parseInt(h, 16)));
  const raw = fromB64(vkey.slice(second + 1));
  const want = sha256(concat(enc.encode(name + "\n"), raw)).slice(0, 4);
  if (raw.length !== 33 || id.length !== 4 || !equal(id, want)) throw new Error(`bad key for ${name}`);
  return { name, id, type: raw[0], pub: raw.slice(1) };
}

export function parseNote(note: string) {
  const split = note.lastIndexOf("\n\n");
  if (split < 0 || !note.endsWith("\n")) throw new Error("malformed note");
  const text = note.slice(0, split + 1);
  const sigs = note.slice(split + 2, -1).split("\n").map((line) => {
    if (!line.startsWith(DASH)) throw new Error("malformed signature line");
    const [name, b64] = line.slice(DASH.length).split(" ");
    return { name, raw: fromB64(b64) };
  });
  return { text, sigs };
}

export function parseCheckpoint(text: string) {
  const lines = text.split("\n");
  if (lines.length < 4 || lines[lines.length - 1] !== "" || !/^(0|[1-9][0-9]*)$/.test(lines[1]))
    throw new Error("malformed checkpoint");
  const root = fromB64(lines[2]);
  if (root.length !== 32) throw new Error("root hash must be 32 bytes");
  return { origin: lines[0], size: Number(lines[1]), root };
}

/** Log signature plus a quorum of witness cosignatures. Returns cosigner names and their timestamps. */
export function verifyCheckpoint(note: string, pins: Pins) {
  const { text, sigs } = parseNote(note);
  const logs = pins.log_vkeys.map(parseVkey).filter((k) => k.type === ED25519);
  const witnesses = pins.witness_vkeys.map(parseVkey).filter((k) => k.type === COSIGNATURE_V1);
  let logOk = false;
  const cosigned = new Map<string, number>();
  for (const { name, raw } of sigs) {
    const log = logs.find((k) => k.name === name && equal(k.id, raw.slice(0, 4)));
    if (log) {
      if (!ed25519.verify(raw.slice(4), enc.encode(text), log.pub)) throw new Error(`invalid log signature`);
      logOk = true;
      continue;
    }
    const w = witnesses.find((k) => k.name === name && equal(k.id, raw.slice(0, 4)));
    if (!w) continue; // unknown keys are ignored
    const payload = raw.slice(4);
    if (payload.length !== 72) throw new Error(`invalid cosignature from ${name}`);
    const t = payload.slice(0, 8).reduce((acc, b) => acc * 256 + b, 0);
    const msg = concat(enc.encode(`cosignature/v1\ntime ${t}\n`), enc.encode(text));
    if (!ed25519.verify(payload.slice(8), msg, w.pub)) throw new Error(`invalid cosignature from ${name}`);
    cosigned.set(name, t);
  }
  if (!logOk) throw new Error("no valid log signature");
  if (cosigned.size < pins.quorum) throw new Error(`${cosigned.size} of ${pins.quorum} required witness cosignatures`);
  return { text, cosigned };
}

/** The cosigned checkpoint a portable payload stands for, rebuilt (src/ledger/qr.py portable_note); null if no
 * pinned log key signed it. Unknown keys' signatures are left out, as a note's reader would ignore them. */
export function portableNote(p: Payload, pins: Pins): string | null {
  const logs = pins.log_vkeys.map(parseVkey);
  const all = [...logs, ...pins.witness_vkeys.map(parseVkey)];
  const named = (s: Uint8Array) => all.find((k) => equal(k.id, s.slice(0, 4)));
  const log = p.signatures.map((s) => logs.find((k) => equal(k.id, s.slice(0, 4)))).find((k) => k);
  const root = inclusionRoot(p.leaf_index, p.tree_size, leafHash(leafBytes(p)), p.proof);
  if (!log || !root) return null;
  const b64 = (b: Uint8Array) => btoa(String.fromCharCode(...b));
  const lines = p.signatures.filter(named).map((s) => `${DASH}${named(s)!.name} ${b64(s)}\n`).join("");
  return `${log.name}\n${p.tree_size}\n${b64(root)}\n\n${lines}`;
}

export function verify(payloadText: string, checkpoints: string[], pins: Pins) {
  const trace: Step[] = [];
  const fail = (step: number, why: string) =>
    (trace.push([step, false, why]), { fields: null, trace, cosigned: null, carried: null });
  const cached = checkpoints;
  let p: Payload;
  try {
    p = unpack(b45decode(payloadText.trim()), pins.issuers);
  } catch (e) {
    return fail(1, `payload: ${(e as Error).message}`);
  }
  trace.push([1, true, "payload parsed"]);
  const leaf = leafBytes(p);
  trace.push([2, true, "leaf rebuilt"]);
  if (p.signatures.length) {
    const rebuilt = portableNote(p, pins); // after the cached ones: a cached checkpoint for this tree is used first
    if (rebuilt) checkpoints = [...checkpoints, rebuilt];
  }
  let found: { note: string; size: number; root: Uint8Array } | null = null;
  for (const note of checkpoints) {
    try {
      const { size, root } = parseCheckpoint(parseNote(note).text);
      if (size === p.tree_size && equal(root.slice(0, 8), p.root_prefix)) {
        found = { note, size, root };
        break;
      }
    } catch {
      continue;
    }
  }
  if (!found) return fail(4, "no cached checkpoint for this tree");
  if (!verifyInclusion(p.leaf_index, found.size, leafHash(leaf), p.proof, found.root))
    return fail(3, "inclusion proof does not lead to the checkpoint's root");
  const carried = cached.includes(found.note) ? null : found.note; // a portable receipt's own checkpoint
  const where = carried ? "carried in the QR" : "cached";
  trace.push([3, true, "inclusion proof checks"], [4, true, `checkpoint for tree size ${found.size}, ${where}`]);
  let cosigned: Map<string, number>;
  try {
    cosigned = verifyCheckpoint(found.note, pins).cosigned;
  } catch (e) {
    return fail(5, (e as Error).message);
  }
  trace.push([5, true, "log signature valid"], [6, true, `cosigned by ${[...cosigned.keys()].sort().join(", ")}`]);
  return { fields: p, trace, cosigned, carried };
}
