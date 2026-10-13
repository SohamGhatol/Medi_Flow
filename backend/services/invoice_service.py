import base64
import io

from flask import current_app
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

from models.sale import Sale


class InvoiceService:
    @staticmethod
    def generate_pdf(sale: Sale) -> bytes:
        """
        Generates a professional PDF invoice for a sale.
        """
        buffer = io.BytesIO()
        pdf = canvas.Canvas(buffer, pagesize=letter)
        width, height = letter

        pharmacy_name = current_app.config.get("PHARMACY_NAME", "Medi-Flow Pharmacy")
        pharmacy_address = current_app.config.get("PHARMACY_ADDRESS", "Main Street, Healthcare Complex")
        gstin = current_app.config.get("PHARMACY_GSTIN", "")
        gst_percent = float(current_app.config.get("GST_PERCENT", 0))

        # Header
        pdf.setFont("Helvetica-Bold", 16)
        pdf.drawString(50, height - 50, pharmacy_name)

        pdf.setFont("Helvetica", 9)
        pdf.drawString(50, height - 65, pharmacy_address)
        if gstin:
            pdf.drawString(50, height - 78, f"GSTIN: {gstin}")

        pdf.setFont("Helvetica-Bold", 12)
        pdf.drawRightString(width - 50, height - 50, "TAX INVOICE")
        pdf.setFont("Helvetica", 9)
        pdf.drawRightString(width - 50, height - 65, f"Invoice #: {sale.sale_id}")
        pdf.drawRightString(width - 50, height - 78, f"Date: {sale.date.strftime('%Y-%m-%d %H:%M') if sale.date else 'N/A'}")

        # Divider
        pdf.setLineWidth(0.5)
        pdf.line(50, height - 90, width - 50, height - 90)

        # Customer & Cashier info
        pdf.setFont("Helvetica", 10)
        pdf.drawString(50, height - 110, f"Customer: {sale.customer_name or 'Walk-in Customer'}")
        cashier_name = sale.cashier.username if sale.cashier else f"User #{sale.cashier_id}" if sale.cashier_id else "N/A"
        pdf.drawString(50, height - 125, f"Cashier: {cashier_name}")
        pdf.drawRightString(width - 50, height - 110, f"Payment Mode: {sale.payment_method or 'Cash'}")

        # Table Header
        y = height - 150
        pdf.setFillColorRGB(0.9, 0.9, 0.9)
        pdf.rect(50, y - 5, width - 100, 18, fill=1, stroke=0)
        pdf.setFillColorRGB(0, 0, 0)
        pdf.setFont("Helvetica-Bold", 9)
        pdf.drawString(60, y, "Item Description")
        pdf.drawRightString(350, y, "Qty")
        pdf.drawRightString(440, y, "Unit Price (₹)")
        pdf.drawRightString(width - 60, y, "Subtotal (₹)")

        y -= 20
        pdf.setFont("Helvetica", 9)

        items = sale.items if sale.items else []
        if items:
            for item in items:
                name = item.medicine.name if item.medicine else f"Medicine #{item.medicine_id}"
                pdf.drawString(60, y, name[:40])
                pdf.drawRightString(350, y, str(item.quantity))
                pdf.drawRightString(440, y, f"{float(item.unit_price):.2f}")
                pdf.drawRightString(width - 60, y, f"{float(item.subtotal):.2f}")
                y -= 18
        elif sale.medicine:
            name = sale.medicine.name
            pdf.drawString(60, y, name[:40])
            pdf.drawRightString(350, y, str(sale.quantity or 1))
            pdf.drawRightString(440, y, f"{float(sale.price or 0):.2f}")
            pdf.drawRightString(width - 60, y, f"{float(sale.total or 0):.2f}")
            y -= 18

        # Totals Section
        pdf.line(50, y + 5, width - 50, y + 5)
        y -= 15

        subtotal = float(sale.total or 0)
        pdf.drawRightString(440, y, "Subtotal:")
        pdf.drawRightString(width - 60, y, f"₹{subtotal:.2f}")
        y -= 15

        if gst_percent > 0:
            gst_amount = subtotal * (gst_percent / 100.0)
            grand_total = subtotal + gst_amount
            pdf.drawRightString(440, y, f"GST ({gst_percent}%):")
            pdf.drawRightString(width - 60, y, f"₹{gst_amount:.2f}")
            y -= 15
        else:
            grand_total = subtotal

        pdf.setFont("Helvetica-Bold", 11)
        pdf.drawRightString(440, y, "Grand Total:")
        pdf.drawRightString(width - 60, y, f"₹{grand_total:.2f}")

        # Footer
        pdf.setFont("Helvetica-Oblique", 8)
        pdf.drawString(50, 40, "Thank you for choosing Medi-Flow. Prompt recovery!")

        pdf.save()
        buffer.seek(0)
        pdf_bytes = buffer.read()
        buffer.close()
        return pdf_bytes

    @classmethod
    def generate_base64_invoice(cls, sale: Sale) -> str:
        pdf_bytes = cls.generate_pdf(sale)
        return base64.b64encode(pdf_bytes).decode('utf-8')
