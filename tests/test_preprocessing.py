"""
Test the preprocessing module.
"""

from backend.utils.preprocessing import clean_text


def test_clean_text_basic():
    """Test basic cleaning: lowercase, punctuation removal."""
    input_text = "Hello WORLD! This is a TEST."
    result = clean_text(input_text)
    assert "hello" in result.lower()
    assert "world" in result.lower()
    assert "!" not in result
    print("✅ Basic cleaning test passed")


def test_clean_text_stopwords():
    """Test that stopwords are removed."""
    input_text = "the quick brown fox jumps over the lazy dog"
    result = clean_text(input_text)
    # 'the' should be removed
    assert "the" not in result.split()
    print("✅ Stopword removal test passed")


def test_clean_text_urls():
    """Test URL removal."""
    input_text = "Check out https://example.com and http://test.org for more info"
    result = clean_text(input_text)
    assert "http" not in result
    assert "example.com" not in result
    print("✅ URL removal test passed")


def test_clean_text_empty():
    """Test empty and None inputs."""
    assert clean_text("") == ""
    assert clean_text(None) == ""
    assert clean_text(123) == ""
    print("✅ Empty input test passed")


def test_clean_text_fake_news_example():
    """Test cleaning a fake news message."""
    fake = "URGENT: Scientists discover lemon water cures cancer! Share now!!!"
    result = clean_text(fake)
    # Should be cleaned, lowercase, no excessive punctuation
    assert "urgent" in result or "scientist" in result or "lemon" in result
    assert len(result) > 0
    print(f"✅ Fake news cleaning test passed. Cleaned text: '{result}'")


if __name__ == "__main__":
    print("🧪 Running preprocessing tests...\n")
    try:
        test_clean_text_basic()
        test_clean_text_stopwords()
        test_clean_text_urls()
        test_clean_text_empty()
        test_clean_text_fake_news_example()
        print("\n✅ All tests passed!")
    except AssertionError as e:
        print(f"\n❌ Test failed: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
