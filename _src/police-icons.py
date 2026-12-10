"""Original 16x16 pixel icons for the police pages' tabs and overview cards, in the same style and palette as
tif-icons.py and desktop-icons.py. No badges or logos of any real department."""
import importlib.util as _ilu
from pathlib import Path

_spec = _ilu.spec_from_file_location("desktop_icons", Path(__file__).parent / "desktop-icons.py")
_di = _ilu.module_from_spec(_spec)
_spec.loader.exec_module(_di)

ICONS = {
    # Traffic tickets: a paper ticket with a torn edge
    "tickets": [
        "................",
        "...KKKKKKKKKK...",
        "...KYYYYYYYYK...",
        "...KYKKKKKKYK...",
        "...KYYYYYYYYK...",
        "...KYSSSSSSYK...",
        "...KYYYYYYYYK...",
        "...KYSSSSYYYK...",
        "...KYYYYYYYYK...",
        "...KYSSSSSSYK...",
        "...KYYYYYYYYK...",
        "...KYYYRRRRYK...",
        "...KYYYYYYYYK...",
        "...KYKYKYKYKK...",
        "...K.K.K.K.K....",
        "................",
    ],
    # Overview: four small panels
    "overview": [
        "................",
        ".KKKKKK..KKKKKK.",
        ".KBBBBK..KWWWWK.",
        ".KBBBBK..KWWGWK.",
        ".KBBBBK..KWGGWK.",
        ".KBBBBK..KGGGWK.",
        ".KKKKKK..KKKKKK.",
        "................",
        "................",
        ".KKKKKK..KKKKKK.",
        ".KWWWWK..KYYYYK.",
        ".KWRRWK..KYYYYK.",
        ".KWWWWK..KYYYYK.",
        ".KWRRWK..KYYYYK.",
        ".KKKKKK..KKKKKK.",
        "................",
    ],
    # Records: a file folder with a sheet standing in it
    "records": [
        "................",
        "...KKKKKKKKK....",
        "...KWWWWWWWKK...",
        "...KWSSSSSWWK...",
        "...KWWWWWWWWK...",
        ".KKKKWSSSSSWK...",
        ".KYYYKKKKKKKKKK.",
        ".KYYYYYYYYYYYYK.",
        ".KYYYYYYYYYYYYK.",
        ".KYYYYWWWWYYYDK.",
        ".KYYYYYYYYYYYDK.",
        ".KYYYYYYYYYYYDK.",
        ".KDDDDDDDDDDDDK.",
        ".KKKKKKKKKKKKKK.",
        "................",
        "................",
    ],
    # Funding: a stack of coins beside a bill
    "funding": [
        "................",
        "................",
        ".KKKKKKKKKK.....",
        ".KGGGGGGGGK.....",
        ".KGWGWWGWGK.....",
        ".KGGGWWGGGK.....",
        ".KGGGGGGGGK.....",
        ".KKKKKKKKKKKKK..",
        "........KYYYYYK.",
        "........KDDDDDK.",
        "........KYYYYYK.",
        "........KDDDDDK.",
        "........KYYYYYK.",
        "........KDDDDDK.",
        ".........KKKKK..",
        "................",
    ],
    # Response times: a stopwatch
    "response": [
        "......KKKK......",
        ".......KK.......",
        "....KKKKKKKK....",
        "...KWWWWWWWWKK..",
        "..KWWWWKWWWWWK..",
        ".KWWWWWKWWWWWWK.",
        ".KWWWWWKWWWWWWK.",
        ".KWWWWWKRRRRWWK.",
        ".KWWWWWWWWWWWWK.",
        ".KWWWWWWWWWWWWK.",
        "..KWWWWWWWWWWK..",
        "...KWWWWWWWWK...",
        "....KKKKKKKK....",
        "................",
        "................",
        "................",
    ],
    # Crime reports: a clipboard with entries
    "crime": [
        "................",
        "......KKKK......",
        "...KKKKSSKKKK...",
        "..KDDKKKKKKDDK..",
        "..KDWWWWWWWWDK..",
        "..KDWRRWSSSWDK..",
        "..KDWWWWWWWWDK..",
        "..KDWRRWSSSWDK..",
        "..KDWWWWWWWWDK..",
        "..KDWRRWSSSWDK..",
        "..KDWWWWWWWWDK..",
        "..KDWRRWSSSWDK..",
        "..KDWWWWWWWWDK..",
        "..KDDDDDDDDDDK..",
        "..KKKKKKKKKKKK..",
        "................",
    ],
    # Cases cleared: a closed file with a check mark
    "cleared": [
        "................",
        "..KKKKKKKKK.....",
        "..KWWWWWWWKK....",
        "..KWSSSSSWWK....",
        "..KWWWWWWWWK....",
        "..KWSSSSSWWK....",
        "..KWWWWWWKKKKK..",
        "..KWSSSSKGGGGGK.",
        "..KWWWWKGGGGGWK.",
        "..KWWWWKGGGGWWK.",
        "..KWWWWKGWGWWGK.",
        "..KWWWWKGWWWGGK.",
        "..KKKKKKGGWGGGK.",
        "........KGGGGGK.",
        ".........KKKKK..",
        "................",
    ],
    # Force by district: the folded map with a pin
    "force": [
        "......KKKK......",
        ".....KBBBBK.....",
        "....KBBWWBBK....",
        "....KBBWWBBK....",
        "....KBBBBBBK....",
        ".....KBBBBK.....",
        "......KBBK......",
        ".KKKKKKKKKKKKKK.",
        ".KGGGKYYYYKGGGK.",
        ".KGGGKYYYYKGGGK.",
        ".KGGGKYYYYKGGGK.",
        ".KGGGKYYYYKGGGK.",
        ".KGGGKYYYYKGGGK.",
        ".KKKKKKKKKKKKKK.",
        "................",
        "................",
    ],
}


# Other cities: a small town of three buildings
ICONS["cities"] = [
    "................",
    "................",
    "......KKKKK.....",
    "......KBBBK.....",
    "......KBWBK.....",
    "..K...KBBBK.....",
    ".KRK..KBWBK..K..",
    "KRRRK.KBBBK.KGK.",
    "KKKKKKKBWBKKGGGK",
    "KWWWWKKBBBKKKKKK",
    "KWBWBKKBWBKWWWWK",
    "KWWWWKKBBBKWYWYK",
    "KWKKWKKBKBKWWWWK",
    "KWKKWKKBKBKWKKWK",
    "KKKKKKKKKKKKKKKK",
    "................",
]


# Sheriff: a jail key
ICONS["sheriff"] = [
    "................",
    "................",
    "..KKKK..........",
    ".KYYYYK.........",
    "KYYKKYYK........",
    "KYK..KYKKKKKKKK.",
    "KYK..KYYYYYYYYYK",
    "KYYKKYYDDDDDDDDK",
    ".KYYYYKKKKYKKYK.",
    "..KKKK...KYK.KYK",
    ".........KYK.KYK",
    ".........KKK.KKK",
    "................",
    "................",
    "................",
    "................",
]


ICONS["ask"] = [
    "................",
    "................",
    ".KKKKKKKKKKKKKK.",
    ".KWKWWWWWWWWKWK.",
    ".KWWKWWWWWWKWWK.",
    ".KWWWKWWWWKWWWK.",
    ".KWWWWKKKKWWWWK.",
    ".KWWWKWWWWKWWWK.",
    ".KWWKWWWWWWKWWK.",
    ".KWKWWWWWWWWKWK.",
    ".KKKKKKKKKKKKKK.",
    "................",
    "................",
    "................",
    "................",
    "................",
]


ICONS["concerns"] = [
    "................",
    ".......KK.......",
    "......KYYK......",
    "......KYYK......",
    ".....KYYYYK.....",
    ".....KYKKYK.....",
    "....KYYKKYYK....",
    "....KYYKKYYK....",
    "...KYYYKKYYYK...",
    "...KYYYYYYYYK...",
    "..KYYYYKKYYYYK..",
    "..KYYYYKKYYYYK..",
    ".KYYYYYYYYYYYYK.",
    ".KKKKKKKKKKKKKK.",
    "................",
    "................",
]


def all_icons(size=18):
    return {k: _di.svg(v, size) for k, v in ICONS.items()}
