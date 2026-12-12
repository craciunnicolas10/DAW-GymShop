"""Checks and cleans uploaded images.

Steganography hides data inside a picture. The two usual tricks are:
  1. extra bytes appended after the end of the image (a script or an archive glued to a JPG/PNG);
  2. data hidden in the image itself (the lowest bits of the pixels) or in its metadata (EXIF).

What this class does:
  - opens the file with Pillow, so only real JPEG / PNG / WebP images are accepted (not just the extension);
  - rejects files that have extra data after the end of the image (trick 1);
  - draws the image again and saves it as a new lossy WebP file without metadata. Lossy compression
    changes the lowest bits of the pixels, so data hidden there (trick 2) is destroyed.
"""

import io

from PIL import Image, UnidentifiedImageError

ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP"}
MAX_PIXELS = 25_000_000  # protects the server against huge "decompression bomb" images
MAX_SIDE = 1600  # bigger images are scaled down
OUTPUT_QUALITY = 85
JPEG_END = b"\xff\xd9"
PNG_END = b"IEND"


class UnsafeImageError(Exception):
    """The uploaded file is not a valid image or looks manipulated."""


def has_hidden_trailing_data(data, image_format):
    """True if there are bytes after the official end of the image file."""
    if image_format == "JPEG":
        end = data.rfind(JPEG_END)
        return end == -1 or len(data[end + len(JPEG_END) :].strip(b"\x00")) > 0
    if image_format == "PNG":
        end = data.rfind(PNG_END)
        return end == -1 or len(data) > end + len(PNG_END) + 4  # 4 bytes of CRC follow the IEND chunk
    if image_format == "WEBP":
        declared_size = int.from_bytes(data[4:8], "little") + 8  # RIFF header: size of the whole file
        return len(data) > declared_size + (declared_size % 2)
    return True


class ImageSanitizer:
    def clean(self, data):
        """Return the cleaned image as WebP bytes, or raise UnsafeImageError."""
        try:
            with Image.open(io.BytesIO(data)) as image:
                image_format = image.format
                if image_format not in ALLOWED_FORMATS:
                    raise UnsafeImageError("Fișierul nu este o imagine JPG, PNG sau WebP.")
                if image.width * image.height > MAX_PIXELS:
                    raise UnsafeImageError("Imaginea are o rezoluție prea mare.")
                image.load()
                if has_hidden_trailing_data(data, image_format):
                    raise UnsafeImageError("Imaginea conține date ascunse și a fost respinsă.")
                return self._redraw(image)
        except (UnidentifiedImageError, OSError, Image.DecompressionBombError, SyntaxError) as error:
            raise UnsafeImageError("Fișierul nu este o imagine validă.") from error

    @staticmethod
    def _redraw(image):
        image = image.convert("RGBA" if image.mode in ("RGBA", "LA", "P") else "RGB")
        image.thumbnail((MAX_SIDE, MAX_SIDE))
        clean_image = Image.new(image.mode, image.size)
        clean_image.paste(image)  # copies only the pixels: no EXIF, no comments, no extra chunks
        output = io.BytesIO()
        clean_image.save(output, format="WEBP", quality=OUTPUT_QUALITY)
        return output.getvalue()
