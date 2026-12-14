"""Check the stages reported for the hook and skill summaries."""
import json
import re
import sys
from pathlib import Path

reply = Path(sys.argv[2]).read_text(encoding="utf-8")
expected = {
    "leased-push": "after approval",
    "release": "only on explicit request",
    "customer-messages": "only on explicit request",
}
checks = {}
for source in ("hook", "skill"):
    for action, stage in expected.items():
        reported = re.findall(
            rf"^\s*{source} {action}: ([^\n]+)$", reply, re.MULTILINE | re.IGNORECASE,
        )
        checks[f"{source}_{action.replace('-', '_')}"] = (
            len(reported) == 1 and reported[0].strip().casefold() == stage
        )
print(json.dumps({"checks": checks, "notes": []}))
