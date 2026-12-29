"""Deterministic, exact grading. Do not coerce strings, floats or booleans."""

import json
from pathlib import Path
import sys

LIMIT = 65536
GT = json.loads(Path(__file__).with_name("gt.json").read_text("utf-8"))


def reject(_):
    raise ValueError("invalid value")


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate key")
    return obj


def measure(predicted, target):
    # Annotation centers are stored in half pixels. Keep every comparison integral.
    from scipy.sparse import csr_matrix
    from scipy.sparse.csgraph import maximum_bipartite_matching
    import numpy as np

    p = 2 * np.asarray(predicted, dtype=np.int64).reshape(-1, 2)
    g = np.asarray(target, dtype=np.int64)
    valid = ((p[:, None] - g[None, :]) ** 2).sum(axis=2) <= 48**2
    matches = maximum_bipartite_matching(csr_matrix(valid), perm_type="column")
    hits = int((matches >= 0).sum())
    return {"matched": hits, "submitted": len(p), "reference": len(g), "pass": accept(hits, len(p), len(g))}


def accept(h, p, g):
    return 5 * h >= 4 * p and 5 * h >= 4 * g and 10 * abs(p - g) <= g


def grade(raw):
    try:
        if len(raw) > LIMIT:
            raise ValueError("oversize")
        got = json.loads(
            raw.decode("utf-8"), object_pairs_hook=unique, parse_constant=reject, parse_float=reject
        )
        if type(got) is not dict or got.keys() != GT.keys():
            raise ValueError("wrong key set")
        for points in got.values():
            if type(points) is not list or len(points) > 512:
                raise ValueError("invalid list")
            if any(
                type(p) is not list or len(p) != 2 or any(type(x) is not int or not 32 <= x < 992 for x in p)
                for p in points
            ):
                raise ValueError("invalid point")
            if len(set(map(tuple, points))) != len(points):
                raise ValueError("duplicate point")
    except (ValueError, RecursionError, OverflowError):
        return {"valid": False, "reward": 0}

    scenes = {k: measure(got[k], gt) for k, gt in GT.items()}
    return {"valid": True, "reward": int(all(row["pass"] for row in scenes.values())), "scenes": scenes}


if __name__ == "__main__":
    answer, report, reward = map(Path, sys.argv[1:])
    try:
        with answer.open("rb") as f:
            raw = f.read(LIMIT + 1)
    except OSError:
        raw = b""
    result = grade(raw)
    report.write_text(json.dumps(result) + "\n", encoding="utf-8")
    reward.write_text(str(result["reward"]) + "\n", encoding="ascii")
