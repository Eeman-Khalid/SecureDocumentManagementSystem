
import base64
import os
import tempfile
from pathlib import Path

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from django.conf import settings


class EncryptionServiceNotConfigured(Exception):
    """Raised when encryption configuration is missing or invalid."""


class DocumentIntegrityError(Exception):
    """Raised when encrypted document data has been modified."""


class DocumentStorageError(Exception):
    """Raised when encrypted document files are missing or inaccessible."""


def get_master_key():
    """Load and validate the 256-bit master key from the environment."""
    encoded_key = os.environ.get("DOCUMENT_MASTER_KEY")

    if not encoded_key:
        raise EncryptionServiceNotConfigured(
            "DOCUMENT_MASTER_KEY is missing from .env."
        )

    try:
        master_key = base64.b64decode(encoded_key, validate=True)
    except Exception as error:
        raise EncryptionServiceNotConfigured(
            "DOCUMENT_MASTER_KEY is not valid Base64."
        ) from error

    if len(master_key) != 32:
        raise EncryptionServiceNotConfigured(
            "DOCUMENT_MASTER_KEY must decode to exactly 32 bytes."
        )

    return master_key


def get_storage_paths(storage_key):
    """Generate private file paths using the document's UUID storage key."""
    root = Path(settings.PRIVATE_STORAGE_ROOT)
    root.mkdir(parents=True, exist_ok=True)

    safe_key = str(storage_key)

    return (
        root / f"{safe_key}.enc",
        root / f"{safe_key}.key"
    )


def write_atomically(destination, content):
    """Write a file through a temporary file before replacing its destination."""
    destination = Path(destination)
    temporary_path = None

    try:
        with tempfile.NamedTemporaryFile(
            mode="wb",
            dir=destination.parent,
            delete=False
        ) as temporary_file:
            temporary_path = Path(temporary_file.name)
            temporary_file.write(content)
            temporary_file.flush()
            os.fsync(temporary_file.fileno())

        os.replace(temporary_path, destination)

    finally:
        if temporary_path and temporary_path.exists():
            temporary_path.unlink()


def encrypt_and_store(uploaded_file, storage_key):
    """
    Encrypt the uploaded document using AES-256-GCM.
    Encrypt its random data key using the master key.
    Store both encrypted files outside public media storage.
    """
    master_key = get_master_key()

    data_key = AESGCM.generate_key(bit_length=256)
    file_nonce = os.urandom(12)
    wrapping_nonce = os.urandom(12)

    document_id = str(storage_key)

    file_aad = f"FILE:{document_id}".encode("utf-8")
    key_aad = f"DEK:{document_id}".encode("utf-8")

    uploaded_file.seek(0)
    plaintext = uploaded_file.read()
    uploaded_file.seek(0)

    encrypted_content = AESGCM(data_key).encrypt(
        file_nonce,
        plaintext,
        file_aad
    )

    wrapped_data_key = AESGCM(master_key).encrypt(
        wrapping_nonce,
        data_key,
        key_aad
    )

    encrypted_path, key_path = get_storage_paths(storage_key)

    try:
        write_atomically(
            encrypted_path,
            file_nonce + encrypted_content
        )

        write_atomically(
            key_path,
            wrapping_nonce + wrapped_data_key
        )

    except Exception:
        encrypted_path.unlink(missing_ok=True)
        key_path.unlink(missing_ok=True)
        raise

    return {
        "content_type": uploaded_file.content_type or "",
        "file_size": len(plaintext)
    }


def decrypt_document(document):
    """Decrypt a document and authenticate its contents using AES-GCM."""
    master_key = get_master_key()

    encrypted_path, key_path = get_storage_paths(
        document.storage_key
    )

    try:
        encrypted_data = encrypted_path.read_bytes()
        wrapped_key_data = key_path.read_bytes()
    except OSError as error:
        raise DocumentStorageError(
            "Encrypted document files are missing or inaccessible."
        ) from error

    if len(encrypted_data) < 28 or len(wrapped_key_data) != 60:
        raise DocumentIntegrityError(
            "Encrypted document data has an invalid format."
        )

    file_nonce = encrypted_data[:12]
    ciphertext = encrypted_data[12:]

    wrapping_nonce = wrapped_key_data[:12]
    wrapped_data_key = wrapped_key_data[12:]

    document_id = str(document.storage_key)

    file_aad = f"FILE:{document_id}".encode("utf-8")
    key_aad = f"DEK:{document_id}".encode("utf-8")

    try:
        data_key = AESGCM(master_key).decrypt(
            wrapping_nonce,
            wrapped_data_key,
            key_aad
        )

        plaintext = AESGCM(data_key).decrypt(
            file_nonce,
            ciphertext,
            file_aad
        )

    except InvalidTag as error:
        raise DocumentIntegrityError(
            "Document integrity verification failed. "
            "The encrypted data may have been modified."
        ) from error

    return plaintext


def delete_encrypted_file(document):
    """Delete the encrypted document and its wrapped data key."""
    encrypted_path, key_path = get_storage_paths(
        document.storage_key
    )

    try:
        encrypted_path.unlink(missing_ok=True)
        key_path.unlink(missing_ok=True)
    except OSError as error:
        raise DocumentStorageError(
            "Unable to delete encrypted document files."
        ) from error
