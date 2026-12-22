"""Validate uploaded image contents and identify their actual format."""
from wtforms.validators import ValidationError


IMAGE_SIGNATURES = (
    ("png", lambda header: header.startswith(b"\x89PNG\r\n\x1a\n")),
    ("jpg", lambda header: header.startswith(b"\xff\xd8\xff")),
    ("webp", lambda header: len(header) >= 12 and header[:4] == b"RIFF" and header[8:12] == b"WEBP"),
)


def image_extension(file_storage):
    """Return the image extension from file bytes, preserving the stream position."""
    if not file_storage or not file_storage.filename:
        return None
    stream = file_storage.stream
    position = stream.tell()
    try:
        header = stream.read(12)
    finally:
        stream.seek(position)
    for extension, matches in IMAGE_SIGNATURES:
        if matches(header):
            return extension
    return None


def validate_image_field(form, field):
    if field.data and field.data.filename and not image_extension(field.data):
        raise ValidationError("Завантажте справжнє зображення PNG, JPG або WEBP.")
