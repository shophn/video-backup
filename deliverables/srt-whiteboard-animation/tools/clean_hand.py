"""Derive a text-free copy of the skill's drawing-hand.png (MIT): repaint the marker's
white barrel with its own cross-barrel shading, which removes the printed characters.
The original asset is left untouched."""
import sys, cv2, numpy as np
src, dst = sys.argv[1], sys.argv[2]
im = cv2.imread(src, cv2.IMREAD_UNCHANGED)            # BGRA
bgr, a = im[:, :, :3].copy(), im[:, :, 3]
gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
white = ((gray > 215) & (a > 200)).astype(np.uint8)
n, lab, stats, _ = cv2.connectedComponentsWithStats(white, 8)
body = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
hull = cv2.convexHull(cv2.findNonZero((lab == body).astype(np.uint8)))
barrel = np.zeros_like(gray); cv2.fillConvexPoly(barrel, hull, 1)
barrel = cv2.erode(barrel, np.ones((9, 9), np.uint8))   # keep the outline
ys, xs = np.nonzero(barrel)
P = np.stack([xs, ys], 1).astype(np.float64); c = P.mean(0)
_, _, vt = np.linalg.svd(P - c, full_matrices=False)
nrm = vt[1]                                            # across the barrel
d = np.round((P - c) @ nrm).astype(int); d -= d.min()
clean = gray[ys, xs] > 215                             # barrel pixels without ink
prof = np.zeros((d.max() + 1, 3)); have = np.zeros(d.max() + 1, bool)
for k in range(d.max() + 1):
    sel = (d == k) & clean
    if sel.sum() >= 5: prof[k] = np.median(bgr[ys[sel], xs[sel]], 0); have[k] = True
idx = np.arange(len(prof))
for ch in range(3): prof[:, ch] = np.interp(idx, idx[have], prof[have, ch])
bgr[ys, xs] = prof[d].astype(np.uint8)
bgr = np.where(barrel[..., None] > 0, cv2.GaussianBlur(bgr, (3, 3), 0), bgr)
cv2.imwrite(dst, np.dstack([bgr, a]))
print("barrel px", len(xs), "profile bins", len(prof), "bins with data", int(have.sum()))
