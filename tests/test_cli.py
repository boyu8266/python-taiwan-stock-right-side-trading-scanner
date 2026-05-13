"""Tests for CLI argument parsing."""
import pytest

from scanner.cli import parse_args


@pytest.mark.parametrize(
    "argv",
    [
        ["--min-amount", "0"],
        ["--min-amount", "1", "--volume-ratio", "0"],
        ["--min-amount", "1", "--breakout-days", "0"],
        ["--min-amount", "1", "--confirm-days", "0"],
        ["--min-amount", "1", "--ma-cross-within", "0"],
        ["--min-amount", "1", "--macd-cross-within", "0"],
    ],
)
def test_numeric_args_must_be_positive(argv):
    with pytest.raises(SystemExit):
        parse_args(argv)


class TestParseArgs:
    def test_min_amount_required(self):
        with pytest.raises(SystemExit):
            parse_args([])

    def test_basic_args(self):
        args = parse_args(["--min-amount", "100000000"])
        assert args.min_amount == 100_000_000

    def test_defaults(self):
        args = parse_args(["--min-amount", "1"])
        assert args.volume_ratio == 1.5
        assert args.breakout_days == 60
        assert args.confirm_days == 2
        assert args.ma_cross_within == 5
        assert args.macd_cross_within == 5
        assert args.disable == []
        assert args.progress is False
        assert args.month is None

    def test_disable_filters(self):
        args = parse_args(["--min-amount", "1", "--disable", "macd", "--disable", "breakout"])
        assert args.disable == ["macd", "breakout"]

    def test_list_filters(self):
        args = parse_args(["--list-filters"])
        assert args.list_filters is True

    def test_custom_params(self):
        args = parse_args([
            "--min-amount", "500000000",
            "--volume-ratio", "2.0",
            "--breakout-days", "90",
            "--confirm-days", "3",
            "--ma-cross-within", "10",
            "--macd-cross-within", "7",
            "--progress",
        ])
        assert args.min_amount == 500_000_000
        assert args.volume_ratio == 2.0
        assert args.breakout_days == 90
        assert args.confirm_days == 3
        assert args.ma_cross_within == 10
        assert args.macd_cross_within == 7
        assert args.progress is True

    def test_month_valid(self):
        args = parse_args(["--min-amount", "1", "--month", "2026-05"])
        assert args.month == "2026-05"

    def test_month_invalid_format(self):
        with pytest.raises(SystemExit):
            parse_args(["--min-amount", "1", "--month", "202605"])

    def test_month_invalid_format_text(self):
        with pytest.raises(SystemExit):
            parse_args(["--min-amount", "1", "--month", "May-2026"])
