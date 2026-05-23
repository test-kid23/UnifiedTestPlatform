from pytest import MonkeyPatch

from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)


class TestPasswordHashing:
    def test_hash_and_verify(self) -> None:
        password = "SecurePass123!"
        hashed = hash_password(password)
        assert hashed != password
        assert verify_password(password, hashed) is True

    def test_verify_wrong_password(self) -> None:
        hashed = hash_password("correct")
        assert verify_password("wrong", hashed) is False

    def test_hash_is_stable_per_call(self) -> None:
        """Each hash should be different (random salt)"""
        pw = "test123"
        h1 = hash_password(pw)
        h2 = hash_password(pw)
        assert h1 != h2
        assert verify_password(pw, h1)
        assert verify_password(pw, h2)


class TestJWT:
    def test_create_and_decode_token(self) -> None:
        token = create_access_token(subject=42)
        user_id = decode_access_token(token)
        assert user_id == 42

    def test_decode_invalid_token(self) -> None:
        assert decode_access_token("garbage.token.here") is None

    def test_decode_expired_token(self, monkeypatch: MonkeyPatch) -> None:
        monkeypatch.setattr(
            "app.core.security.timedelta",
            lambda **kw: __import__("datetime").timedelta(minutes=-1),
        )
        token = create_access_token(subject=1)
        assert decode_access_token(token) is None
