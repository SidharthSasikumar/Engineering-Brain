from core.security import SecretMasker


def test_secret_masker_replaces_token():
    masker = SecretMasker()
    text = "API_KEY=abcd1234abcd1234"
    result = masker.scrub(text)
    assert "<redacted>" in result
