from io import BytesIO
from PIL import Image, ImageOps


def clean(data: bytes):
    img = Image.open(BytesIO(data), formats=["JPEG", "PNG", "WEBP"])
    if img.width * img.height > 16000000 or getattr(img, "is_animated", False):
        raise ValueError()
    img = ImageOps.exif_transpose(img).convert("RGB")
    img.thumbnail((1280, 1280))
    out = BytesIO()
    img.save(out, "JPEG", quality=90)
    return img, out.getvalue()


def transform():
    from torchvision import transforms as T

    return T.Compose(
        [
            T.Resize((224, 224)),
            T.ToTensor(),
            T.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
        ]
    )
