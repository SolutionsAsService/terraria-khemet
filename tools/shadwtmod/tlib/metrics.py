"""metrics: the gdada Art/Colossus measurements for a mod's sprites, printed with their denominators.

For every sprite (frame 0): drawn area, bbox fill, enclosed gap pixels (transparent holes the outside cannot reach), colours (outline included), and the
pairwise silhouette difference (pixels in one and not the other, after centring on the bottom-centre) against the nearest neighbour in the same group.
Near-twin threshold: 10 percent of the larger sprite's area, as the Colossus rule scales it (gdada colossus-craft, scaled with area).
A metric that flags nearly everything or nothing is the metric to fix first (gdada sprite L6): the counts are printed over their denominators.
"""


def sil(c):
    return {(i % c.w, i // c.w) for i, p in enumerate(c.px) if p[3] > 0}


def stats(c):
    s = sil(c)
    if not s:
        return {"area": 0, "fill": 0.0, "gaps": 0, "colours": 0}
    xs, ys = [x for x, _ in s], [y for _, y in s]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    box = (x1 - x0 + 1) * (y1 - y0 + 1)
    seen, stack = set(), []
    for x in range(x0 - 1, x1 + 2):
        for y in (y0 - 1, y1 + 1):
            stack.append((x, y))
    for y in range(y0 - 1, y1 + 2):
        for x in (x0 - 1, x1 + 1):
            stack.append((x, y))
    while stack:
        x, y = stack.pop()
        if (x, y) in seen or (x, y) in s or not (x0 - 1 <= x <= x1 + 1 and y0 - 1 <= y <= y1 + 1):
            continue
        seen.add((x, y))
        stack += [(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)]
    gaps = box - len(s) - sum(1 for (x, y) in seen if x0 <= x <= x1 and y0 <= y <= y1)
    cols = {tuple(p[:3]) for p in c.px if p[3] > 0}
    return {"area": len(s), "fill": len(s) / box, "gaps": gaps, "colours": len(cols), "w": x1 - x0 + 1, "h": y1 - y0 + 1}


def distance(a, b):
    """Silhouette difference after aligning bottom-centres."""
    def norm(c):
        s = sil(c)
        if not s:
            return set()
        y1 = max(y for _, y in s)
        cx = (min(x for x, _ in s) + max(x for x, _ in s)) // 2
        return {(x - cx, y - y1) for x, y in s}
    A, B = norm(a), norm(b)
    return len(A ^ B)


def report(groups):
    """groups {name: [(label, canvas)]}. Returns text."""
    out = []
    for g, cells in groups.items():
        if not cells:
            continue
        out.append(f"== {g} ({len(cells)} sprites)")
        sts = [stats(c) for _, c in cells]
        twins = 0
        for i, (lab, c) in enumerate(cells):
            best, bj = None, None
            for j, (lab2, c2) in enumerate(cells):
                if i == j:
                    continue
                d = distance(c, c2)
                if best is None or d < best:
                    best, bj = d, lab2
            thr = 0.10 * max(sts[i]["area"], 1)
            flag = "NEAR-TWIN" if best is not None and best < thr else ""
            twins += 1 if flag else 0
            st = sts[i]
            out.append(f"  {lab:<22} {c.w}x{c.h}  area {st['area']:>5}  fill {st['fill']*100:>3.0f}%  gaps {st['gaps']:>4}  colours {st['colours']:>3}  nearest {bj or '-':<20} {best if best is not None else '-':>5} {flag}")
        out.append(f"  near twins: {twins} of {len(cells)}")
    return "\n".join(out)
