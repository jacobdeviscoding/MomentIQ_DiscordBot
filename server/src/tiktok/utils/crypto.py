"""
AES-256-GCM encryption utilities for Replit DB token sync.

This module implements the same encryption format as the Replit TypeScript implementation
in integrations/tiktok-shop/core/utils/crypto.ts.

Encrypted format: salt:iv:authTag:ciphertext
(All components are base64-encoded and joined with colons)

Parameters:
- Algorithm: aes-256-gcm
- Key length: 256 bits (32 bytes)
- IV length: 16 bytes (random per encryption)
- Salt length: 32 bytes (random per encryption)
- Auth tag length: 16 bytes
- Key derivation: scrypt (password-based)
"""
import os
import base64
import hashlib
import logging
from typing import Optional, Tuple

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt
from cryptography.hazmat.backends import default_backend

logger = logging.getLogger(__name__)

# Constants matching the TypeScript implementation
SALT_LENGTH = 32  # bytes
IV_LENGTH = 16    # bytes (also called nonce)
KEY_LENGTH = 32   # bytes (256 bits)


def _derive_key(password: str, salt: bytes) -> bytes:
    """
    Derive a 32-byte key from password using scrypt.
    
    Matches Node.js scryptSync default parameters:
    - N (cost): 16384 (2^14)
    - r (block size): 8
    - p (parallelization): 1
    """
    kdf = Scrypt(
        salt=salt,
        length=KEY_LENGTH,
        n=16384,  # 2^14, Node.js default
        r=8,
        p=1,
        backend=default_backend()
    )
    return kdf.derive(password.encode('utf-8'))


def encrypt(plaintext: str, encryption_key: str) -> str:
    """
    Encrypt a string using AES-256-GCM.
    
    Args:
        plaintext: The string to encrypt
        encryption_key: The encryption key (32+ characters)
        
    Returns:
        Encrypted string in format: salt:iv:authTag:ciphertext
        (base64-encoded components joined with colons)
    """
    if not plaintext:
        return ""
    
    # Generate random salt and IV
    salt = os.urandom(SALT_LENGTH)
    iv = os.urandom(IV_LENGTH)
    
    # Derive key from password
    key = _derive_key(encryption_key, salt)
    
    # Create cipher and encrypt
    aesgcm = AESGCM(key)
    
    # AESGCM.encrypt returns ciphertext + auth_tag concatenated
    # Auth tag is the last 16 bytes
    ciphertext_with_tag = aesgcm.encrypt(iv, plaintext.encode('utf-8'), None)
    
    # Split ciphertext and auth tag (auth tag is last 16 bytes)
    ciphertext = ciphertext_with_tag[:-16]
    auth_tag = ciphertext_with_tag[-16:]
    
    # Encode all components as base64
    salt_b64 = base64.b64encode(salt).decode('utf-8')
    iv_b64 = base64.b64encode(iv).decode('utf-8')
    auth_tag_b64 = base64.b64encode(auth_tag).decode('utf-8')
    ciphertext_b64 = base64.b64encode(ciphertext).decode('utf-8')
    
    # Return in format: salt:iv:authTag:ciphertext
    return f"{salt_b64}:{iv_b64}:{auth_tag_b64}:{ciphertext_b64}"


def decrypt(encrypted: str, encryption_key: str) -> Optional[str]:
    """
    Decrypt a string encrypted with AES-256-GCM.
    
    Args:
        encrypted: Encrypted string in format salt:iv:authTag:ciphertext
        encryption_key: The encryption key used for encryption
        
    Returns:
        Decrypted plaintext string, or None if decryption fails
    """
    if not encrypted:
        return ""
    
    try:
        # Parse the encrypted string
        parts = encrypted.split(':')
        if len(parts) != 4:
            logger.error("Invalid encrypted format: expected 4 parts separated by ':'")
            return None
        
        salt_b64, iv_b64, auth_tag_b64, ciphertext_b64 = parts
        
        # Decode base64 components
        salt = base64.b64decode(salt_b64)
        iv = base64.b64decode(iv_b64)
        auth_tag = base64.b64decode(auth_tag_b64)
        ciphertext = base64.b64decode(ciphertext_b64)
        
        # Derive key from password
        key = _derive_key(encryption_key, salt)
        
        # Create cipher and decrypt
        aesgcm = AESGCM(key)
        
        # AESGCM.decrypt expects ciphertext + auth_tag concatenated
        ciphertext_with_tag = ciphertext + auth_tag
        plaintext = aesgcm.decrypt(iv, ciphertext_with_tag, None)
        
        return plaintext.decode('utf-8')
        
    except Exception as e:
        logger.error(f"Decryption failed: {e}")
        return None


def encrypt_tokens(access_token: str, refresh_token: str, encryption_key: str) -> Tuple[str, str]:
    """
    Convenience function to encrypt both tokens at once.
    
    Args:
        access_token: The access token to encrypt
        refresh_token: The refresh token to encrypt
        encryption_key: The encryption key (32+ characters)
        
    Returns:
        Tuple of (encrypted_access_token, encrypted_refresh_token)
    """
    return (
        encrypt(access_token, encryption_key),
        encrypt(refresh_token, encryption_key) if refresh_token else ""
    )


def validate_encryption_key(key: str) -> bool:
    """
    Validate that the encryption key meets minimum requirements.
    
    Args:
        key: The encryption key to validate
        
    Returns:
        True if key is valid (32+ characters), False otherwise
    """
    return key is not None and len(key) >= 32

