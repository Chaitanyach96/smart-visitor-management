import qrcode

from io import BytesIO
from django.core.files.base import ContentFile


def generate_visitor_qr(visitor):

    qr_data = str(visitor.visitor_code)

    qr = qrcode.QRCode(
        version=1,
        box_size=10,
        border=4
    )

    qr.add_data(qr_data)
    qr.make(fit=True)

    qr_image = qr.make_image(
        fill_color="black",
        back_color="white"
    )

    buffer = BytesIO()
    qr_image.save(buffer, format="PNG")

    file_name = f"visitor_{visitor.visitor_code}.png"

    visitor.qr_code.save(
        file_name,
        ContentFile(buffer.getvalue()),
        save=False
    )

    buffer.close()

    visitor.save(update_fields=["qr_code"])

    return visitor.qr_code
