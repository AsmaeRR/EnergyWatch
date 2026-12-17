import random
import secrets
import string

SYMBOLS = "!@#$%&*?-_+="
AMBIGUOUS = "O0Il1o"


def generate_password(length=16, avoid_ambiguous=True):
    """Mot de passe aléatoire (module secrets) avec minuscule, majuscule, chiffre et symbole."""
    pools = [string.ascii_lowercase, string.ascii_uppercase, string.digits, SYMBOLS]
    if avoid_ambiguous:
        pools = ["".join(c for c in p if c not in AMBIGUOUS) for p in pools]
    chars = [secrets.choice(p) for p in pools]
    allowed = "".join(pools)
    chars += [secrets.choice(allowed) for _ in range(max(length, 8) - len(chars))]
    random.SystemRandom().shuffle(chars)
    return "".join(chars)


def strength(pw):
    """Retourne (score 0-100, libellé)."""
    if not pw:
        return 0, "—"
    classes = sum(any(f(c) for c in pw) for f in (str.islower, str.isupper, str.isdigit,
                                                  lambda c: c in string.punctuation))
    score = min(len(pw), 20) * 3 + classes * 10
    if len(set(pw)) < 5:
        score -= 30
    score = max(0, min(score, 100))
    label = "Faible" if score < 45 else "Moyen" if score < 70 else "Fort" if score < 90 else "Très fort"
    return score, label
