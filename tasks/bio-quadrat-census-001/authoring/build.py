"""Rebuild the six anonymous frames and preserve the publisher's integer coordinates."""

import json, hashlib, random, io, sys
from pathlib import Path
from PIL import Image
import pyarrow.parquet as pq


def build(source, out):
    assert (
        hashlib.sha256(source.read_bytes()).hexdigest()
        == "74a937e2c8fb4b7a22287e4b49ee73be4f8a0f507fa99cd170879c9aa6d48412"
    )
    table = pq.read_table(source)
    rows = [0, 2, 42, 57, 91, 261]
    random.Random(77316).shuffle(rows)
    for d in ["environment/assets", "solution", "tests", "authoring"]:
        (out / d).mkdir(parents=True, exist_ok=True)
    answers, records, boxes = {}, {}, {}
    for j, i in enumerate(rows, 1):
        key = f"{j:02}"
        entry = table.slice(i, 1).to_pylist()[0]
        raw = entry["image"]["bytes"]
        im = Image.open(io.BytesIO(raw))
        assert im.size == (1024, 1024)
        rgb = im.convert("RGB")
        rgb.info.clear()
        rgb.save(out / f"environment/assets/{key}.png")
        labels = entry["objects"]["boxes"]
        assert all(0 <= x < x + w <= 1024 and 0 <= y < y + h <= 1024 for x, y, w, h in labels)
        targets = [[2 * x + w, 2 * y + h] for x, y, w, h in labels]
        answers[key] = [p for p in targets if all(64 <= z < 1984 for z in p)]
        boxes[key] = labels
        records[key] = dict(
            index=i,
            source=entry["image"]["path"],
            domain=entry["domain"],
            sha256=hashlib.sha256(raw).hexdigest(),
        )
    for name, data in [("authoring/source", records), ("solution/boxes", boxes), ("tests/gt", answers)]:
        (out / (name + ".json")).write_text(json.dumps(data, indent=1) + "\n")
    print({k: len(g) for k, g in answers.items()})


if __name__ == "__main__":
    build(Path(sys.argv[1]), Path(sys.argv[2]))
