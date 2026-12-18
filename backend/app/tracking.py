import secrets

TRACKING_PREFIX = "TH"
# No 0/O/1/I so numbers are easy to read out loud and type.
TRACKING_ALPHABET = "23456789ABCDEFGHJKLMNPQRSTUVWXYZ"
TRACKING_RANDOM_LENGTH = 12


def generate_tracking_number() -> str:
    # Random, not sequential: nobody can guess another customer's parcel or count our volume.
    return TRACKING_PREFIX + "".join(secrets.choice(TRACKING_ALPHABET) for _ in range(TRACKING_RANDOM_LENGTH))
