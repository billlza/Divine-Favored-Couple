"""The heroine's first level of detail against the plan's budgets (appendix B.7; journal, section 83): the polygons and
triangles of each of her parts, the budget a part is held to where the plan sets one, and the whole against the plan's
aim and its limit. Plain numpy.

A frame draws triangles: a polygon of n corners is n - 2 of them. The plan's faces are triangles (journal, section 130:
the runtime package its "75.9 万" counted held 792,682 of them), and each part's budget is held in triangles where the
part is made: the hair cards' (``cards.LOD0_LIMIT``), the garments' (``garments.FACE_BUDGET``, which s60_outfit refuses
an outfit outside), the ornaments' (``jewellery.FACES``) and the props' (``props.FLUTE_FACES``, ``props.SWORD_FACES``,
counted by ``silverwork.faces``). The table gives the whole in both units against the aim and the limit; the stage that
makes it writes it (``write``), which refuses a whole of more triangles than the limit (``held``) once it is written, so
that the table of a figure refused is there to read.
Threads - the brows, the lashes, the hair's strands, the tassels - are curves, not faces, and are counted apart from them:
the runtime package makes cards of them later, as the props' budgets leave out the tassels.
"""
import json
from dataclasses import dataclass

from . import cards, garments, jewellery, props
from .paths import require

# The whole first level of detail, in faces: the plan's aim and its hard limit (appendix B.7; journal, section 83:
# 整体上限 30–32 万).
TOTAL = (300_000, 320_000)
UNITS = ("polygons", "triangles")
# The parts the plan sets a budget for, by the name the table gives them: the unit it is counted in, and the least and
# the most it allows.
LIMITS = {"hair cards": ("triangles", (0, cards.LOD0_LIMIT)), "garments": ("triangles", garments.FACE_BUDGET),
          "ornaments": ("triangles", (0, jewellery.FACES)), "flute": ("triangles", (0, props.FLUTE_FACES)),
          "sword and scabbard": ("triangles", (0, props.SWORD_FACES))}


@dataclass(frozen=True)
class Count:
    """What a part draws: its polygons and the triangles they make."""
    polygons: int
    triangles: int

    def __post_init__(self):
        require(0 <= self.polygons <= self.triangles, f"{self.polygons} polygons cannot make {self.triangles} triangles")


def table(parts):
    """The table of ``parts``, ``{name: Count}``, in their order: a row for each, with the budget the plan sets it, if
    any (``LIMITS``), in its unit and whether the part keeps to it; and the whole, in polygons and in triangles, each
    against the aim and the limit of ``TOTAL``. Every part ``LIMITS`` names must be there."""
    missing = sorted(set(LIMITS) - set(parts))
    require(not missing, f"The table has no count of {', '.join(missing)}, for which the plan sets a budget")
    rows = []
    for name, count in parts.items():
        require(isinstance(count, Count), f"{name}: a part's count is a Count, not {count!r}")
        row = {"part": name, "polygons": count.polygons, "triangles": count.triangles}
        if name in LIMITS:
            unit, (least, most) = LIMITS[name]
            counted = getattr(count, unit)
            row.update(unit=unit, least=least, most=most, kept=least <= counted <= most)
        rows.append(row)
    whole = {unit: sum(getattr(count, unit) for count in parts.values()) for unit in UNITS}
    aim, limit = TOTAL
    total = {unit: {"faces": whole[unit], "within_aim": whole[unit] <= aim, "within_limit": whole[unit] <= limit} for unit in UNITS}
    return {"parts": rows, "total": total, "aim": aim, "limit": limit}


def held(made):
    """Refuses the table ``made`` (``table``) whose whole draws more triangles than the plan's limit."""
    whole = made["total"]["triangles"]["faces"]
    require(made["total"]["triangles"]["within_limit"],
            f"Her first level of detail draws {whole:,} triangles, {whole - made['limit']:,} more than the plan's limit "
            f"of {made['limit']:,}")


def write(made, folder):
    """Writes the table ``made`` (``table``) into the folder ``folder`` (a Path) as ``faces.json`` and, as lines
    (``text``), ``faces.txt``; then refuses it if its whole draws more triangles than the plan's limit (``held``)."""
    (folder / "faces.json").write_text(json.dumps(made, indent=1) + "\n", encoding="utf-8")
    (folder / "faces.txt").write_text(text(made), encoding="utf-8")
    held(made)


def text(made):
    """The table ``made`` (``table``) as lines of text."""
    lines = [f"{'part':22} {'polygons':>9} {'triangles':>10}  budget"]
    for row in made["parts"]:
        budget = ""
        if "unit" in row:
            span = f"{row['least']:,} to {row['most']:,}" if row["least"] else f"at most {row['most']:,}"
            budget = f"{span} {row['unit']}: {'kept' if row['kept'] else 'NOT KEPT'}"
        lines.append(f"{row['part']:22} {row['polygons']:9,} {row['triangles']:10,}  {budget}")
    total = made["total"]
    lines.append(f"{'whole':22} {total['polygons']['faces']:9,} {total['triangles']['faces']:10,}  "
                 f"aim {made['aim']:,}, limit {made['limit']:,}")
    for unit in UNITS:
        found = total[unit]
        lines.append(f"  in {unit}: {'within' if found['within_aim'] else 'over'} the aim, "
                     f"{'within' if found['within_limit'] else 'OVER'} the limit")
    return "\n".join(lines) + "\n"
