# Existing F4 localization utility — local reference

Located on Windows on 2026-11-27.

- Directory: C:\Users\Admin\Downloads\af\af decrypt
- Filename: nzqq_decrypt_f4_ini.py
- Size: 7,265 bytes
- SHA-256: 27a6fef37b92d83d0d92933922b1385bb08057de8524116a0bb0813e250e9450
- Last modified: 2026-10-20 (Windows file timestamp)

The directory also contains four historical UTF-8 BOM plaintext INI exports:
DefaultCommonDataLibrary, DefaultCompat, DefaultEngine, and DefaultTGNet.
Their compatibility with v155 has not been established.

The original script is retained on Windows, not copied into Git. A static
inspection identified literal key-related assignments and Windows native
library access. No key material, script implementation, or complete exported
game resource is included in this reference.

The Linux v155 client copy is located at:
/mnt/media/NiZhan155Version/逆战/

The existing translation framework accepts supported plaintext localization
exports. This reference is not confirmation of F4 codec compatibility,
authorization to publish key material, or approval to alter the client.

## Local integrity verification

The repository includes a generic, read-only fingerprint verifier at
tools/verify_local_utility.py. Provide a local file path and the expected
SHA-256 from the reference above. The verifier reports a matching or differing
fingerprint without importing, executing, copying, or uploading the file.
It is not a decryption implementation.
