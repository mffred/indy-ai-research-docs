"""Original 16x16 pixel icon for the housing page, in the same style and palette as census-icons.py."""
import importlib.util as _ilu
from pathlib import Path

_spec = _ilu.spec_from_file_location("desktop_icons", Path(__file__).parent / "desktop-icons.py")
_di = _ilu.module_from_spec(_spec)
_spec.loader.exec_module(_di)

ICONS = {
    # A house with a boarded window
    "boarded": [
        "................",
        ".......KK.......",
        "......KRRK......",
        ".....KRRRRK.....",
        "....KRRRRRRK....",
        "...KRRRRRRRRK...",
        "..KRRRRRRRRRRK..",
        ".KKKKKKKKKKKKKK.",
        "..KWWWWWWWWWWK..",
        "..KYKKKYWWKKWK..",
        "..KKYKYKWWKBWK..",
        "..KKKYKKWWKBWK..",
        "..KKYKYKWWKKWK..",
        "..KYKKKYWWKKWK..",
        "..KKKKKKKKKKKK..",
        "................",
    ],
    # A price tag with a dollar sign
    "price": [
        "................",
        "........KKKKKKK.",
        ".......KYYYYYYK.",
        "......KYYYYKKYK.",
        ".....KYYYYYKKYK.",
        "....KYYYGYYYYYK.",
        "...KYYGGGGYYYYK.",
        "..KYYGYGYYYYYYK.",
        ".KYYYYGGGYYYYK..",
        "KYYYYYYGYGYYK...",
        ".KYYYGGGGYYK....",
        "..KYYYGYYYK.....",
        "...KYYYYYK......",
        "....KYYYK.......",
        ".....KKK........",
        "................",
    ],
    # A bed: somewhere to sleep
    "bed": [
        "................",
        "................",
        "................",
        "KK..............",
        "KRK.............",
        "KRK.............",
        "KRKKKKKKKKKKKKK.",
        "KRKWWWKBBBBBBBK.",
        "KRKWWWKBBBBBBBKK",
        "KRKKKKKKKKKKKKRK",
        "KRRRRRRRRRRRRRRK",
        "KKKKKKKKKKKKKKKK",
        "KK............KK",
        "KK............KK",
        "................",
        "................",
    ],
    # A door key: renting
    "key": [
        "................",
        "................",
        "................",
        "..KKKK..........",
        ".KYYYYK.........",
        "KYYKKYYK........",
        "KYK..KYKKKKKKKK.",
        "KYK..KYYYYYYYYYK",
        "KYYKKYYKKKYKYKK.",
        ".KYYYYK..KYKYK..",
        "..KKKK....K.K...",
        "................",
        "................",
        "................",
        "................",
        "................",
    ],
    # A tent: sleeping outside
    "tent": [
        "................",
        "................",
        ".......KK.......",
        "......KGGK......",
        ".....KGGGGK.....",
        ".....KGGGGK.....",
        "....KGGKKGGK....",
        "....KGGKKGGK....",
        "...KGGKKKKGGK...",
        "...KGGKKKKGGK...",
        "..KGGKKKKKKGGK..",
        "..KGGKKKKKKGGK..",
        ".KGGKKKKKKKKGGK.",
        "KKKKKKKKKKKKKKKK",
        "................",
        "................",
    ],
    # An envelope: the owner's mailing address
    "owner": [
        "................",
        "................",
        "................",
        "KKKKKKKKKKKKKKKK",
        "KKWWWWWWWWWWWWKK",
        "KWKWWWWWWWWWWKWK",
        "KWWKWWWWWWWWKWWK",
        "KWWWKWWWWWWKWWWK",
        "KWWWWKKWWKKWWWWK",
        "KWWWWWWKKWWWWWWK",
        "KWWWWWWWWWWWWWWK",
        "KWWWWWWWWWWWWWWK",
        "KKKKKKKKKKKKKKKK",
        "................",
        "................",
        "................",
    ],
}


def all_icons(size=18):
    return {k: _di.svg(v, size) for k, v in ICONS.items()}
