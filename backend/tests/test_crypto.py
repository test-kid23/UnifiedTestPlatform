from app.utils.crypto import decrypt_value, encrypt_value


class TestCrypto:
    def test_round_trip(self) -> None:
        plaintext = "sensitive_value"
        encrypted = encrypt_value(plaintext)
        assert encrypted != plaintext.encode()
        assert decrypt_value(encrypted) == plaintext

    def test_different_ciphertexts(self) -> None:
        """每次加密结果应该不同（随机 IV）"""
        ct1 = encrypt_value("hello")
        ct2 = encrypt_value("hello")
        assert ct1 != ct2
        assert decrypt_value(ct1) == decrypt_value(ct2) == "hello"
