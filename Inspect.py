"""Print a summary of your dataset folders so training can be set up correctly.

    python Inspect.py "C:\\Users\\javer\\QNC_project\\QNC_trainntest"

Give it the folder that holds "CrowdHuman dataset" and "Queue Wait-Time" (keep the quotes, the names have spaces).
It only reads. Nothing is changed or copied. Copy the whole output and paste it back into the chat.
"""
import collections
import csv
import os
import sys
from pathlib import Path

IMAGE_EXT = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
MAX_FILES = 400_000   # safety stop for enormous folders


def walk_counts(root):
    """Count files by extension and by parent folder, below root."""
    by_ext, by_dir, seen = collections.Counter(), collections.Counter(), 0
    for dirpath, _, files in os.walk(root):
        for f in files:
            seen += 1
            if seen > MAX_FILES:
                return by_ext, by_dir, True
            by_ext[Path(f).suffix.lower() or "(none)"] += 1
            by_dir[os.path.relpath(dirpath, root)] += 1
    return by_ext, by_dir, False


def show_yaml(path):
    print(f"\n  YAML: {path}")
    for i, line in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines()):
        if i >= 30:
            print("    ...")
            break
        print("    " + line)


def show_labels(root):
    """Look at YOLO label .txt files: class ids used and one sample."""
    label_dirs = [p for p in root.rglob("labels") if p.is_dir()]
    for d in label_dirs[:6]:
        files = [f for f in d.rglob("*.txt")]
        if not files:
            continue
        classes, boxes = collections.Counter(), 0
        for f in files[:500]:
            for line in f.read_text(errors="replace").splitlines():
                parts = line.split()
                if len(parts) == 5:
                    classes[parts[0]] += 1
                    boxes += 1
        print(f"\n  Labels folder: {d.relative_to(root)}  ({len(files)} label files)")
        print(f"    class ids in the first {min(len(files), 500)} files: {dict(classes)}")
        sample = files[0]
        print(f"    sample {sample.name}: " + " | ".join(sample.read_text(errors='replace').splitlines()[:2]))


def show_odgt(path):
    print(f"\n  ODGT annotations: {path}")
    with open(path, encoding="utf-8", errors="replace") as f:
        first = f.readline().strip()
    print("    first line: " + first[:500] + (" ..." if len(first) > 500 else ""))


def show_csv(path):
    print(f"\n  CSV: {path}")
    with open(path, newline="", encoding="utf-8", errors="replace") as f:
        rows = sum(1 for _ in f) - 1
    print(f"    rows: {rows:,}")
    with open(path, newline="", encoding="utf-8", errors="replace") as f:
        reader = csv.reader(f)
        header = next(reader, [])
        samples = [row for _, row in zip(range(3), reader)]
    print(f"    columns ({len(header)}): {header}")
    for row in samples:
        print("    " + str(dict(zip(header, row))))


def summarise(folder):
    print("\n" + "=" * 78)
    print(f"FOLDER: {folder}")
    print("=" * 78)
    by_ext, by_dir, truncated = walk_counts(folder)
    print("File types:", dict(by_ext.most_common(10)), "(stopped early, very large folder)" if truncated else "")
    print("Folders with the most files:")
    for d, n in by_dir.most_common(8):
        print(f"    {n:>7}  {d}")
    for y in list(folder.rglob("*.yaml"))[:3] + list(folder.rglob("*.yml"))[:2]:
        show_yaml(y)
    for o in list(folder.rglob("*.odgt"))[:3]:
        show_odgt(o)
    show_labels(folder)
    for c in list(folder.rglob("*.csv"))[:4]:
        show_csv(c)
    pys = [p.name for p in folder.rglob("*.py")]
    if pys:
        print("\n  Python files:", pys)
    archives = [p.name for p in folder.rglob("*") if p.suffix.lower() in {".zip", ".rar", ".7z", ".tar", ".gz"}]
    if archives:
        print("  Archives still to unzip:", archives[:10])


def main():
    if len(sys.argv) < 2:
        raise SystemExit('Usage: python Inspect.py "C:\\path\\to\\QNC_trainntest"')
    root = Path(sys.argv[1])
    if not root.is_dir():
        raise SystemExit(f"Not a folder: {root}")
    subs = [p for p in sorted(root.iterdir()) if p.is_dir()] or [root]
    for sub in subs:
        summarise(sub)
    print("\nDone. Paste everything above into the chat.")


if __name__ == "__main__":
    main()
