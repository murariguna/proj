import os
import secrets
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent

SECRETS_DIR = Path(
    os.getenv("UAV_SECRETS_DIR", str(BASE_DIR / ".secrets"))
)


def main():
    os.umask(0o077)

    SECRETS_DIR.mkdir(mode=0o700, parents=True, exist_ok=True)
    SECRETS_DIR.chmod(0o700)

    for filename in ("signing.key", "encryption.key"):
        path = SECRETS_DIR / filename

        try:
            with path.open("xb") as file:
                file.write(secrets.token_bytes(32))

            print(f"[CREATED] {filename}")

        except FileExistsError:
            if (
                path.is_symlink()
                or not path.is_file()
                or path.stat().st_mode & 0o077
                or path.stat().st_size != 32
            ):
                raise RuntimeError(f"Invalid existing key: {path}")

            print(f"[PRESERVED] {filename}")

    print("\nKey setup completed successfully.")
    print("Key size: 256 bits")
    print("Existing keys were not overwritten.")


if __name__ == "__main__":
    main()
