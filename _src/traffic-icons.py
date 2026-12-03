"""Original 16x16 pixel icons for the traffic safety page tabs, drawn in the same style and palette as the TIF tabs
(tif-icons.py). build.py swaps each <!--I:name--> in _src/traffic.html for the matching inline SVG. Tabs that fit an
existing icon reuse it: the folded map for the crash map, the ballot for decisions, the magnifier for the data notes,
and the pencil for "Help improve this".
"""
import importlib.util as _ilu
from pathlib import Path

_spec = _ilu.spec_from_file_location("desktop_icons", Path(__file__).parent / "desktop-icons.py")
_di = _ilu.module_from_spec(_spec)
_spec.loader.exec_module(_di)

ICONS = {
    # Is it getting safer? A traffic light
    "light": [
        "......KKKK......",
        ".....KKKKKK.....",
        ".....KRRRRK.....",
        ".....KRWRRK.....",
        ".....KRRRRK.....",
        ".....KKKKKK.....",
        ".....KYYYYK.....",
        ".....KYWYYK.....",
        ".....KYYYYK.....",
        ".....KKKKKK.....",
        ".....KGGGGK.....",
        ".....KGWGGK.....",
        ".....KGGGGK.....",
        ".....KKKKKK.....",
        ".......KK.......",
        ".......KK.......",
    ],
    # Most dangerous streets: a warning sign
    "warning": [
        "................",
        ".......KK.......",
        "......KYYK......",
        "......KYYK......",
        ".....KYYYYK.....",
        ".....KYKKYK.....",
        "....KYYKKYYK....",
        "....KYYKKYYK....",
        "...KYYYKKYYYK...",
        "...KYYYKKYYYK...",
        "..KYYYYYYYYYYK..",
        "..KYYYYKKYYYYK..",
        ".KYYYYYKKYYYYYK.",
        ".KYYYYYYYYYYYYK.",
        ".KKKKKKKKKKKKKK.",
        "................",
    ],
    # Walking and biking: a person walking over a crosswalk
    "walker": [
        "........KK......",
        ".......KKKK.....",
        ".......KKKK.....",
        "........KK......",
        "......KKKK......",
        ".....KKKKKK.....",
        "....KK.KKK.KK...",
        "...KK..KKK..KK..",
        ".......KKK......",
        "......KK.KK.....",
        ".....KK...KK....",
        "....KK.....KK...",
        "...KK.......KK..",
        "................",
        ".SS.SS.SS.SS.SS.",
        ".SS.SS.SS.SS.SS.",
    ],
    # Vision Zero plan: a clipboard with a checklist
    "plan": [
        ".....KKKKKK.....",
        "..KKKKYYYYKKKK..",
        "..KDDKKKKKKDDK..",
        "..KDWWWWWWWWDK..",
        "..KDWGWWKKKWDK..",
        "..KDGWWWWWWWDK..",
        "..KDWWWWWWWWDK..",
        "..KDWGWWKKKWDK..",
        "..KDGWWWWWWWDK..",
        "..KDWWWWWWWWDK..",
        "..KDWSWWKKKWDK..",
        "..KDWWWWWWWWDK..",
        "..KDWWWWWWWWDK..",
        "..KDDDDDDDDDDK..",
        "..KKKKKKKKKKKK..",
        "................",
    ],
    # Intersection studies: two crossing streets with crosswalks
    "cross": [
        "......KSSK......",
        "......KSSK......",
        "......KSSK......",
        "......KWSK......",
        "......KSWK......",
        "KKKKKKKWSKKKKKKK",
        "SSSWSSSSSSSSWSSS",
        "SSSSWSSSSSSWSSSS",
        "SSSWSSSSSSSSWSSS",
        "SSSSWSSSSSSWSSSS",
        "KKKKKKKSWKKKKKKK",
        "......KWSK......",
        "......KSWK......",
        "......KSSK......",
        "......KSSK......",
        "......KSSK......",
    ],
    # Interstates (ProPEL Indy): a highway running under an overpass
    "highway": [
        "KKKKKKKKKKKKKKKK",
        "SSSSSSSSSSSSSSSS",
        "KKKKKKKKKKKKKKKK",
        ".KS..........SK.",
        ".KS..........SK.",
        ".KS....Y.....SK.",
        "......SYS.......",
        ".....SSSSS......",
        ".....SSYSS......",
        "....SSSYSSS.....",
        "....SSSSSSS.....",
        "...SSSSYSSSS....",
        "...SSSSYSSSS....",
        "..SSSSSSSSSSS...",
        "..SSSSSYSSSSS...",
        ".SSSSSSYSSSSSS..",
    ],
}

REUSE ={"map": "overview", "decisions": "ballot", "about": "research", "contribute": "contribute"}


def all_icons(size=18):
    out = {k: _di.svg(v, size) for k, v in ICONS.items()}
    have = _di.all_icons(size)
    out.update({k: have[v] for k, v in REUSE.items()})
    return out


if __name__ == "__main__":
    for k, v in all_icons().items():
        print(k, v[:80])
