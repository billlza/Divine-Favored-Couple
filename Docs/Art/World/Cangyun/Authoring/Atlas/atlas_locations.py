"""Locations, source filenames and authored viewing distances in metres."""

from pathlib import Path

CANDIDATES = Path(__file__).resolve().parents[1] / "Candidates"

# Viewing distance controls the orbit around each foreground landmark, in metres.
SHOTS = {
    "wanqing": ("Wanqing", None, 155, 570),
    "qingyun": ("Qingyun", None, 19, 230),
    "jiange": ("Jiange", None, 14, 260),
    "yueying": ("Yueying", None, 16, 190),
    "cangbo": ("Cangbo", None, 15, 330),
    "pingxi": ("Pingxi", None, 7, 170),
    "youdu": ("Youdu", None, 11, 145),
    "north_gate": ("North_Gate", None, 22, 510),
}
