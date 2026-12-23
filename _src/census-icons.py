"""Original 16x16 pixel icons for the Census neighborhood profile pages, in the same style and palette as
tif-icons.py and public-works-icons.py. build.py swaps each <!--I:name--> in _src/census.html for the matching inline SVG.
"""
import importlib.util as _ilu
from pathlib import Path

_spec = _ilu.spec_from_file_location("desktop_icons", Path(__file__).parent / "desktop-icons.py")
_di = _ilu.module_from_spec(_spec)
_spec.loader.exec_module(_di)

ICONS = {
    # How districts changed: a rising bar chart
    "change": [
        "................",
        "...........KKKK.",
        "..........KKKRK.",
        ".........KRKKRK.",
        "........KRK..KK.",
        "...K...KRK......",
        "..KRK.KRK..KKKK.",
        ".KRKRKRK...KGGK.",
        "KRK.KRK....KGGK.",
        ".K...K.KKKKKGGK.",
        ".......KYYKKGGK.",
        "..KKKK.KYYKKGGK.",
        "..KBBK.KYYKKGGK.",
        "..KBBK.KYYKKGGK.",
        ".KKKKKKKKKKKKKKK",
        "................",
    ],
    # Schools by district: a schoolhouse with a flag
    "school": [
        "........KRRR....",
        "........KRRR....",
        "........K.......",
        ".......KKK......",
        "......KRRRK.....",
        ".....KRRRRRK....",
        "....KRRRRRRRK...",
        "...KKKKKKKKKKK..",
        ".KKKYYYYWYYYYKKK",
        ".KYKYBBYYYBBYKYK",
        ".KYKYBBKKKBBYKYK",
        ".KYKYYYKWKYYYKYK",
        ".KBKYBBKWKBBYKBK",
        ".KYKYBBKWKBBYKYK",
        ".KKKKKKKKKKKKKKK",
        "................",
    ],
    # Jobs by district: a briefcase
    "jobs": [
        "................",
        "................",
        ".....KKKKKK.....",
        ".....K....K.....",
        ".....K....K.....",
        ".KKKKKKKKKKKKKK.",
        ".KYYYYYYYYYYYYK.",
        ".KYYYYYYYYYYYYK.",
        ".KYYYYYKKYYYYYK.",
        ".KKKKKKWWKKKKKK.",
        ".KYYYYYKKYYYYYK.",
        ".KYYYYYYYYYYYYK.",
        ".KYYYYYYYYYYYYK.",
        ".KKKKKKKKKKKKKK.",
        "................",
        "................",
    ],
    # Health by district: a heart with a cross
    "health": [
        "................",
        "................",
        "..KKKK....KKKK..",
        ".KRRRRK..KRRRRK.",
        "KRRRRRRKKRRRRRRK",
        "KRRRRRRWWRRRRRRK",
        "KRRRRRRWWRRRRRRK",
        "KRRRRWWWWWWRRRRK",
        ".KRRRWWWWWWRRRK.",
        "..KRRRRWWRRRRK..",
        "...KRRRWWRRRK...",
        "....KRRRRRRK....",
        ".....KRRRRK.....",
        "......KRRK......",
        ".......KK.......",
        "................",
    ],
    # Who lives here: two neighbors in front of a house
    "people": [
        "................",
        "......KKKK......",
        ".....KRRRRK.....",
        "....KRRRRRRK....",
        "...KKKKKKKKKK...",
        "...KWWWWWWWWK...",
        "...KWBBWWKKWK...",
        "..KKKWBKKYYKK...",
        ".KYYKWWKYYYYK...",
        ".KYYKKKKYYYYK...",
        "KGGGGK.KKYYKK...",
        "KGGGGGKGGGGGGK..",
        "KGGGGGKGGGGGGGK.",
        "KGGGGGKGGGGGGGK.",
        "KKKKKKKKKKKKKKK.",
        "................",
    ],
}


REUSE = {"overview": "overview", "about": "research", "contribute": "contribute"}  # Tract map: the folded map with a pin; About: the magnifier


def all_icons(size=18):
    out = {k: _di.svg(v, size) for k, v in ICONS.items()}
    have = _di.all_icons(size)
    out.update({k: have[v] for k, v in REUSE.items()})
    return out


if __name__ == "__main__":
    for k, v in all_icons().items():
        print(k, v[:60])
