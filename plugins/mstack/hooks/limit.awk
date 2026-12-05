# With utf8.awk and -v max=<bytes>: copies stdin, at most max bytes, ending on
# a character boundary and without bytes that are not valid UTF-8.
{ buf = buf (NR > 1 ? "\n" : "") $0 }
END { printf "%s", utf8_scrub(utf8_cut(buf, max)) }
