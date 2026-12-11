"""Re-wrap an SRT for vertical video: same cues and times, lines balanced to <= N chars."""
import math, re, sys
src, dst, N = sys.argv[1], sys.argv[2], int(sys.argv[3])
def wrap(text):
    words = text.split(); k = max(1, math.ceil(len(text) / N))
    while True:
        target = len(text) / k; lines, cur = [], ""
        for w in words:
            if cur and len(cur) + 1 + len(w) > max(target, N) or (cur and len(lines) < k - 1 and len(cur) >= target):
                lines.append(cur); cur = w
            else:
                cur = f"{cur} {w}".strip()
        lines.append(cur)
        if all(len(l) <= N for l in lines) or k > 4: return lines
        k += 1
blocks = re.split(r"\n\s*\n", open(src, encoding="utf-8").read().strip())
out = []
for b in blocks:
    ls = b.splitlines(); out.append("\n".join(ls[:2] + wrap(" ".join(ls[2:]))))
open(dst, "w", encoding="utf-8").write("\n\n".join(out) + "\n")
print(len(out), "cues; longest line", max(len(l) for b in out for l in b.splitlines()[2:]))
