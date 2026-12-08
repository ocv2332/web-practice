from io import BytesIO

from PIL import Image
from pathlib import Path
from tempfile import NamedTemporaryFile

MAX_POSTER_BYTES = 5 * 1024 * 1024
MAX_POSTER_EDGE = 4096

POSTER_DIR = Path(__file__).resolve().parents[3] / "var" / "posters"
FORMATS = {
    "image/jpeg": ("JPEG", ".jpg", "RGB"),
    "image/png": ("PNG", ".png", "RGBA"),
}


class InvalidPoster(ValueError):
    pass


def validate_poster(data: bytes, content_type: str) -> tuple[bytes, str]:
    if not data or len(data) > MAX_POSTER_BYTES:
        raise InvalidPoster("Размер постера должен быть от 1 байта до 5 МиБ.")

    spec = FORMATS.get(content_type)
    if spec is None:
        raise InvalidPoster("Допустимы только JPEG и PNG.")

    image_format, extension, mode = spec

    try:
        with Image.open(BytesIO(data), formats=[image_format]) as image:
            if max(image.size) > MAX_POSTER_EDGE:
                raise InvalidPoster("Ширина и высота постера должны быть до 4096 пикселей.")

            image.load()
            with image.convert(mode) as clean:
                clean.info.clear()
                output = BytesIO()
                clean.save(output, format=image_format)
    except (OSError, SyntaxError, Image.DecompressionBombError) as error:
        raise InvalidPoster("Содержимое файла не соответствует заявленному формату.") from error

    return output.getvalue(), extension

def save_poster(data: bytes, content_type: str) -> str:
    content, extension = validate_poster(data, content_type)

    POSTER_DIR.mkdir(mode=0o700, parents=True, exist_ok=True)
    file = NamedTemporaryFile(dir=POSTER_DIR, suffix=extension, delete=False)
    path = Path(file.name)

    try:
        with file:
            file.write(content)
    except OSError:
        path.unlink(missing_ok=True)
        raise

    return path.name