"""
v7 training set = the v5 set, unchanged, plus the camera-trap photos of scripts/download_v7.py.

Old photos keep their split. New ones are split by camera, so the test cameras were never seen in training. Boxes come
from MegaDetector (md_v1000 "larch", https://github.com/agentmorris/MegaDetector), which is made for camera traps; the
two detectors used before miss most night pictures. The species name comes from the library.

Usage:
    python scripts/build_yolo_dataset_v7.py
"""

import json

import cv2

import build_yolo_dataset_v4 as base

v2 = base.v2
WEIGHTS = v2.PROJECT / "models" / "md_v1000.0.0-larch.pt"
CONF = 0.35                          # full precision only: half gives no boxes at all on a GTX 16xx card
base.NEW, base.OLD, base.SEED = "v7", "v5", 47
base.OLD_MANIFESTS += ("manifest_v4.csv", "manifest_v5.csv")
SURE = 0.60                          # a photo is left out if its best box is below this
# photo numbers left out after looking at the boxes: another animal (monkeys, cattle, an elephant), plants, or nothing
# to see. Hyenas from 300 on are Snapshot Serengeti's "hyenastriped": nearly all of them are aardwolves
BAD = {"wild_boar": (
    "1 6 8 13 14 22 23 24 30 37 41 43 44 55 81 88 95 99 107 109 111 114 122 123 138 145 146 148 156 165 "
    "168 173 174 175 185 188 192 194 202 203 205 207 208 213 214 217 218 219 220 232 238 241 249 250 252 "
    "253 254 255 259 262 266 268 271 272 279 287 290 297 298 300 305 321 324 327 328 333 336 338 340 342 "
    "345 347 348 350 352 356 357 358 367 371 374 382 383 392 393 405 412 423 432 440 442 445 446 448 465 "
    "489 494 497 501 517 518 520 528 531 535 574 600 661 663 669 674 677 681 690 693 708 717 720 726 738 "
    "745 750 762 779 795 801 805 809 810 812 814 831 832 833 845 847 848 855 858 859 860 871 873 883 884 "
    "890 892 906 917 920 925 939 941 955 963 964 "),
    "leopard": (
    "16 29 58 62 86 95 225 271 275 284 457 458 464 519 713 759 934 939 961 972 988 "),
    "striped_hyena": (
    "0 3 6 54 87 107 125 142 150 151 170 176 189 206 207 210 217 224 246 251 263 273 279 "
    + " ".join(map(str, range(300, 1000))))}
BAD = {(sp, int(n)) for sp, text in BAD.items() for n in text.split()}


def look(model, path, size):
    """At 1280 the detector finds small animals but cuts off those wider than about half the photo; at 640 it does
    not, so the boxes come from 640 and only animals missed there are added from 1280."""
    r = model.predict(str(path), conf=CONF, imgsz=size, device=0, verbose=False)[0]
    return [([round(v, 1) for v in b.xyxy[0].tolist()], round(float(b.conf), 3), f"megadetector {size}")
            for b in r.boxes if int(b.cls) == 0]


def inside(a, b):
    """Share of box a that lies in box b."""
    w, h = min(a[2], b[2]) - max(a[0], b[0]), min(a[3], b[3]) - max(a[1], b[1])
    return max(0, w) * max(0, h) / max(1, (a[2] - a[0]) * (a[3] - a[1]))


def good(key, entry):
    sp, name = key.split("/")
    return (sp, int(name[-9:-4])) not in BAD and max((b[1] for b in entry["boxes"]), default=0) >= SURE


def autolabel(files_by_species, good=good):
    from ultralytics import YOLO
    cache = json.loads(v2.CACHE.read_text()) if v2.CACHE.exists() else {}
    model = YOLO(str(WEIGHTS))
    for sp, files in files_by_species.items():
        todo = [f for f in files if f"{sp}/{f.name}" not in cache]
        print(f"labelling {sp}: {len(todo)} new", flush=True)
        for n, f in enumerate(todo, 1):
            whole, small = look(model, f, 640), look(model, f, 1280)
            boxes = whole + [b for b in small if all(inside(b[0], w[0]) < 0.5 for w in whole)]
            cache[f"{sp}/{f.name}"] = {"wh": list(cv2.imread(str(f)).shape[1::-1]), "boxes": boxes}
            if n % 50 == 0:
                print(f"{sp} {n}/{len(todo)} photos labelled", flush=True)
                v2.CACHE.write_text(json.dumps(cache))
        v2.CACHE.write_text(json.dumps(cache))

    return {k: e if good(k, e) else dict(e, boxes=[]) for k, e in cache.items()}


if __name__ == "__main__":
    v2.autolabel = autolabel
    base.main()
