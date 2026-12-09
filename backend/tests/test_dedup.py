from app.services.deduplication import dedupe_key, normalize_domain


def test_domain_normalisation():
    assert normalize_domain("https://www.Example.com/about") == "example.com"
    assert normalize_domain("example.com") == "example.com"
    assert normalize_domain(None) is None


def test_dedupe_same_domain():
    assert dedupe_key("A", "Bengaluru", "http://www.x.com") == dedupe_key("B", "Bengaluru", "https://x.com/c")
