
class EncryptionServiceNotConfigured(Exception):
    pass


def encrypt_and_store(uploaded_file, storage_key):
    """
    Razia will implement this function.

    Expected return:
    {
        "content_type": uploaded_file.content_type,
        "file_size": uploaded_file.size
    }

    The function must encrypt the uploaded content and
    store ciphertext outside the public web directory.
    """
    raise EncryptionServiceNotConfigured(
        "Document encryption service is not integrated yet."
    )


def decrypt_document(document):
    """
    Razia will implement this function.
    It must verify integrity and return decrypted file content.
    """
    raise EncryptionServiceNotConfigured(
        "Document decryption service is not integrated yet."
    )


def delete_encrypted_file(document):
    """
    Razia will implement secure deletion of stored ciphertext.
    """
    raise EncryptionServiceNotConfigured(
        "Secure storage service is not integrated yet."
    )
