# Byte-level UTF-8 helpers for awk run with LC_ALL=C (length and substr count
# bytes). Used with -f beside another awk file.

# The byte table is built on first use, so a call that never cuts or scrubs pays nothing.
function u8_init(    k) {
  if (u8ready) return
  for (k = 1; k < 256; k++) u8ord[sprintf("%c", k)] = k
  u8ready = 1
}

function u8_cont(ch) { return (ch in u8ord) && u8ord[ch] >= 128 && u8ord[ch] < 192 }

# s cut to at most max bytes, never in the middle of a character.
function utf8_cut(s, max,    k) {
  if (length(s) <= max) return s
  u8_init()
  k = max
  while (k > 0 && u8_cont(substr(s, k + 1, 1))) k--
  return substr(s, 1, k)
}

# s without any byte that is not part of a well-formed UTF-8 sequence.
function utf8_scrub(s,    i, n, ch, b, need, lo, hi, ok, j, c2, b2, out) {
  u8_init()
  n = length(s); out = ""; i = 1
  while (i <= n) {
    ch = substr(s, i, 1)
    if (!(ch in u8ord)) { i++; continue }
    b = u8ord[ch]
    if (b < 128) { out = out ch; i++; continue }
    if (b >= 194 && b <= 223) need = 1
    else if (b >= 224 && b <= 239) need = 2
    else if (b >= 240 && b <= 244) need = 3
    else { i++; continue }
    lo = 128; hi = 191
    if (b == 224) lo = 160
    else if (b == 237) hi = 159
    else if (b == 240) lo = 144
    else if (b == 244) hi = 143
    ok = 1
    for (j = 1; j <= need; j++) {
      c2 = substr(s, i + j, 1)
      b2 = (c2 in u8ord) ? u8ord[c2] : -1
      if (j == 1) { if (b2 < lo || b2 > hi) { ok = 0; break } }
      else if (b2 < 128 || b2 > 191) { ok = 0; break }
    }
    if (ok) { out = out substr(s, i, need + 1); i += need + 1 } else i++
  }
  return out
}
