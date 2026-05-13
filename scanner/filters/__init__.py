"""Modular filter plugins for the scanner pipeline."""
from scanner.filters.base import Filter
from scanner.filters.breakout import BreakoutFilter
from scanner.filters.ma_align import MAAlignFilter
from scanner.filters.macd import MACDFilter
from scanner.filters.volume import VolumeFilter

# BreakoutFilter runs first so the pipeline can re-slice df to the breakout date
# before passing data to the remaining filters.
ALL_FILTERS: list[Filter] = [
    BreakoutFilter(),
    VolumeFilter(),
    MAAlignFilter(),
    MACDFilter(),
]


def get_filter(name: str) -> Filter | None:
    """Look up a filter by name."""
    for f in ALL_FILTERS:
        if f.name == name:
            return f
    return None
