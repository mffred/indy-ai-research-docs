"""Original 16x16 pixel icons for the contracts page tabs, in the same style and palette as tif-icons.py.
build.py swaps each <!--I:name--> in _src/contracts.html for the matching inline SVG. Tabs that fit an existing
icon reuse it: the ballot for money in politics, the magnifier and pencil for the data notes.
"""
import importlib.util as _ilu
from pathlib import Path

_spec = _ilu.spec_from_file_location("desktop_icons", Path(__file__).parent / "desktop-icons.py")
_di = _ilu.module_from_spec(_spec)
_spec.loader.exec_module(_di)

ICONS = {
    # Who gets city contracts: a contract with a gold seal
    "contract": [
        "..KKKKKKKKKK....",
        "..KWWWWWWWWKK...",
        "..KWKKKKKWWKWK..",
        "..KWWWWWWWWKKKK.",
        "..KWKKKKKKKWWWK.",
        "..KWWWWWWWWWWWK.",
        "..KWKKKKKKKKWWK.",
        "..KWWWWWWWWWWWK.",
        "..KWKKKKKKWWWWK.",
        "..KWWWWWWWWWWWK.",
        "..KWWWWWWKKKWWK.",
        "..KWWWWWKYYYKWK.",
        "..KWWWWWKYDYKWK.",
        "..KWWWWWKYYYKWK.",
        "..KKKKKKKRKRKKK.",
        "........KR.RK...",
    ],
    # Vendors: a briefcase
    "briefcase": [
        "................",
        "................",
        ".....KKKKKK.....",
        ".....K....K.....",
        ".KKKKKKKKKKKKKK.",
        ".KDDDDDDDDDDDDK.",
        ".KDDDDDDDDDDDDK.",
        ".KDDDDDKKDDDDDK.",
        ".KKKKKKYYKKKKKK.",
        ".KDDDDDKKDDDDDK.",
        ".KDDDDDDDDDDDDK.",
        ".KDDDDDDDDDDDDK.",
        ".KDDDDDDDDDDDDK.",
        ".KKKKKKKKKKKKKK.",
        "................",
        "................",
    ],
    # Departments: a government building with columns
    "civic": [
        ".......KK.......",
        ".....KKBBKK.....",
        "...KKBBBBBBKK...",
        ".KKKKKKKKKKKKKK.",
        ".KWWWWWWWWWWWWK.",
        ".KKKKKKKKKKKKKK.",
        "..KWK.KWK.KWK...",
        "..KWK.KWK.KWK...",
        "..KWK.KWK.KWK...",
        "..KWK.KWK.KWK...",
        "..KWK.KWK.KWK...",
        "..KWK.KWK.KWK...",
        ".KKKKKKKKKKKKKK.",
        ".KSSSSSSSSSSSSK.",
        "KKKKKKKKKKKKKKKK",
        "................",
    ],
    # Amendments: a document with a green plus
    "amend": [
        "..KKKKKKKKK.....",
        "..KWWWWWWWKK....",
        "..KWKKKKKWKWK...",
        "..KWWWWWWWKKKK..",
        "..KWKKKKKKWWWK..",
        "..KWWWWWWWWWWK..",
        "..KWKKKKKKKWWK..",
        "..KWWWWWWWWWWK..",
        "..KWKKKKKWKKKKK.",
        "..KWWWWWWKGGGGGK",
        "..KWWWWWWKGGWGGK",
        "..KWWWWWWKGWWWGK",
        "..KWWWWWWKGGWGGK",
        "..KKKKKKKKGGGGGK",
        "..........KKKKK.",
        "................",
    ],
}

REUSE = {"politics": "ballot", "about": "research", "contribute": "contribute"}


def all_icons(size=18):
    out = {k: _di.svg(v, size) for k, v in ICONS.items()}
    have = _di.all_icons(size)
    out.update({k: have[v] for k, v in REUSE.items()})
    return out


if __name__ == "__main__":
    for k, v in all_icons().items():
        print(k, v[:60])
