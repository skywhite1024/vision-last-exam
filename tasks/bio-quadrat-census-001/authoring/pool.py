"""Exploratory multi-pass pooling of submissions. Not a separate blind trial."""
import json
from pathlib import Path
import numpy as np
from scipy.optimize import linear_sum_assignment
from scipy.spatial.distance import cdist


def fuse(lists, radius, support):
    clusters = [[p] for p in lists[0]]
    for points in lists[1:]:
        d = cdist([np.median(c, axis=0) for c in clusters], points)
        used = set()
        for i, j in zip(*linear_sum_assignment(np.where(d<=radius, d, radius*513))):
            if d[i,j] <= radius:
                clusters[i].append(points[j])
                used.add(j)
        clusters.extend([p] for j,p in enumerate(points) if j not in used)
    return [list(p) for p in sorted({tuple(np.median(c,axis=0).round().astype(int).tolist())
                                    for c in clusters if len(c)>=support})]


if __name__ == "__main__":
    blind = Path(__file__).with_name("blind")
    attempts = [json.loads((blind/f"answer-{i}.json").read_bytes()) for i in range(1,6)]
    result = {}
    for n in (3,5):
        for radius in (12,16,20,24,32):
            for votes in (1,2,3):
                result[f"{n}-{radius}-{votes}"] = {
                    k:fuse([s[k] for s in attempts[:n]],radius,votes) for k in attempts[0]}
    print(json.dumps(result))
