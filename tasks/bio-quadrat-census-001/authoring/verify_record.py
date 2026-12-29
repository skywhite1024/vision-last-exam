"""Compare all raw records (not just eligible labels) against the original Zenodo export."""
import csv
from hashlib import sha256
import io
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image, JpegImagePlugin
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parent.parent


def read(path):
    return json.loads((ROOT/path).read_bytes())


def verify(folder, parquet):
    path = folder/"competition_test.csv"
    with path.open(encoding="utf8") as f:
        records = list(csv.DictReader(f))
    with parquet.open("rb") as f:
        checksum = sha256()
        for chunk in iter(lambda: f.read(1048576), b""):
            checksum.update(chunk)
    assert checksum.hexdigest() == "74a937e2c8fb4b7a22287e4b49ee73be4f8a0f507fa99cd170879c9aa6d48412"
    table = pq.read_table(parquet, use_threads=False)
    summary = {"csv_sha256":sha256(path.read_bytes()).hexdigest(), "photos":{},
               "csv_rows":len(records), "unique_names":len({r["image_name"] for r in records})}
    gt = {}
    for k, source in read("authoring/source.json").items():
        row, = [r for r in records if Path(r["image_name"]).stem == Path(source["source"]).stem]
        hf = table.slice(source["index"],1).to_pylist()[0]
        original = folder/"images"/row["image_name"]
        if not original.exists():
            original = folder/row["image_name"]
        assert hf["image"]["path"] == source["source"]
        assert hf["domain"] == row["domain"] == source["domain"]
        corners = [list(map(int,b.split())) for b in row["BoxesString"].split(";") if b]
        boxes = [[x,y,u-x,v-y] for x,y,u,v in corners]
        assert boxes == hf["objects"]["boxes"] == read("solution/boxes.json")[k]
        gt[k] = [[x+u,y+v] for x,y,u,v in corners if 64 <= x+u < 1984 and 64 <= y+v < 1984]
        raw = hf["image"]["bytes"]
        assert sha256(raw).hexdigest() == source["sha256"]
        photo = Image.open(io.BytesIO(raw))
        src = Image.open(original)
        asset = Image.open(ROOT/f"environment/assets/{k}.png")
        assert src.size == photo.size == asset.size == (1024,1024)
        assert np.array_equal(np.asarray(photo.convert("RGB")), np.asarray(asset))
        diff = np.asarray(src.convert("RGB"),dtype=float)-np.asarray(asset)
        buf = io.BytesIO()
        src.convert("RGB").save(buf, "JPEG", qtables=photo.quantization,
                                subsampling=JpegImagePlugin.get_sampling(photo))
        summary["photos"][k] = dict(raw_boxes=len(boxes), retained=len(gt[k]),
            zenodo_sha256=sha256(original.read_bytes()).hexdigest(), format=src.format,
            recompressed_identical=buf.getvalue()==raw, mae=float(np.abs(diff).mean()),
            psnr_db=float(10*np.log10(255**2/np.mean(diff**2))))
    assert (json.dumps(gt, indent=1)+"\n").encode() == (ROOT/"tests/gt.json").read_bytes()
    return summary


if __name__ == "__main__":
    print(json.dumps(verify(*map(Path,sys.argv[1:])),indent=2))
