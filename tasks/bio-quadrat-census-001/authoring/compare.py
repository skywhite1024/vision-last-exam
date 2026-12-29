"""Score previously emitted control predictions. Val labels never enter visual.py."""
import csv
from hashlib import sha256
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"tests"))
from evaluate import grade, measure


def val_rows(root):
    def rows(name):
        with (root/f"competition_{name}.csv").open() as f:
            return list(csv.DictReader(f))
    val = rows("val")
    names = {r["image_name"] for r in val} - {r["image_name"] for r in rows("test")}
    chosen = sorted(names, key=lambda n: sha256(("A1-val-"+n).encode()).digest())[:6]
    return {f"{i:02}":next(r for r in val if r["image_name"]==n)
            for i,n in enumerate(chosen,1)}


def compare(predictions, records=None):
    for method, points in predictions.items():
        if records is None:
            result = grade(json.dumps(points).encode())
            assert result["valid"]
            scores = result["scenes"]
        else:
            assert set(records)==set(points)
            scores = {}
            for k,row in records.items():
                corners = [map(int,b.split()) for b in row["BoxesString"].split(";") if b]
                refs = [[x+u,y+v] for x,y,u,v in corners if 64<=x+u<1984 and 64<=y+v<1984]
                scores[k] = measure(points[k],refs)
        matched, submitted, total = [sum(r[name] for r in scores.values())
                                     for name in ("matched","submitted","reference")]
        print(method, sum(r["pass"] for r in scores.values()), matched, submitted, total,
              f"{2*matched/(submitted+total):.4f}")


if __name__=="__main__":
    if sys.argv[1]=="prepare":
        root, dest = map(Path,sys.argv[2:])
        dest.mkdir()
        for k, row in val_rows(root).items():
            (dest/f"{k}.png").write_bytes((root/"images"/row["image_name"]).read_bytes())
    else:
        compare(json.loads(Path(sys.argv[1]).read_bytes()),
                val_rows(Path(sys.argv[2])) if len(sys.argv)>2 else None)
