"""
Generador de PDF para comprobantes electrónicos SUNAT.
Versión profesional con diseño mejorado y optimizado para 1 página.
"""

import io
from decimal import Decimal
from typing import TYPE_CHECKING
from datetime import datetime

import qrcode
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm, mm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Table,
    TableStyle,
    Spacer,
    Image,
    HRFlowable,
)
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

from app.domain.services import GeneradorPDFService

if TYPE_CHECKING:
    from app.domain.entities.venta import Venta
    from app.domain.entities.empresa import Empresa


class GeneradorPDF(GeneradorPDFService):
    """
    Genera PDF profesional de comprobantes electrónicos SUNAT.

    Características:
    - Diseño profesional tipo documento oficial
    - Optimizado para 1 página A4
    - QR legible y bien posicionado
    - Tipografía mejorada
    """

    def generar(self, venta: "Venta", empresa: "Empresa", xml_firmado: str) -> bytes:
        """Genera el PDF del comprobante."""
        buffer = io.BytesIO()

        # Configurar documento con márgenes mínimos
        doc = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            rightMargin=1.2 * cm,
            leftMargin=1.2 * cm,
            topMargin=1 * cm,
            bottomMargin=1 * cm,
        )

        # Contenedor de elementos
        elements = []

        # Estilos
        styles = getSampleStyleSheet()

        # Título principal
        title_style = ParagraphStyle(
            "CustomTitle",
            parent=styles["Heading1"],
            fontSize=14,
            textColor=colors.HexColor("#1a1a1a"),
            spaceAfter=6,
            alignment=TA_CENTER,
            leading=16,
        )

        # Estilo para datos de empresa
        company_style = ParagraphStyle(
            "CompanyStyle",
            parent=styles["Normal"],
            fontSize=9,
            leading=11,
            alignment=TA_CENTER,
            spaceAfter=2,
        )

        # Estilo normal
        normal_style = ParagraphStyle(
            "CustomNormal",
            parent=styles["Normal"],
            fontSize=9,
            leading=11,
        )

        # Estilo para totales
        total_style = ParagraphStyle(
            "TotalStyle",
            parent=styles["Normal"],
            fontSize=10,
            leading=12,
            textColor=colors.HexColor("#1a1a1a"),
        )

        # 1. HEADER - Logo y datos de empresa centrados
        tipo_comp_text = self._obtener_descripcion_tipo(venta.tipo_comprobante)
        elements.append(Paragraph(f"<b>{tipo_comp_text}</b>", title_style))
        elements.append(Paragraph(f"<b>{empresa.razon_social}</b>", company_style))
        elements.append(Paragraph(f"RUC: {empresa.ruc}", company_style))

        if (
            empresa.nombre_comercial
            and empresa.nombre_comercial != empresa.razon_social
        ):
            elements.append(Paragraph(f"{empresa.nombre_comercial}", company_style))

        elements.append(Paragraph(f"{empresa.direccion_completa()}", company_style))

        # Línea separadora
        elements.append(Spacer(1, 4))
        elements.append(HRFlowable(width="100%", thickness=1, color=colors.grey))
        elements.append(Spacer(1, 4))

        # 2. DATOS DEL DOCUMENTO - En tabla compacta
        doc_data = [
            [
                Paragraph(
                    f"<b>{venta.serie}-{venta.numero}</b>",
                    ParagraphStyle("NumDoc", parent=normal_style, fontSize=11),
                ),
                Paragraph(
                    f"Fecha: {venta.fecha_emision.strftime('%d/%m/%Y')}", normal_style
                ),
            ],
            [
                Paragraph(f"Moneda: {venta.moneda}", normal_style),
                Paragraph(f"IGV: 18%", normal_style),
            ],
        ]

        doc_table = Table(doc_data, colWidths=[doc.width * 0.5, doc.width * 0.5])
        doc_table.setStyle(
            TableStyle(
                [
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("ALIGN", (0, 0), (0, -1), "LEFT"),
                    ("ALIGN", (1, 0), (1, -1), "RIGHT"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 0),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                ]
            )
        )
        elements.append(doc_table)
        elements.append(Spacer(1, 4))

        # Línea separadora
        elements.append(HRFlowable(width="100%", thickness=0.5, color=colors.grey))
        elements.append(Spacer(1, 4))

        # 3. DATOS DEL CLIENTE
        elements.append(
            Paragraph(
                "<b>CLIENTE:</b>",
                ParagraphStyle(
                    "Label", parent=normal_style, textColor=colors.HexColor("#555555")
                ),
            )
        )

        tipo_doc = self._obtener_descripcion_documento(venta.tipo_documento_cliente)
        cliente_texto = (
            f"{venta.nombre_cliente}<br/>{tipo_doc}: {venta.numero_documento_cliente}"
        )

        if venta.direccion_cliente:
            cliente_texto += f"<br/>{venta.direccion_cliente}"

        elements.append(Paragraph(cliente_texto, normal_style))
        elements.append(Spacer(1, 8))

        # 4. DETALLE DE ITEMS - Tabla profesional
        items_data = [
            [
                Paragraph(
                    "<b>#</b>",
                    ParagraphStyle(
                        "TableHeader",
                        parent=normal_style,
                        fontSize=8,
                        textColor=colors.white,
                    ),
                ),
                Paragraph(
                    "<b>DESCRIPCIÓN</b>",
                    ParagraphStyle(
                        "TableHeader",
                        parent=normal_style,
                        fontSize=8,
                        textColor=colors.white,
                    ),
                ),
                Paragraph(
                    "<b>CANT</b>",
                    ParagraphStyle(
                        "TableHeader",
                        parent=normal_style,
                        fontSize=8,
                        textColor=colors.white,
                        alignment=TA_CENTER,
                    ),
                ),
                Paragraph(
                    "<b>P.UNIT</b>",
                    ParagraphStyle(
                        "TableHeader",
                        parent=normal_style,
                        fontSize=8,
                        textColor=colors.white,
                        alignment=TA_RIGHT,
                    ),
                ),
                Paragraph(
                    "<b>IMPORTE</b>",
                    ParagraphStyle(
                        "TableHeader",
                        parent=normal_style,
                        fontSize=8,
                        textColor=colors.white,
                        alignment=TA_RIGHT,
                    ),
                ),
            ]
        ]

        for idx, detalle in enumerate(venta.detalles, 1):
            desc = detalle.descripcion or f"Producto {detalle.producto_id}"
            # Truncar si es muy largo
            if len(desc) > 45:
                desc = desc[:42] + "..."

            items_data.append(
                [
                    Paragraph(
                        str(idx),
                        ParagraphStyle("Cell", parent=normal_style, fontSize=8),
                    ),
                    Paragraph(
                        desc, ParagraphStyle("Cell", parent=normal_style, fontSize=8)
                    ),
                    Paragraph(
                        f"{detalle.cantidad:.0f}",
                        ParagraphStyle(
                            "Cell", parent=normal_style, fontSize=8, alignment=TA_CENTER
                        ),
                    ),
                    Paragraph(
                        f"{detalle.precio_unitario:.2f}",
                        ParagraphStyle(
                            "Cell", parent=normal_style, fontSize=8, alignment=TA_RIGHT
                        ),
                    ),
                    Paragraph(
                        f"{detalle.total:.2f}",
                        ParagraphStyle(
                            "Cell", parent=normal_style, fontSize=8, alignment=TA_RIGHT
                        ),
                    ),
                ]
            )

        items_table = Table(
            items_data,
            colWidths=[0.8 * cm, 8.3 * cm, 1.2 * cm, 2 * cm, 2 * cm],
            repeatRows=1,
        )

        items_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2c5282")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("ALIGN", (0, 0), (0, -1), "CENTER"),
                    ("ALIGN", (1, 0), (1, -1), "LEFT"),
                    ("ALIGN", (2, 0), (2, -1), "CENTER"),
                    ("ALIGN", (3, 0), (-1, -1), "RIGHT"),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, 0), 8),
                    ("FONTSIZE", (0, 1), (-1, -1), 8),
                    ("BOTTOMPADDING", (0, 0), (-1, 0), 8),
                    ("TOPPADDING", (0, 0), (-1, 0), 8),
                    ("BOTTOMPADDING", (0, 1), (-1, -1), 5),
                    ("TOPPADDING", (0, 1), (-1, -1), 5),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                    ("LINEBELOW", (0, 0), (-1, 0), 1.5, colors.HexColor("#2c5282")),
                    (
                        "ROWBACKGROUNDS",
                        (0, 1),
                        (-1, -1),
                        [colors.white, colors.HexColor("#f7fafc")],
                    ),
                ]
            )
        )
        elements.append(items_table)
        elements.append(Spacer(1, 6))

        # 5. TOTALES - Tabla profesional alineada a la derecha
        totales_data = []

        if venta.subtotal_gravado > 0:
            totales_data.append(
                [
                    "",
                    Paragraph(
                        "Subtotal Gravado:",
                        ParagraphStyle(
                            "TotalesLabel",
                            parent=normal_style,
                            fontSize=9,
                            alignment=TA_RIGHT,
                        ),
                    ),
                    Paragraph(
                        f"S/ {venta.subtotal_gravado:.2f}",
                        ParagraphStyle(
                            "TotalesValue",
                            parent=normal_style,
                            fontSize=9,
                            alignment=TA_RIGHT,
                        ),
                    ),
                ]
            )
        if venta.igv_gravado > 0:
            totales_data.append(
                [
                    "",
                    Paragraph(
                        "IGV (18%):",
                        ParagraphStyle(
                            "TotalesLabel",
                            parent=normal_style,
                            fontSize=9,
                            alignment=TA_RIGHT,
                        ),
                    ),
                    Paragraph(
                        f"S/ {venta.igv_gravado:.2f}",
                        ParagraphStyle(
                            "TotalesValue",
                            parent=normal_style,
                            fontSize=9,
                            alignment=TA_RIGHT,
                        ),
                    ),
                ]
            )
        if venta.subtotal_exonerado > 0:
            totales_data.append(
                [
                    "",
                    Paragraph(
                        "Subtotal Exonerado:",
                        ParagraphStyle(
                            "TotalesLabel",
                            parent=normal_style,
                            fontSize=9,
                            alignment=TA_RIGHT,
                        ),
                    ),
                    Paragraph(
                        f"S/ {venta.subtotal_exonerado:.2f}",
                        ParagraphStyle(
                            "TotalesValue",
                            parent=normal_style,
                            fontSize=9,
                            alignment=TA_RIGHT,
                        ),
                    ),
                ]
            )
        if venta.subtotal_inafecto > 0:
            totales_data.append(
                [
                    "",
                    Paragraph(
                        "Subtotal Inafecto:",
                        ParagraphStyle(
                            "TotalesLabel",
                            parent=normal_style,
                            fontSize=9,
                            alignment=TA_RIGHT,
                        ),
                    ),
                    Paragraph(
                        f"S/ {venta.subtotal_inafecto:.2f}",
                        ParagraphStyle(
                            "TotalesValue",
                            parent=normal_style,
                            fontSize=9,
                            alignment=TA_RIGHT,
                        ),
                    ),
                ]
            )
        if venta.descuento_global > 0:
            totales_data.append(
                [
                    "",
                    Paragraph(
                        "Descuento:",
                        ParagraphStyle(
                            "TotalesLabel",
                            parent=normal_style,
                            fontSize=9,
                            alignment=TA_RIGHT,
                        ),
                    ),
                    Paragraph(
                        f"-S/ {venta.descuento_global:.2f}",
                        ParagraphStyle(
                            "TotalesValue",
                            parent=normal_style,
                            fontSize=9,
                            alignment=TA_RIGHT,
                        ),
                    ),
                ]
            )

        # Total final con mejor formato
        totales_data.append(
            [
                "",
                Paragraph(
                    f"<b>TOTAL A PAGAR ({venta.moneda}):</b>",
                    ParagraphStyle(
                        "TotalFinalLabel",
                        parent=normal_style,
                        fontSize=11,
                        alignment=TA_RIGHT,
                        textColor=colors.HexColor("#1a1a1a"),
                    ),
                ),
                Paragraph(
                    f"<b>S/ {venta.importe_total:.2f}</b>",
                    ParagraphStyle(
                        "TotalFinalValue",
                        parent=normal_style,
                        fontSize=12,
                        alignment=TA_RIGHT,
                        textColor=colors.HexColor("#2c5282"),
                    ),
                ),
            ]
        )

        if totales_data:
            totales_table = Table(
                totales_data,
                colWidths=[doc.width * 0.45, doc.width * 0.30, doc.width * 0.25],
            )
            totales_table.setStyle(
                TableStyle(
                    [
                        ("ALIGN", (0, 0), (0, -1), "LEFT"),
                        ("ALIGN", (1, 0), (1, -1), "RIGHT"),
                        ("ALIGN", (2, 0), (2, -1), "RIGHT"),
                        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                        ("FONTNAME", (1, -1), (-1, -1), "Helvetica-Bold"),
                        ("FONTSIZE", (0, 0), (-1, -1), 9),
                        (
                            "LINEABOVE",
                            (1, -1),
                            (-1, -1),
                            1.5,
                            colors.HexColor("#2c5282"),
                        ),
                        ("TOPPADDING", (0, -1), (-1, -1), 6),
                        ("BOTTOMPADDING", (0, -1), (-1, -1), 6),
                    ]
                )
            )
            elements.append(totales_table)

        elements.append(Spacer(1, 6))

        # 6. CÓDIGO QR Y DATOS DE VALIDACIÓN
        qr_text = self._generar_texto_qr(venta, empresa)
        qr_image = self._generar_qr(qr_text)

        # Tabla con QR y datos
        hash_display = (venta.hash_cpe or "PENDIENTE")[:25]
        qr_data = [
            [
                Image(qr_image, width=2.8 * cm, height=2.8 * cm),
                Paragraph(
                    f"<b>Representación impresa de la {tipo_comp_text}</b><br/><br/>"
                    f"<b>Hash:</b> {hash_display}...<br/>"
                    f"<b>Estado:</b> {venta.estado or 'GENERADO'}<br/><br/>"
                    f"<i>Para consultar el comprobante ingrese a:</i><br/>"
                    f"<i>www.sunat.gob.pe</i>",
                    ParagraphStyle(
                        "QRText", parent=normal_style, fontSize=8, leading=10
                    ),
                ),
            ]
        ]

        qr_table = Table(qr_data, colWidths=[3.2 * cm, doc.width - 3.5 * cm])
        qr_table.setStyle(
            TableStyle(
                [
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("ALIGN", (0, 0), (0, 0), "CENTER"),
                    ("ALIGN", (1, 0), (1, 0), "LEFT"),
                    ("LEFTPADDING", (1, 0), (1, 0), 10),
                ]
            )
        )
        elements.append(qr_table)

        # 7. FOOTER
        elements.append(Spacer(1, 4))
        elements.append(HRFlowable(width="100%", thickness=0.5, color=colors.grey))
        elements.append(Spacer(1, 4))
        elements.append(
            Paragraph(
                "Este documento es una representación impresa del comprobante electrónico generado en el Sistema de Emisión Electrónica SUNAT. "
                "Para verificar su validez, escanee el código QR o ingrese el hash en la web de SUNAT.",
                ParagraphStyle(
                    "Footer",
                    parent=normal_style,
                    fontSize=7,
                    alignment=TA_CENTER,
                    textColor=colors.grey,
                ),
            )
        )

        # Construir PDF
        doc.build(elements)

        pdf_bytes = buffer.getvalue()
        buffer.close()

        return pdf_bytes

    def _obtener_descripcion_tipo(self, tipo: str) -> str:
        """Obtiene descripción del tipo de comprobante."""
        tipos = {
            "01": "FACTURA ELECTRÓNICA",
            "03": "BOLETA DE VENTA ELECTRÓNICA",
            "07": "NOTA DE CRÉDITO ELECTRÓNICA",
            "08": "NOTA DE DÉBITO ELECTRÓNICA",
        }
        return tipos.get(tipo, f"COMPROBANTE ({tipo})")

    def _obtener_descripcion_documento(self, tipo: str) -> str:
        """Obtiene descripción del tipo de documento."""
        tipos = {
            "1": "DNI",
            "6": "RUC",
            "4": "CE",
            "7": "PASAPORTE",
        }
        return tipos.get(tipo, f"DOC({tipo})")

    def _generar_texto_qr(self, venta: "Venta", empresa: "Empresa") -> str:
        """Genera texto para el código QR."""
        hash_cpe = venta.hash_cpe or "NO_HASH"
        fecha_str = (
            venta.fecha_emision.strftime("%Y-%m-%d")
            if hasattr(venta.fecha_emision, "strftime")
            else str(venta.fecha_emision)
        )
        return f"{empresa.ruc}|{venta.tipo_comprobante}|{venta.serie}|{venta.numero}|{venta.importe_total:.2f}|{hash_cpe}|{fecha_str}"

    def _generar_qr(self, text: str) -> io.BytesIO:
        """Genera imagen QR en memoria."""
        import qrcode.image.pil
        from qrcode.constants import ERROR_CORRECT_H

        qr = qrcode.QRCode(
            version=3,
            error_correction=ERROR_CORRECT_H,
            box_size=6,
            border=2,
        )
        qr.add_data(text)
        qr.make(fit=True)

        img = qr.make_image(
            image_factory=qrcode.image.pil.PilImage,
            fill_color="black",
            back_color="white",
        )

        img_bytes = io.BytesIO()
        img.save(img_bytes)
        img_bytes.seek(0)

        return img_bytes

    def generar_preview(self, venta: "Venta") -> str:
        """
        Genera una vista previa del PDF en base64.

        Args:
            venta: Entidad Venta con datos del comprobante

        Returns:
            PDF en formato base64 para previsualización
        """
        import base64

        pdf_bytes = self.generar(venta, None, None)
        return base64.b64encode(pdf_bytes).decode("utf-8")
