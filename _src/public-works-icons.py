"""Original 16x16 pixel icons for the public works page tabs, in the same style and palette as tif-icons.py and
traffic-icons.py. build.py swaps each <!--I:name--> in _src/public-works.html for the matching inline SVG.
Tabs that fit an existing icon reuse it: the folded map for "My street", the magnifier and pencil for the data notes.
"""
import importlib.util as _ilu
from pathlib import Path

_spec = _ilu.spec_from_file_location("desktop_icons", Path(__file__).parent / "desktop-icons.py")
_di = _ilu.module_from_spec(_spec)
_spec.loader.exec_module(_di)

ICONS = {
    # Bus service by district: a city bus, front view
    "bus": [
        "................",
        "...KKKKKKKKKK...",
        "..KYYYYYYYYYYK..",
        "..KYKKKKKKKKYK..",
        "..KYKBBBBBBKYK..",
        "..KYKBBBBBBKYK..",
        "..KYKBBBBBBKYK..",
        "..KYKKKKKKKKYK..",
        "..KYYYYYYYYYYK..",
        "..KYWWYYYYWWYK..",
        "..KYWWYYYYWWYK..",
        "..KYYYYYYYYYYK..",
        "..KKKKKKKKKKKK..",
        "...KSSK..KSSK...",
        "...KKKK..KKKK...",
        "................",
    ],
    # Is the city keeping up? A traffic cone
    "cone": [
        "................",
        ".......KK.......",
        "......KRRK......",
        "......KRRK......",
        ".....KWWWWK.....",
        ".....KWWWWK.....",
        ".....KRRRRK.....",
        "....KRRRRRRK....",
        "....KWWWWWWK....",
        "...KWWWWWWWWK...",
        "...KRRRRRRRRK...",
        "..KRRRRRRRRRRK..",
        ".KKKKKKKKKKKKKK.",
        ".KSSSSSSSSSSSSK.",
        ".KKKKKKKKKKKKKK.",
        "................",
    ],
    # Potholes and repairs: a pothole in the road with a shovel
    "pothole": [
        "............KK..",
        "...........KSK..",
        "..........KSK...",
        ".........KSK....",
        "........KDK.....",
        ".......KDK......",
        "......KDK.......",
        ".....KKK........",
        "....KSSK........",
        "...KSSSK........",
        "SSSSKKKSSSSSSSSS",
        "SSSKKKKKKSSWSSSS",
        "SSKKDDDDKKSSSSSS",
        "SSSKKDDKKSSSSWSS",
        "SSSSSKKSSSSSSSSS",
        "SSSSSSSSSSSSSSSS",
    ],
    # Paving: a road roller
    "roller": [
        "................",
        "......KKKKKKK...",
        "......KYYYYYK...",
        "......KYBBBYK...",
        "......KYBBBYK...",
        "..KKKKKYYYYYKKK.",
        "..KYYYYYYYYYYYK.",
        ".KKKKKYYYYYYYYK.",
        "KSSSSKYYYYKKKKK.",
        "KSSSSKKKKKKSSK..",
        "KSSSSK....KSSSK.",
        "KSSSSK....KSSSK.",
        "KKKKKK.....KKK..",
        "................",
        "SSSSSSSSSSSSSSSS",
        "SSSSSSSSSSSSSSSS",
    ],
    # Road projects: a barricade
    "barricade": [
        "................",
        "...YY......YY...",
        "...YY......YY...",
        ".KKKKKKKKKKKKKK.",
        ".KRRWWRRWWRRWWK.",
        ".KRRWWRRWWRRWWK.",
        ".KKKKKKKKKKKKKK.",
        "...KK......KK...",
        "...KK......KK...",
        ".KKKKKKKKKKKKKK.",
        ".KWWRRWWRRWWRRK.",
        ".KWWRRWWRRWWRRK.",
        ".KKKKKKKKKKKKKK.",
        "...KK......KK...",
        "..KKKK....KKKK..",
        "................",
    ],
}

REUSE = {"street": "overview", "about": "research", "contribute": "contribute"}


def all_icons(size=18):
    out = {k: _di.svg(v, size) for k, v in ICONS.items()}
    have = _di.all_icons(size)
    out.update({k: have[v] for k, v in REUSE.items()})
    return out


if __name__ == "__main__":
    for k, v in all_icons().items():
        print(k, v[:60])
