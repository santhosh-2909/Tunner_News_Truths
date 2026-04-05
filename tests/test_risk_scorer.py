"""
Unit tests for risk scorer.
"""

from backend.services.risk_scorer import get_risk_scorer


def test_risk_scorer_weights():
    """Test that weights are properly configured."""
    scorer = get_risk_scorer()
    weights = scorer.get_weights()
    assert 'ml' in weights
    assert 'heuristic' in weights
    assert 'pattern' in weights
    assert abs(weights['ml'] + weights['heuristic'] + weights['pattern'] - 1.0) < 0.01
    print("✅ Risk scorer weights test passed")


def test_risk_scorer_all_high():
    """Test that high inputs produce HIGH risk."""
    scorer = get_risk_scorer()
    result = scorer.compute_risk(
        ml_probability=0.9,
        heuristic_triggered=True,
        pattern_score=0.8
    )
    assert result['level'] == 'HIGH'
    assert result['score'] >= 0.7
    print(f"✅ All-high test: score={result['score']}, level={result['level']}")


def test_risk_scorer_all_low():
    """Test that low inputs produce LOW risk."""
    scorer = get_risk_scorer()
    result = scorer.compute_risk(
        ml_probability=0.1,
        heuristic_triggered=False,
        pattern_score=0.0
    )
    assert result['level'] == 'LOW'
    assert result['score'] < 0.4
    print(f"✅ All-low test: score={result['score']}, level={result['level']}")


def test_risk_scorer_medium():
    """Test that mixed inputs produce MEDIUM risk."""
    scorer = get_risk_scorer()
    result = scorer.compute_risk(
        ml_probability=0.5,
        heuristic_triggered=True,
        pattern_score=0.0
    )
    assert result['level'] == 'MEDIUM'
    assert 0.4 <= result['score'] < 0.7
    print(f"✅ Mixed-medium test: score={result['score']}, level={result['level']}")


def test_risk_scorer_clamping():
    """Test that scores are clamped to [0,1]."""
    scorer = get_risk_scorer()
    result = scorer.compute_risk(
        ml_probability=1.5,  # Over 1
        heuristic_triggered=False,
        pattern_score=0.0
    )
    assert 0 <= result['score'] <= 1
    print("✅ Score clamping test passed")


if __name__ == "__main__":
    print("Running risk scorer tests...\n")
    try:
        test_risk_scorer_weights()
        test_risk_scorer_all_high()
        test_risk_scorer_all_low()
        test_risk_scorer_medium()
        test_risk_scorer_clamping()
        print("\n✅ All risk scorer tests passed!")
    except AssertionError as e:
        print(f"\n❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Test error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
