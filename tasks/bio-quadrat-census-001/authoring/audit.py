"""Re-score all five submissions; never change the underlying population."""
from pathlib import Path
import json
from itertools import combinations
import sys

import numpy as np
from PIL import Image
from scipy.optimize import linear_sum_assignment
from scipy.spatial.distance import cdist

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT/"tests"))
from evaluate import GT, grade


def iou(a, b):
    x, y, w, h = a
    u, v, s, t = b
    overlap = max(0, min(x+w, u+s)-max(x, u))*max(0, min(y+h, v+t)-max(y, v))
    return overlap/(w*h+s*t-overlap)


def assignment(dist, radius):
    d2 = dist**2
    penalty = radius**2 * (min(dist.shape)+1) + 1
    return {int(i):int(j) for i, j in zip(*linear_sum_assignment(np.where(
        dist <= radius, d2, penalty))) if dist[i, j] <= radius}


def image_margin(k, boxes):
    im = np.asarray(Image.open(ROOT/f"environment/assets/{k}.png"))
    fg = im.max(axis=2)>8
    left = fg.argmax(axis=1)
    right = fg.shape[1]-fg[:,::-1].argmax(axis=1)
    # Some photographs have masked strips internal to the nominal frame.
    return {i for i,(x,y,w,h) in enumerate(boxes)
            if (np.median(left[y:y+h]) >= 32 and x <= np.median(left[y:y+h])+4)
            or (np.median(right[y:y+h]) <= 992 and x+w >= np.median(right[y:y+h])-4)}


def inspect():
    boxes = json.loads((ROOT/"solution/boxes.json").read_bytes())
    blind = ROOT/"authoring/blind"
    trials = []
    for i in range(1, 6):
        raw = (blind/f"answer-{i}.json").read_bytes()
        report = grade(raw)
        assert report["valid"] and report == json.loads((blind/f"grading-{i}.json").read_bytes())
        trials.append((json.loads(raw), report))
    rows = {}
    for k, target in GT.items():
        g = np.array(target)/2
        selected = [[x,y,w,h] for x,y,w,h in boxes[k] if 32 <= x+w/2 < 992 and 32 <= y+h/2 < 992]
        assert [[2*x+w,2*y+h] for x,y,w,h in selected] == target
        assert len(set(map(tuple, target))) == len(target)
        pairs = [(i,j,iou(a,b),float(np.linalg.norm(g[i]-g[j])))
                 for (i,a),(j,b) in combinations(enumerate(selected), 2)]
        overlaps = [p for p in pairs if p[2] > 0.5]
        tiny = {i for i, (x,y,w,h) in enumerate(selected) if w*h < 500}
        edge = {i for i, (x,y,w,h) in enumerate(selected) if min(x,y,1024-x-w,1024-y-h) == 0}
        rim = {i for i, (x,y) in enumerate(g) if min(x,y) < 48 or max(x,y) >= 976}
        close = {idx for i,j,_,_ in overlaps for idx in (i,j)}
        padding = image_margin(k,selected)
        flagged = tiny | edge | rim | close | padding
        all_centers = np.array([[x+w/2,y+h/2] for x,y,w,h in boxes[k]])
        # Worst-case membership changes under independent coordinate perturbations.
        possible = {}
        for error in (0, 0.5, 1, 2, 4, 8):
            lower = ((all_centers >= 32+error) & (all_centers < 992-error)).all(1).sum()
            upper = ((all_centers >= 32-error) & (all_centers < 992+error)).all(1).sum()
            possible[error] = [int(lower),int(upper)]
        runs, nearest, missed = [], [], []
        for submission, report in trials:
            p = submission[k]
            d = cdist(g, p)
            nearest.append(d.min(axis=1))
            hits = {r:len(assignment(d, r)) for r in (8,16,20,24,28,32,48)}
            mapping = assignment(d, 24)
            missed.append([i for i in range(len(g)) if i not in mapping])
            h, n, m = hits[24], len(p), len(g)
            assert h == report["scenes"][k]["matched"]
            gates = [5*h>=4*n, 5*h>=4*m, 10*abs(n-m)<=m]
            assert all(gates) == report["scenes"][k]["pass"]
            runs.append(dict(n=n, hits=hits, gates=gates, misses=missed[-1],
                             count_deficit=max(0, (9*m+9)//10-n),
                             unpaired=[pt for j,pt in enumerate(p) if j not in mapping.values()]))
        best = np.min(nearest, axis=0)
        common = sorted(set.intersection(*map(set,missed)))
        no_edge = np.flatnonzero(best>24).tolist()
        rows[k] = dict(raw=len(boxes[k]), eligible=len(g), trials=runs,
                       possible_membership=possible, masked_margin=sorted(padding),
                       common_missed=common, no_possible_match=no_edge,
                       no_possible_32=np.flatnonzero(best>32).tolist(),
                       unflagged_no_possible_24=sorted(set(no_edge)-flagged),
                       nearest=np.round(np.array(nearest).T, 3).tolist(), selected=selected,
                       near_pairs=[p for p in pairs if p[3] <= 24],
                       overlap_pairs=overlaps, edge=sorted(edge), rim=sorted(rim),
                       small=sorted(tiny), flagged=sorted(flagged))
    return rows


if __name__ == "__main__":
    result = inspect()
    grid = [[x,y] for x in range(80,992,96) for y in range(80,992,96)]
    print("Fixed lattice:",grade(json.dumps({f"{i:02}":grid for i in range(1,7)}).encode()),file=sys.stderr)
    print(json.dumps(result, indent=1))
