"""Stands in for the ``cryptography`` package, which has no build for Android.

The backend's credential store uses only ``AESGCM``. Here the cipher is the
phone's own (javax.crypto), and the key file is locked by the Android Keystore.
"""
from __future__ import annotations

import os
import sys
import types


def install() -> None:
    from java import jarray, jbyte, jclass

    phone = jclass("net.pu2bru.qsomanager.Phone")

    def java(data):
        return None if data is None else jarray(jbyte)(data)

    class AESGCM:
        def __init__(self, key: bytes) -> None:
            self._key = bytes(key)

        @staticmethod
        def generate_key(bit_length: int) -> bytes:
            return os.urandom(bit_length // 8)

        def encrypt(self, nonce, data, associated_data):
            return bytes(phone.encrypt(java(self._key), java(nonce), java(data), java(associated_data)))

        def decrypt(self, nonce, data, associated_data):
            return bytes(phone.decrypt(java(self._key), java(nonce), java(data), java(associated_data)))

    name = ""
    for part in ("cryptography", "hazmat", "primitives", "ciphers", "aead"):
        name = f"{name}.{part}" if name else part
        module = types.ModuleType(name)
        module.__path__ = []
        sys.modules[name] = module
    sys.modules[name].AESGCM = AESGCM

    from app.services import credential_store

    credential_store.KEY_GUARD = credential_store.KeyGuard(
        prefix=b"AKS1:",
        protect=lambda raw: bytes(phone.protect(java(raw))),
        unprotect=lambda raw: bytes(phone.unprotect(java(raw))),
    )
