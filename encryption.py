"""
encryption.py
-------------
Handles AES-256 (CBC mode) encryption and decryption of chat messages.

Workflow implemented here:
    plaintext -> pad -> AES-CBC encrypt (random IV per message) -> base64(IV + ciphertext)
    stored_value -> base64 decode -> split IV / ciphertext -> AES-CBC decrypt -> unpad -> plaintext

The server NEVER stores plaintext messages - only the base64 string produced by
`encrypt_message` is written to the database. Decryption happens only at the moment
a message is displayed to the intended user.
"""

import base64
import os

from cryptography.hazmat.primitives import padding
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

from config import Config

# AES block size in bytes (128 bits, standard for AES regardless of key size)
BLOCK_SIZE_BITS = 128


def _get_key_bytes() -> bytes:
    """
    Normalize the configured AES_SECRET_KEY into exactly 32 bytes (AES-256).
    If the provided key string isn't exactly 32 bytes, it's hashed/padded
    deterministically so AES always receives a valid key length.
    """
    key = Config.AES_SECRET_KEY.encode("utf-8")
    if len(key) == 32:
        return key
    # Fallback: derive a 32-byte key deterministically from whatever was provided.
    # (Uses SHA-256 so any length input still yields a valid AES-256 key.)
    import hashlib
    return hashlib.sha256(key).digest()


def encrypt_message(plaintext: str) -> str:
    """
    Encrypt a plaintext string using AES-256-CBC with a random IV.

    Returns:
        A base64-encoded string containing (IV + ciphertext), safe to store in SQLite
        as a TEXT column.
    """
    if plaintext is None:
        plaintext = ""

    key = _get_key_bytes()
    iv = os.urandom(16)  # random 16-byte IV for every message (CBC requirement)

    # PKCS7 padding so plaintext length is a multiple of the AES block size
    padder = padding.PKCS7(BLOCK_SIZE_BITS).padder()
    padded_data = padder.update(plaintext.encode("utf-8")) + padder.finalize()

    cipher = Cipher(algorithms.AES(key), modes.CBC(iv))
    encryptor = cipher.encryptor()
    ciphertext = encryptor.update(padded_data) + encryptor.finalize()

    # Prepend IV to ciphertext so it can be recovered during decryption
    combined = iv + ciphertext
    return base64.b64encode(combined).decode("utf-8")


def decrypt_message(encrypted_text: str) -> str:
    """
    Decrypt a base64-encoded (IV + ciphertext) string produced by encrypt_message.

    Returns:
        The original plaintext string. If decryption fails for any reason
        (corrupted data, wrong key, etc.), returns a safe placeholder string
        instead of raising, so a single bad row can't crash the chat view.
    """
    try:
        key = _get_key_bytes()
        combined = base64.b64decode(encrypted_text)

        iv = combined[:16]
        ciphertext = combined[16:]

        cipher = Cipher(algorithms.AES(key), modes.CBC(iv))
        decryptor = cipher.decryptor()
        padded_plaintext = decryptor.update(ciphertext) + decryptor.finalize()

        unpadder = padding.PKCS7(BLOCK_SIZE_BITS).unpadder()
        plaintext = unpadder.update(padded_plaintext) + unpadder.finalize()

        return plaintext.decode("utf-8")
    except Exception:
        return "[Unable to decrypt message]"
