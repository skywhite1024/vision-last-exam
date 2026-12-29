"""Stress checks with the true count granted. Not a trained detection model."""

from pathlib import Path
import sys

import cv2
import numpy as np
from PIL import Image
from scipy.optimize import linear_sum_assignment

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
from evaluate import GT, measure


def peaks(response, n):
    # Greedy nonmaximum suppression also prevents double reports.
    a = response[32:992, 32:992].copy()
    points = []
    for _ in range(n):
        _, _, _, (x, y) = cv2.minMaxLoc(a)
        points.append([x + 32, y + 32])
        cv2.circle(a, (x, y), 20, -1e8, -1)
    return points


def matched(points, target, radius):
    """Independent dense assignment, maximizing the number of eligible edges."""
    d2 = ((np.asarray(points, dtype=int)[:, None] * 2 - np.asarray(target)) ** 2).sum(2)
    edges = d2 <= (2 * radius) ** 2
    return int(edges[linear_sum_assignment(edges.astype(int), maximize=True)].sum())


def main():
    cv2.setNumThreads(1)
    rng = np.random.default_rng(5117)
    for key, target in GT.items():
        n = len(target)
        image = np.asarray(Image.open(ROOT / "environment/assets" / f"{key}.png"), dtype=np.float32)
        gray = image.mean(2)
        dog = cv2.GaussianBlur(gray, (0, 0), 6) - cv2.GaussianBlur(gray, (0, 0), 20)
        dx, dy = np.gradient(gray)
        texture = cv2.GaussianBlur(dx**2 + dy**2, (0, 0), 10)
        guesses = {
            "blind": rng.integers(32, 992, size=(n, 2)).tolist(),
            "bright": peaks(dog, n),
            "dark": peaks(-dog, n),
            "texture": peaks(texture, n),
        }
        hits = {}
        for method, points in guesses.items():
            report = measure(points, target)
            hits[method] = report["matched"]
            assert hits[method] == matched(points, target, 24)
        print(key, n, hits)
        for f in sorted((ROOT / "authoring/blind").glob("answer-*.json")):
            import json

            points = json.loads(f.read_text())[key]
            report = measure(points, target)
            assert report["matched"] == matched(points, target, 24)
            print(f.stem, len(points), [matched(points, target, r) for r in (16, 24, 32)])


if __name__ == "__main__":
    main()
