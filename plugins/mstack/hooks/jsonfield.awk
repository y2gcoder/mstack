# Prints the decoded string value of the first "key" in a JSON document read
# on stdin. Enough for hook payloads; not a parser. Run with LC_ALL=C.
# Exit status: 0 the value was found and ends, 1 the key is absent, 2 the key
# is there but its value is not a string that ends (a broken document).
# \uXXXX becomes UTF-8, a surrogate pair becomes one character, and a lone
# surrogate becomes U+FFFD.
{ buf = buf (NR > 1 ? "\n" : "") $0 }

function hex4(s,    i, v, d) {
  if (length(s) < 4) return -1
  v = 0
  for (i = 1; i <= 4; i++) {
    d = index("0123456789abcdef", tolower(substr(s, i, 1)))
    if (d == 0) return -1
    v = v * 16 + d - 1
  }
  return v
}

function chr(n) { return sprintf("%c", n) }

function enc(cp) {
  if (cp < 128) return cp == 0 ? "" : chr(cp)
  if (cp < 2048) return chr(192 + int(cp / 64)) chr(128 + cp % 64)
  if (cp < 65536) return chr(224 + int(cp / 4096)) chr(128 + int(cp / 64) % 64) chr(128 + cp % 64)
  return chr(240 + int(cp / 262144)) chr(128 + int(cp / 4096) % 64) chr(128 + int(cp / 64) % 64) chr(128 + cp % 64)
}

END {
  pat = "\"" key "\"[ \t\n]*:[ \t\n]*"
  if (!match(buf, pat)) exit 1
  s = substr(buf, RSTART + RLENGTH)
  if (substr(s, 1, 1) != "\"") exit 2
  s = substr(s, 2)
  n = length(s); out = ""; done = 0
  for (i = 1; i <= n; i++) {
    c = substr(s, i, 1)
    if (c == "\"") { done = 1; break }
    if (c == "\\") {
      i++; c = substr(s, i, 1)
      if (c == "n") c = "\n"
      else if (c == "t") c = "\t"
      else if (c == "r" || c == "b" || c == "f") c = ""
      else if (c == "u") {
        cp = hex4(substr(s, i + 1, 4)); i += 4
        if (cp < 0) c = "?"
        else if (cp >= 55296 && cp < 56320 && substr(s, i + 1, 2) == "\\u" && (lo = hex4(substr(s, i + 3, 4))) >= 56320 && lo < 57344) {
          c = enc(65536 + (cp - 55296) * 1024 + (lo - 56320)); i += 6
        }
        else if (cp >= 55296 && cp < 57344) c = enc(65533)
        else c = enc(cp)
      }
    }
    out = out c
  }
  if (!done) exit 2
  printf "%s", out
  exit 0
}
