"""
Unit tests for heuristic engine.
"""

from backend.services.heuristic import get_heuristic_engine


def test_heuristic_keywords():
    """Test that suspicious keywords trigger heuristic."""
    engine = get_heuristic_engine()
    result = engine.evaluate("URGENT: Forward this to everyone now!")
    assert result['triggered'] is True
    assert any('keyword' in reason.lower() for reason in result['reasons'])
    print("✅ Keyword detection test passed")


def test_heuristic_all_caps():
    """Test all-caps text detection."""
    engine = get_heuristic_engine()
    result = engine.evaluate("BREAKING SHOCKING NEWS YOU WON'T BELIEVE")
    assert result['triggered'] is True
    print("✅ All-caps detection test passed")


def test_heuristic_excessive_punctuation():
    """Test excessive punctuation detection."""
    engine = get_heuristic_engine()
    result = engine.evaluate("This is amazing!!! Forward now???")
    assert result['triggered'] is True
    print("✅ Excessive punctuation test passed")


def test_heuristic_no_source():
    """Test source absence detection."""
    engine = get_heuristic_engine()
    result = engine.evaluate("This is fake news please share")
    assert result['triggered'] is True
    assert any('source' in reason.lower() for reason in result['reasons'])
    print("✅ No source detection test passed")


def test_heuristic_benign_message():
    """Test that benign messages don't trigger."""
    engine = get_heuristic_engine()
    result = engine.evaluate("The meeting is at 3 PM tomorrow in conference room A.")
    assert result['triggered'] is False
    assert len(result['reasons']) == 0
    print("✅ Benign message test passed")


def test_heuristic_combined_triggers():
    """Test multiple triggers combined."""
    engine = get_heuristic_engine()
    result = engine.evaluate("URGENT: SHOCKING SECRET! Share now!!! No source provided.")
    assert result['triggered'] is True
    assert len(result['reasons']) >= 3  # Keywords, caps, punctuation, no source
    print("✅ Combined triggers test passed")


if __name__ == "__main__":
    print("Running heuristic tests...\n")
    try:
        test_heuristic_keywords()
        test_heuristic_all_caps()
        test_heuristic_excessive_punctuation()
        test_heuristic_no_source()
        test_heuristic_benign_message()
        test_heuristic_combined_triggers()
        print("\n✅ All heuristic tests passed!")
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
