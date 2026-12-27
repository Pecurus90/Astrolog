"""The account's name and password (ADR 0058), in a file beside the database: a database made again
must not leave the NAS open. Deleted by hand, the password is forgotten."""

import hashlib
import hmac
import json
import logging
import os
import re
import secrets
import unicodedata
from dataclasses import asdict, dataclass
from enum import StrEnum
from functools import cache
from pathlib import Path

from ..notify.register import print_of
from ..startup import OWNER_ONLY

log = logging.getLogger(__name__)

# Name of the account's file, next to the database.
FILE_NAME = "accesso.json"
# The ending of the file while it is written.
_HALF = ".tmp"
# The shortest password. [C NIST SP 800-63B-4 3.1.1.2: 15 characters when it is the only factor]
PASSWORD_MIN = 15
# The longest one taken. [C NIST SP 800-63B-4 3.1.1.2: at least 64 must be allowed]
PASSWORD_MAX = 128
# The longest user name.
USER_MAX = 60  # [D ADR 0058: it fits its row]
# scrypt's cost. [C OWASP Password Storage: N=2^14 (16 MiB), r=8, p=5, for a NAS with little memory]
_N, _R, _P = 2**14, 8, 5
# Random bytes that make two equal passwords two hashes.
_SALT_BYTES = 16  # [C NIST SP 800-63B-4 3.1.1.2: at least 32 bits; RFC 7914 test vectors use 16]
# The common passwords, each as `print_of` it.
_COMMON_FILE = Path(__file__).with_name("common_passwords.json")
# The same few characters over and over, whole: "abcabcabcabcabc".
_REPEATED = re.compile(r"(.{1,5}?)\1+", re.DOTALL)  # [T] five: a third of the shortest password


class Refusal(StrEnum):
    """Why a new password is not taken."""

    SHORT = "password_short"
    LONG = "password_long"
    COMMON = "password_common"


@dataclass(frozen=True, slots=True)
class Account:
    """Who may enter from another device. `id` changes with every new password."""

    id: str
    user: str
    salt: str
    hash: str
    n: int
    r: int
    p: int

    def is_user(self, user: str) -> bool:
        """Whether that is its name, capitals and outer spaces aside."""
        return hmac.compare_digest(folded(user).encode(), folded(self.user).encode())

    def takes(self, password: str) -> bool:
        """Whether that is its password: a tenth of a second of work, on purpose."""
        made = _hashed(password, bytes.fromhex(self.salt), self.n, self.r, self.p)
        return hmac.compare_digest(made, self.hash)


# In force when the file cannot be read: closed, never open. No password gives this hash.
BROKEN = Account(id="broken", user="", salt="", hash="", n=_N, r=_R, p=_P)


def path_for(db_path: str | Path) -> Path:
    """Where the account's file is."""
    return Path(db_path).with_name(FILE_NAME)


def folded(user: str) -> str:
    """A name as names are compared."""
    return unicodedata.normalize("NFC", user.strip()).casefold()


def _hashed(password: str, salt: bytes, n: int, r: int, p: int) -> str:
    """The password's hash; NFC, so every keyboard's accents are the same [C NIST 3.1.1.2]."""
    text = unicodedata.normalize("NFC", password).encode()
    return hashlib.scrypt(text, salt=salt, n=n, r=r, p=p, dklen=hashlib.sha256().digest_size).hex()


@cache
def _common() -> frozenset[str]:
    """The common passwords' prints (NOTICE beside)."""
    return frozenset(json.loads(_COMMON_FILE.read_bytes()))


def refusal(user: str, password: str) -> Refusal | None:
    """Why that password is not taken, None when it is. No rule on its characters [C NIST 3.1.1.2]:
    long, and not one that everybody tries."""
    text = unicodedata.normalize("NFC", password)
    if len(text) < PASSWORD_MIN:
        return Refusal.SHORT
    if len(text) > PASSWORD_MAX:
        return Refusal.LONG
    plain = text.casefold()
    known = print_of(plain) in _common()
    # the name or the app's, alone or again and again
    named = any(not plain.replace(w, "").strip() for w in (folded(user), "astrolog") if w)
    return Refusal.COMMON if known or named or _REPEATED.fullmatch(plain) else None


def made(user: str, password: str) -> Account:
    """A new account, not yet written."""
    salt = secrets.token_bytes(_SALT_BYTES)
    hashed = _hashed(password, salt, _N, _R, _P)
    return Account(secrets.token_hex(4), user.strip(), salt.hex(), hashed, _N, _R, _P)


def read(db_path: str | Path) -> Account | None:
    """The account; None: no password set. A file that does not read is `BROKEN`."""
    try:
        kept = json.loads(path_for(db_path).read_bytes())
        return Account(**kept)
    except FileNotFoundError:
        return None
    except (OSError, ValueError, TypeError):
        log.exception("accesso: il file non si legge, da fuori resta chiuso")
        return BROKEN


def save(db_path: str | Path, account: Account) -> None:
    """Whole, and its owner's alone: a crash mid-write leaves the old one."""
    target = path_for(db_path)
    tmp = target.with_suffix(_HALF)
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, OWNER_ONLY)
    with os.fdopen(fd, "wb") as f:
        f.write(json.dumps(asdict(account)).encode())
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, target)


def forget(db_path: str | Path) -> None:
    """No password any more."""
    path_for(db_path).unlink(missing_ok=True)
