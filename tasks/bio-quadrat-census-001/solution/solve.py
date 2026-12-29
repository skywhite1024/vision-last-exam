"""Reference-only oracle: compute the census from the original annotation boxes."""

from pathlib import Path
import json, sys


def solve(boxes):
    result = {}
    for name, records in boxes.items():
        centers = [(x + w / 2, y + h / 2) for x, y, w, h in records]
        result[name] = [[int(x), int(y)] for x, y in centers if 32 <= x < 992 and 32 <= y < 992]
    return result


if __name__ == "__main__":
    boxes = json.loads(Path(__file__).with_name("boxes.json").read_text())
    (Path(sys.argv[1]) / "answer.json").write_text(json.dumps(solve(boxes)) + "\n")
