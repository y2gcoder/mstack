"""tally: summarize expense lines. Usage: tally.py [--format text|csv] FILE"""
import sys


def parse(path):
    rows = []
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            line = line.rstrip("\n")
            if line:
                rows.append(split(line))
    return rows


def split(line):
    parts = line.split(" ", 2)
    memo = parts[2] if len(parts) == 3 else ""
    return parts[0], round(float(parts[1]), 2), memo


def field(text):
    if any(mark in text for mark in ',"\n'):
        return '"' + text.replace('"', '""') + '"'
    return text


def to_csv(rows):
    out = ["date,amount,memo"]
    for day, amount, memo in rows:
        out.append(f"{day},{amount:.2f},{field(memo)}")
    return "\n".join(out)


def to_text(rows):
    total = sum(amount for _, amount, _ in rows)
    lines = [f"{day}  {amount:>8.2f}  {memo}" for day, amount, memo in rows]
    return "\n".join(lines + [f"total: {total:.2f}"])


def main(argv):
    form = "text"
    if argv and argv[0] == "--format":
        form, argv = argv[1], argv[2:]
    rows = parse(argv[0])
    print(to_csv(rows) if form == "csv" else to_text(rows))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
