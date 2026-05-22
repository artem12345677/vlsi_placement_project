from typing import List, Tuple
Block = Tuple[int, int]
PlacedBlock = Tuple[int, int, int, int]

def _overlaps(a: PlacedBlock, b: PlacedBlock) -> bool:
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    return not (ax + aw <= bx or bx + bw <= ax or ay + ah <= by or (by + bh <= ay))

def pack_bottom_left(order: List[int], rotations: List[int], blocks: List[Block]) -> Tuple[List[PlacedBlock], int]:
    placed: List[PlacedBlock] = []
    for idx in order:
        w, h = blocks[idx]
        if rotations[idx]:
            w, h = (h, w)
        candidates = [(0, 0)]
        for px, py, pw, ph in placed:
            candidates.append((px + pw, py))
            candidates.append((px, py + ph))
        candidates.sort(key=lambda p: (max(p[0] + w, p[1] + h), p[1], p[0]))
        chosen = None
        for cx, cy in candidates:
            cand = (cx, cy, w, h)
            if all((not _overlaps(cand, p) for p in placed)):
                chosen = (cx, cy)
                break
        if chosen is None:
            top = max((py + ph for _, py, _, ph in placed), default=0)
            chosen = (0, top)
        placed.append((chosen[0], chosen[1], w, h))
    W = max((x + w for x, _, w, _ in placed))
    H = max((y + h for _, y, _, h in placed))
    return (placed, max(W, H))
