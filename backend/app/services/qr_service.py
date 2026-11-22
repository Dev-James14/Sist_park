"""Generación de la imagen del QR."""
import io


class QRService:
    def imagen_png(self, payload: str) -> bytes:
        import qrcode  # dependencia: qrcode[pil]
        buffer = io.BytesIO()
        qrcode.make(payload).save(buffer, format="PNG")
        return buffer.getvalue()
