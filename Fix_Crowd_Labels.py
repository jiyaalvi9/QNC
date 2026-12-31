"""
Rebuilds the CrowdHuman labels from the original human annotations.

Your downloaded copy has labels guessed by another AI model. This script reads
annotation_train.odgt (boxes drawn by people) and makes a NEW folder with
correct YOLO labels and smaller images, plus a zip to upload to Kaggle.
Your original dataset folder is not changed.

Run:
  python Fix_Crowd_Labels.py --dataset "<CrowdHuman dataset folder>" --odgt annotation_train.odgt
"""
import argparse
import json
import random
import shutil
import sys
from pathlib import Path

import cv2


def read_odgt(path):
    """image id -> list of visible-person boxes [x, y, w, h] in pixels."""
    people = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            row = json.loads(line)
            boxes = []
            for g in row.get("gtboxes", []):
                # "mask" = reflections, posters, unclear crowds: not countable people
                if g.get("tag") != "person" or g.get("extra", {}).get("ignore", 0):
                    continue
                boxes.append(g["vbox"])
            people[row["ID"]] = boxes
    return people


def to_yolo(box, w, h):
    x1, y1 = max(0, box[0]), max(0, box[1])
    x2, y2 = min(w, box[0] + box[2]), min(h, box[1] + box[3])
    if x2 - x1 < 2 or y2 - y1 < 2:
        return None
    return f"0 {(x1+x2)/2/w:.6f} {(y1+y2)/2/h:.6f} {(x2-x1)/w:.6f} {(y2-y1)/h:.6f}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", required=True, help="your CrowdHuman dataset folder")
    ap.add_argument("--odgt", required=True, help="path to annotation_train.odgt")
    ap.add_argument("--out", default="crowd_fixed", help="new folder to create")
    ap.add_argument("--images", type=int, default=5000, help="how many images to use (0 = all)")
    ap.add_argument("--size", type=int, default=960, help="longest image side in pixels")
    a = ap.parse_args()

    out = Path(a.out)
    if out.exists():
        sys.exit(f"'{out}' already exists. Delete it or choose another name with --out.")
    if not Path(a.odgt).is_file():
        sys.exit(f"Cannot find {a.odgt}. Check the path to annotation_train.odgt.")

    found = {}
    for split in ("train", "val", "test"):
        for d in Path(a.dataset).rglob(f"{split}/images"):
            found.setdefault(split, []).extend(sorted(d.glob("*.jpg")))
    total = sum(len(v) for v in found.values())
    if not total:
        sys.exit(f"No train/images, val/images or test/images folders with .jpg files in {a.dataset}")

    people = read_odgt(a.odgt)
    matched = {s: [p for p in v if p.stem in people] for s, v in found.items()}
    n_match = sum(len(v) for v in matched.values())
    print(f"Images found: {total}   with human annotations: {n_match}")
    if n_match < total * 0.5:
        sys.exit("Fewer than half the images match this annotation file, so I stopped.\n"
                 "Check that it is annotation_train.odgt, not annotation_val.odgt.")

    keep = 1.0 if a.images <= 0 else min(1.0, a.images / n_match)
    rng = random.Random(0)
    old_total = new_total = done = 0
    for split, files in matched.items():
        files = files[:]
        rng.shuffle(files)
        files = files[:max(1, round(len(files) * keep))] if files else []
        (out / split / "images").mkdir(parents=True)
        (out / split / "labels").mkdir(parents=True)
        for p in files:
            img = cv2.imread(str(p), cv2.IMREAD_COLOR | cv2.IMREAD_IGNORE_ORIENTATION)
            if img is None:
                print("  skipped unreadable image:", p.name)
                continue
            h, w = img.shape[:2]
            lines = [s for s in (to_yolo(b, w, h) for b in people[p.stem]) if s]
            scale = a.size / max(h, w)
            if scale < 1:
                img = cv2.resize(img, (max(1, round(w*scale)), max(1, round(h*scale))),
                                 interpolation=cv2.INTER_AREA)
            name = p.stem.replace(",", "_")
            cv2.imwrite(str(out / split / "images" / f"{name}.jpg"), img,
                        [cv2.IMWRITE_JPEG_QUALITY, 88])
            (out / split / "labels" / f"{name}.txt").write_text("\n".join(lines))
            old = p.parent.parent / "labels" / f"{p.stem}.txt"
            if old.is_file():
                old_total += sum(l.split()[0] == "0" for l in old.read_text().splitlines() if l.strip())
            new_total += len(lines)
            done += 1
            if done % 500 == 0:
                print(f"  {done} images done")

    (out / "data.yaml").write_text(
        "train: train/images\nval: val/images\ntest: test/images\nnames:\n  0: person\n")
    print("Making the zip...")
    z = shutil.make_archive(str(out), "zip", out)

    print(f"\nImages written:            {done}")
    print(f"People per image, before:  {old_total/max(done,1):.1f}")
    print(f"People per image, now:     {new_total/max(done,1):.1f}")
    print(f"Folder: {out.resolve()}")
    print(f"Upload this to Kaggle: {z}  ({Path(z).stat().st_size/1e6:.0f} MB)")


if __name__ == "__main__":
    main()
