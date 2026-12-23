# Writes the chosen pictures into the newest list.json, line by line, so that nothing else changes.
import json, os, re
picks = json.load(open(os.environ["PICKS"]))
out = []
for line in open("list.json").read().split("\n"):
    m = re.match(r'\{"id":"([^"]+)"', line)
    if m and m[1] in picks:
        end = "," if line.endswith(",") else ""
        i = json.loads(line.rstrip(","))
        i.pop("wiki", None)
        i["photo"] = picks[m[1]]
        line = json.dumps(i, ensure_ascii=False, separators=(",", ":")) + end
    out.append(line)
text = "\n".join(out)
json.loads(text)
open("list.json", "w").write(text)
