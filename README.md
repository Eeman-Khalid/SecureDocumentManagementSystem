# Secure Document Management System (SDMS)

A Django-based Information Security course project demonstrating secure document management through authenticated access, AES-256-GCM encryption, document-level authorization, controlled sharing, and tamper-evident audit logging.

## 1. Security Features

- Django user authentication and session-based access.
- Document upload, retrieval, replacement, and deletion.
- AES-256-GCM encryption for document contents at rest.
- Random per-document Data Encryption Key (DEK).
- DEK protection using an environment-provided master encryption key.
- Separate encrypted document (`.enc`) and wrapped-key (`.key`) storage.
- Owner, viewer, and editor permissions with server-side authorization checks.
- Owner-controlled document sharing and access revocation.
- SHA-256 hash-chain audit entries and chain verification.
- Read-only audit administration.

## 2. Technology Stack

- Python 3.12.5
- Django 5.2.19
- SQLite database
- `cryptography` package for AES-GCM encryption
- HTML, CSS, and JavaScript for the web interface

## 3. Project Setup

### Prerequisites

- Python 3.12
- Git

### Installation

1. Clone the repository:

```powershell
git clone https://github.com/Eeman-Khalid/SecureDocumentManagementSystem.git
cd SecureDocumentManagementSystem
```

2. Create a virtual environment:

```powershell
python -m venv .venv
```

3. Activate the virtual environment:

```powershell
.\.venv\Scripts\Activate.ps1
```

4. Install project dependencies:

```powershell
python -m pip install -r requirements.txt
```

5. Configure the local environment.

Create a local `.env` file in the project root and provide the master encryption key using the following environment variable:

```env
DOCUMENT_MASTER_KEY=your_base64_encoded_32_byte_key
```

The key must be Base64-encoded and decode to exactly 32 bytes. Never commit the `.env` file or expose the master encryption key.

The project uses SQLite, with the database file configured as `db.sqlite3`.

6. Apply database migrations:

```powershell
python manage.py migrate
```

7. Create an administrative user if required:

```powershell
python manage.py createsuperuser
```

8. Start the development server:

```powershell
python manage.py runserver
```

Open the local development address shown in the terminal to access the application.

## 4. Security and Encryption Design

- Document contents are encrypted using AES-256-GCM before being written to private file storage.
- Each document uses a randomly generated 32-byte Data Encryption Key (DEK).
- The DEK is wrapped using the master encryption key.
- A separate nonce is used for document encryption and DEK wrapping.
- The master encryption key is supplied through environment configuration.
- The database stores document metadata and authorization relationships rather than plaintext document contents.
- Encrypted document files and wrapped keys are stored separately in private storage.

The application performs encryption and decryption on the server side.

## 5. Access Control and Sharing

The system implements three document permission levels:

| Role | Permissions |
|---|---|
| Owner | Manage documents, sharing, and revocation |
| Editor | View, download, and replace documents where authorized |
| Viewer | View and download documents |

All document operations enforce authorization on the server side. Document UUIDs are identifiers and do not replace access-control checks.

Document owners can share documents with registered users and revoke access. Revocation blocks future authorized requests but cannot recall documents that users have already downloaded.

## 6. Audit and Accountability

The system maintains audit records for relevant document and sharing activities.

Audit entries are linked through a SHA-256 hash chain. Chain verification detects modified entries and broken links.

The audit mechanism is tamper-evident, not fully immutable against an attacker with privileged database access. Production deployments should use externally protected or append-only audit backups.

## 7. Testing and Verification

The following commands are used to verify the application:

```powershell
python manage.py check
python manage.py test
```

### Latest Test Results

The complete Django test suite was executed during final verification.

- Total tests: 32
- Passed: 32
- Failed: 0
- Errors: 0
- Execution time: 78.473 seconds
- Django system check: No issues identified.

**Overall result: All 32 tests passed successfully.**

## 8. Repository and Secret Handling

The following files and information must remain private and must not be committed to the public repository:

- `.env` files
- Master encryption keys
- Database credentials and passwords
- Private document storage files
- Real confidential documents

The master encryption key must be backed up securely. Losing the key may make encrypted documents unrecoverable.

Before committing changes, review the repository status and whitespace errors:

```powershell
git status
git diff --check
```

Stage only the intended source-code and documentation files. Avoid broad staging commands that could accidentally include secrets or private files.

## 9. Submission Evidence

The project submission includes:

- Security Design and Testing Report
- System architecture diagram
- Threat model and security analysis
- Five Design Change Records (DCRs)
- Security testing results
- Screenshots for the required security demonstrations

Screenshots are maintained separately as submission evidence.

## 10. Security Limitations

- The project is an academic prototype and has not been deployed as a production service.
- The master encryption key is managed through environment configuration rather than a dedicated Key Management Service (KMS) or Hardware Security Module (HSM).
- Audit hash chaining detects tampering but cannot independently prevent a privileged attacker from rewriting the entire database chain.
- Revocation cannot invalidate copies of documents already downloaded by authorized users.
- Production deployment would require additional operational controls, secure key rotation and recovery procedures, hardened hosting, and external audit-log protection.