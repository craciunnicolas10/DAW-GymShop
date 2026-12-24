"""Image CAPTCHA: the visitor must type the characters shown in a distorted image.

The answer is never sent to the browser in clear text: the session (a signed cookie) keeps only an
HMAC of it, made with the SECRET_KEY, so a bot can not read or compute it. Each challenge
expires after a few minutes and can be checked only once: the server remembers the used ones,
because a bot could send an old cookie again.
"""

import base64
import hashlib
import hmac
import io
import random
import secrets
import time

from PIL import Image, ImageDraw, ImageFilter, ImageFont

SESSION_KEY = "captcha"
ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"  # without 0/O and 1/I/L, which look alike
LENGTH = 5
LIFETIME_SECONDS = 300
WIDTH, HEIGHT = 180, 64

used_nonces = set()


def generate_text():
    return "".join(secrets.choice(ALPHABET) for _ in range(LENGTH))


def hash_answer(answer, nonce, secret_key):
    message = f"{nonce}:{answer.strip().upper()}".encode()
    return hmac.new(secret_key.encode(), message, hashlib.sha256).hexdigest()


def draw_image(text):
    """Draw the text with random positions, colors, noise lines and dots; return a PNG data URI."""
    rng = random.Random()
    image = Image.new("RGB", (WIDTH, HEIGHT), (rng.randint(230, 255), rng.randint(230, 255), rng.randint(230, 255)))
    draw = ImageDraw.Draw(image)
    font = ImageFont.load_default(size=38)

    for index, character in enumerate(text):
        color = (rng.randint(0, 120), rng.randint(0, 120), rng.randint(0, 120))
        position = (12 + index * 32 + rng.randint(-3, 3), rng.randint(2, 16))
        draw.text(position, character, font=font, fill=color)

    for _ in range(6):
        start = (rng.randint(0, WIDTH), rng.randint(0, HEIGHT))
        end = (rng.randint(0, WIDTH), rng.randint(0, HEIGHT))
        draw.line([start, end], fill=(rng.randint(80, 200),) * 3, width=2)
    for _ in range(300):
        draw.point((rng.randint(0, WIDTH - 1), rng.randint(0, HEIGHT - 1)), fill=(rng.randint(0, 255),) * 3)

    image = image.filter(ImageFilter.SMOOTH)
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buffer.getvalue()).decode()


def new_challenge(session, secret_key):
    """Create a new CAPTCHA, remember its hashed answer in the session and return the image."""
    text = generate_text()
    nonce = secrets.token_hex(8)
    session[SESSION_KEY] = {
        "nonce": nonce,
        "hash": hash_answer(text, nonce, secret_key),
        "expires": time.time() + LIFETIME_SECONDS,
    }
    return draw_image(text)


def check_answer(session, secret_key, answer):
    """True if the answer is correct, the challenge is not expired and was not checked before."""
    challenge = session.pop(SESSION_KEY, None)
    if challenge is None or challenge["nonce"] in used_nonces or time.time() > challenge["expires"]:
        return False
    used_nonces.add(challenge["nonce"])
    expected = hash_answer(answer, challenge["nonce"], secret_key)
    return hmac.compare_digest(expected, challenge["hash"])
