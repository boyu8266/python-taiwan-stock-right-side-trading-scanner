"""Modular filter plugins for the scanner pipeline."""
from scanner.filters.base import Filter
from scanner.filters.breakout import BreakoutFilter
from scanner.filters.ma_align import MAAlignFilter
from scanner.filters.macd import MACDFilter
from scanner.filters.volume import VolumeFilter

ALL_FILTERS: list[Filter] = [
    VolumeFilter(),
    BreakoutFilter(),
    MAAlignFilter(),
    MACDFilter(),
]


def get_filter(name: str) -> Filter | None:
    """Look up a filter by name."""
    for f in ALL_FILTERS:
        if f.name == name:
            return f
    return None
