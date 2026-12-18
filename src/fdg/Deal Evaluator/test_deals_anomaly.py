from decimal import Decimal

from anomaly import DealPoint, UnusualDealDetector, check_unusual
from history import demo_history_csv, load_deal_history

HISTORY = load_deal_history(demo_history_csv())


def point(margin, discount, days, revenue):
    return DealPoint(Decimal(margin), Decimal(discount), days, Decimal(revenue))


def test_ordinary_deal_is_not_unusual():
    result = check_unusual(HISTORY, point("22", "5", 30, "60000"), min_history=20)
    assert result.checked
    assert not result.unusual


def test_strange_deal_is_unusual_with_reasons():
    result = check_unusual(HISTORY, point("2", "30", 180, "60000"), min_history=20)
    assert result.unusual
    assert any("الخصم أعلى من" in r for r in result.reasons)
    assert any("فترة السداد أعلى من" in r for r in result.reasons)
    assert any("هامش الربح أقل من" in r for r in result.reasons)


def test_too_little_history_skips_the_check():
    result = check_unusual(HISTORY[:5], point("2", "30", 180, "60000"), min_history=20)
    assert not result.checked
    assert not result.unusual
    assert "20" in result.note


def test_strange_deal_scores_higher_than_ordinary():
    detector = UnusualDealDetector(HISTORY)
    ordinary, strange = detector.scores(
        [point("22", "5", 30, "60000"), point("2", "30", 180, "60000")]
    )
    assert strange > ordinary


def test_no_past_deal_is_flagged_and_huge_deal_is():
    detector = UnusualDealDetector(HISTORY)
    assert max(detector.scores(HISTORY)) <= 3.5  # the demo history itself is ordinary
    assert detector.reasons(point("22", "5", 30, "2000000")) == [
        "حجم الصفقة أعلى من 100% من الصفقات اللي فاتت"
    ]
