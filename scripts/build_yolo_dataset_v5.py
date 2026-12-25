"""
v5 training set = the v4 set, unchanged, plus the photos of scripts/download_v5.py.

Same rules as build_yolo_dataset_v4.py, whose code is used here: old photos keep their split, new ones are split
by photographer, boxes come from two detectors.

Usage:
    python scripts/build_yolo_dataset_v5.py
"""

import build_yolo_dataset_v4 as base

base.NEW, base.OLD, base.SEED = "v5", "v4", 45
base.OLD_MANIFESTS += ("manifest_v4.csv",)
# boxes on herons, buffaloes and a zebra instead of the mugger / leopard
base.SKIP = {36693560, 76700678, 150649821, 195444899, 224183320,
             299026260, 333758526, 342354501, 345677353, 387824218, 388747763}

if __name__ == "__main__":
    base.main()
