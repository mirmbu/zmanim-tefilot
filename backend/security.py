"""סיסמאות (scrypt מה-stdlib) ואסימוני התחברות."""
import hashlib
import hmac
import secrets


def hash_password(password):
    """מגבבת סיסמה עם scrypt וערבוב אקראי (salt). בפורמט: scrypt$salt$hash. הסיסמה עצמה לא נשמרת לעולם."""
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1)
    return f"scrypt${salt.hex()}${digest.hex()}"


def verify_password(password, stored):
    """בודקת אם סיסמה תואמת לגיבוב השמור (השוואה בטוחה מפני התקפות תזמון)."""
    try:
        scheme, salt_hex, digest_hex = stored.split("$")
        if scheme != "scrypt":
            return False
        digest = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt_hex), n=2**14, r=8, p=1)
        return hmac.compare_digest(digest.hex(), digest_hex)
    except ValueError:
        return False


def new_token():
    """מחזיר (אסימון לשליחה ללקוח, גיבוב לשמירה ב-DB)."""
    token = secrets.token_urlsafe(32)
    return token, hash_token(token)


def hash_token(token):
    """גיבוב SHA-256 של אסימון. ב-DB שומרים רק את הגיבוב, כך שגם דליפת ה-DB לא חושפת אסימונים."""
    return hashlib.sha256(token.encode()).hexdigest()
