"""
Generador de XML UBL 2.1 para facturación electrónica SUNAT.
Implementa el estándar UBL 2.1 para comprobantes de pago.
"""

from datetime import datetime, timedelta
from decimal import Decimal
from typing import TYPE_CHECKING

from app.domain.services import GeneradorXMLService

if TYPE_CHECKING:
    from app.domain.entities.venta import Venta


class GeneradorXMLUBL(GeneradorXMLService):
    """
    Genera XML UBL 2.1 para comprobantes electrónicos.

    Soporta:
    - Facturas electrónicas (01)
    - Boletas de venta (03)
    - Notas de crédito (07)
    - Notas de débito (08)
    """

    def generar(self, venta: "Venta") -> str:
        """
        Genera el XML UBL 2.1 del comprobante.

        Args:
            venta: Entidad Venta con los datos del comprobante

        Returns:
            String con el XML generado
        """
        if venta.tipo_comprobante in ["01", "03"]:
            return self._generar_invoice(venta)
        elif venta.tipo_comprobante == "07":
            return self._generar_credit_note(venta)
        elif venta.tipo_comprobante == "08":
            return self._generar_debit_note(venta)
        else:
            raise ValueError(
                f"Tipo de comprobante no soportado: {venta.tipo_comprobante}"
            )

    def _generar_invoice(self, venta: "Venta") -> str:
        """Genera XML de Factura o Boleta (Invoice)."""
        fecha_emision = venta.fecha_emision.strftime("%Y-%m-%d")
        hora_emision = venta.hora_emision.strftime("%H:%M:%S")

        xml = f'''<?xml version="1.0" encoding="UTF-8"?>
<Invoice xmlns="urn:oasis:names:specification:ubl:schema:xsd:Invoice-2"
         xmlns:cac="urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2"
         xmlns:cbc="urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2"
         xmlns:ext="urn:oasis:names:specification:ubl:schema:xsd:CommonExtensionComponents-2">
    <cbc:UBLVersionID>2.1</cbc:UBLVersionID>
    <cbc:CustomizationID>2.0</cbc:CustomizationID>
    <cbc:ID>{venta.serie}-{venta.numero}</cbc:ID>
    <cbc:IssueDate>{fecha_emision}</cbc:IssueDate>
    <cbc:IssueTime>{hora_emision}</cbc:IssueTime>
    <cbc:InvoiceTypeCode listID="{venta.tipo_operacion or "0101"}">{venta.tipo_comprobante}</cbc:InvoiceTypeCode>
    <cbc:DocumentCurrencyCode>{venta.moneda}</cbc:DocumentCurrencyCode>
    
    {self._generar_firma_extension()}
    
    {self._generar_emisor()}
    
    {self._generar_receptor(venta)}
    
    {self._generar_payment_means(venta)}
    
    {self._generar_payment_terms(venta)}
    
    {self._generar_totales(venta)}
    
    {self._generar_items(venta)}
    
</Invoice>'''

        return xml

    def _generar_credit_note(self, venta: "Venta") -> str:
        """Genera XML de Nota de Crédito."""
        fecha_emision = venta.fecha_emision.strftime("%Y-%m-%d")
        hora_emision = venta.hora_emision.strftime("%H:%M:%S")

        xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<CreditNote xmlns="urn:oasis:names:specification:ubl:schema:xsd:CreditNote-2"
            xmlns:cac="urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2"
            xmlns:cbc="urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2">
    <cbc:UBLVersionID>2.1</cbc:UBLVersionID>
    <cbc:CustomizationID>2.0</cbc:CustomizationID>
    <cbc:ID>{venta.serie}-{venta.numero}</cbc:ID>
    <cbc:IssueDate>{fecha_emision}</cbc:IssueDate>
    <cbc:IssueTime>{hora_emision}</cbc:IssueTime>
    <cbc:DocumentCurrencyCode>{venta.moneda}</cbc:DocumentCurrencyCode>
    
    {self._generar_emisor()}
    
    {self._generar_receptor(venta)}
    
    {self._generar_payment_means(venta)}
    
    {self._generar_payment_terms(venta)}
    
    {self._generar_totales_nota(venta)}
    
    {self._generar_items_nota(venta)}
    
</CreditNote>"""

        return xml

    def _generar_debit_note(self, venta: "Venta") -> str:
        """Genera XML de Nota de Débito."""
        # Similar a Nota de Crédito pero con DebitNote
        return (
            self._generar_credit_note(venta)
            .replace("CreditNote", "DebitNote")
            .replace(
                "urn:oasis:names:specification:ubl:schema:xsd:CreditNote-2",
                "urn:oasis:names:specification:ubl:schema:xsd:DebitNote-2",
            )
        )

    def _generar_firma_extension(self) -> str:
        """Genera la extensión para firma digital."""
        return """<ext:UBLExtensions>
        <ext:UBLExtension>
            <ext:ExtensionContent>
                <ds:Signature xmlns:ds="http://www.w3.org/2000/09/xmldsig#">
                    <ds:SignedInfo>
                        <ds:CanonicalizationMethod Algorithm="http://www.w3.org/TR/2001/REC-xml-c14n-20010315"/>
                        <ds:SignatureMethod Algorithm="http://www.w3.org/2000/09/xmldsig#rsa-sha1"/>
                        <ds:Reference URI="">
                            <ds:Transforms>
                                <ds:Transform Algorithm="http://www.w3.org/2000/09/xmldsig#enveloped-signature"/>
                            </ds:Transforms>
                            <ds:DigestMethod Algorithm="http://www.w3.org/2000/09/xmldsig#sha1"/>
                            <ds:DigestValue></ds:DigestValue>
                        </ds:Reference>
                    </ds:SignedInfo>
                    <ds:SignatureValue></ds:SignatureValue>
                    <ds:KeyInfo>
                        <ds:X509Data>
                            <ds:X509Certificate></ds:X509Certificate>
                        </ds:X509Data>
                    </ds:KeyInfo>
                </ds:Signature>
            </ext:ExtensionContent>
        </ext:UBLExtension>
    </ext:UBLExtensions>"""

    def _generar_emisor(self) -> str:
        """Genera datos del emisor (empresa)."""
        # En producción, estos datos vendrían de la configuración
        return """<cac:AccountingSupplierParty>
        <cac:Party>
            <cac:PartyIdentification>
                <cbc:ID schemeID="6">20123456789</cbc:ID>
            </cac:PartyIdentification>
            <cac:PartyLegalEntity>
                <cbc:RegistrationName>EMPRESA EMISORA SAC</cbc:RegistrationName>
            </cac:PartyLegalEntity>
        </cac:Party>
    </cac:AccountingSupplierParty>"""

    def _generar_receptor(self, venta: "Venta") -> str:
        """Genera datos del receptor (cliente)."""
        return f'''<cac:AccountingCustomerParty>
        <cac:Party>
            <cac:PartyIdentification>
                <cbc:ID schemeID="{venta.tipo_documento_cliente}">{venta.numero_documento_cliente}</cbc:ID>
            </cac:PartyIdentification>
            <cac:PartyLegalEntity>
                <cbc:RegistrationName>{self._escape_xml(venta.nombre_cliente)}</cbc:RegistrationName>
            </cac:PartyLegalEntity>
        </cac:Party>
    </cac:AccountingCustomerParty>'''

    def _generar_totales(self, venta: "Venta") -> str:
        """Genera los totales del comprobante."""
        return f'''<cac:TaxTotal>
        <cbc:TaxAmount currencyID="{venta.moneda}">{venta.igv_gravado:.2f}</cbc:TaxAmount>
        <cac:TaxSubtotal>
            <cbc:TaxableAmount currencyID="{venta.moneda}">{venta.subtotal_gravado:.2f}</cbc:TaxableAmount>
            <cbc:TaxAmount currencyID="{venta.moneda}">{venta.igv_gravado:.2f}</cbc:TaxAmount>
            <cac:TaxCategory>
                <cbc:ID schemeID="UN/ECE 5305" schemeName="Tax Category Identifier">S</cbc:ID>
                <cbc:Percent>18.00</cbc:Percent>
                <cac:TaxScheme>
                    <cbc:ID schemeID="UN/ECE 5153" schemeAgencyName="United Nations Economic Commission for Europe">1000</cbc:ID>
                    <cbc:Name>IGV</cbc:Name>
                    <cbc:TaxTypeCode>VAT</cbc:TaxTypeCode>
                </cac:TaxScheme>
            </cac:TaxCategory>
        </cac:TaxSubtotal>
    </cac:TaxTotal>
    <cac:LegalMonetaryTotal>
        <cbc:LineExtensionAmount currencyID="{venta.moneda}">{venta.subtotal_gravado:.2f}</cbc:LineExtensionAmount>
        <cbc:TaxInclusiveAmount currencyID="{venta.moneda}">{venta.importe_total:.2f}</cbc:TaxInclusiveAmount>
        <cbc:PayableAmount currencyID="{venta.moneda}">{venta.importe_total:.2f}</cbc:PayableAmount>
    </cac:LegalMonetaryTotal>'''

    def _generar_items(self, venta: "Venta") -> str:
        """Genera los ítems del comprobante."""
        items_xml = []

        for idx, item in enumerate(venta.detalles, start=1):
            item_xml = f'''<cac:InvoiceLine>
        <cbc:ID>{idx}</cbc:ID>
        <cbc:InvoicedQuantity unitCode="NIU">{item.cantidad:.4f}</cbc:InvoicedQuantity>
        <cbc:LineExtensionAmount currencyID="{venta.moneda}">{item.subtotal:.2f}</cbc:LineExtensionAmount>
        <cac:PricingReference>
            <cac:AlternativeConditionPrice>
                <cbc:PriceAmount currencyID="{venta.moneda}">{item.precio_unitario:.6f}</cbc:PriceAmount>
                <cbc:PriceTypeCode>01</cbc:PriceTypeCode>
            </cac:AlternativeConditionPrice>
        </cac:PricingReference>
        <cac:TaxTotal>
            <cbc:TaxAmount currencyID="{venta.moneda}">{item.igv:.2f}</cbc:TaxAmount>
            <cac:TaxSubtotal>
                <cbc:TaxableAmount currencyID="{venta.moneda}">{item.subtotal:.2f}</cbc:TaxableAmount>
                <cbc:TaxAmount currencyID="{venta.moneda}">{item.igv:.2f}</cbc:TaxAmount>
                <cac:TaxCategory>
                    <cbc:ID schemeID="UN/ECE 5305">S</cbc:ID>
                    <cbc:Percent>{item.porcentaje_igv:.2f}</cbc:Percent>
                    <cbc:TaxExemptionReasonCode>{item.codigo_afectacion_igv}</cbc:TaxExemptionReasonCode>
                    <cac:TaxScheme>
                        <cbc:ID>1000</cbc:ID>
                        <cbc:Name>IGV</cbc:Name>
                        <cbc:TaxTypeCode>VAT</cbc:TaxTypeCode>
                    </cac:TaxScheme>
                </cac:TaxCategory>
            </cac:TaxSubtotal>
        </cac:TaxTotal>
        <cac:Item>
            <cbc:Description>{self._escape_xml(item.descripcion or "Producto/Servicio")}</cbc:Description>
        </cac:Item>
        <cac:Price>
            <cbc:PriceAmount currencyID="{venta.moneda}">{item.valor_unitario:.6f}</cbc:PriceAmount>
        </cac:Price>
    </cac:InvoiceLine>'''
            items_xml.append(item_xml)

        return "\n".join(items_xml)

    def _generar_totales_nota(self, venta: "Venta") -> str:
        """Genera totales para notas de crédito/débito."""
        return self._generar_totales(venta).replace(
            "LegalMonetaryTotal", "RequestedMonetaryTotal"
        )

    def _generar_items_nota(self, venta: "Venta") -> str:
        """Genera ítems para notas de crédito/débito."""
        items = self._generar_items(venta)
        return items.replace("InvoiceLine", "CreditNoteLine").replace(
            "InvoicedQuantity", "CreditedQuantity"
        )

    def _generar_payment_means(self, venta: "Venta") -> str:
        """Genera PaymentMeans según forma de pago SUNAT.

        Catálogo SUNAT 59: 01=Contado, 02=Tarjeta, 03=Depósito,
        04=Crédito, 05=Transferencia, 06=Yape/Plin, etc.
        """
        if venta.tipo_pago.upper() == "CREDITO":
            codigo_pago = "04"
        else:
            codigo_pago = venta.forma_pago if venta.forma_pago else "01"

        descripciones = {
            "01": "Efectivo",
            "02": "Tarjeta de crédito/débito",
            "03": "Depósito en cuenta",
            "04": "Crédito",
            "05": "Transferencia",
            "06": "Yape/Plin",
            "07": "Letra",
            "08": "Otros",
        }
        desc_pago = descripciones.get(codigo_pago, "Efectivo")

        return f"""<cac:PaymentMeans>
        <cbc:PaymentMeansCode>{codigo_pago}</cbc:PaymentMeansCode>
        <cbc:PaymentMeansName>{desc_pago}</cbc:PaymentMeansName>
    </cac:PaymentMeans>"""

    def _generar_payment_terms(self, venta: "Venta") -> str:
        """Genera PaymentTerms para crédito según SUNAT.

        Solo se incluye si tipo_pago es CREDITO.
        """
        if venta.tipo_pago.upper() != "CREDITO":
            return ""

        # Determinar fecha de vencimiento
        if venta.fecha_vencimiento:
            fecha_vencimiento = venta.fecha_vencimiento
        else:
            # Intentar extraer días de crédito de condiciones_pago
            dias_credito = 30  # por defecto
            if venta.condiciones_pago:
                import re

                match = re.search(
                    r"(\d+)\s*d[ií]as", venta.condiciones_pago, re.IGNORECASE
                )
                if match:
                    dias_credito = int(match.group(1))

            fecha_vencimiento = venta.fecha_emision + timedelta(days=dias_credito)

        fecha_vencimiento_str = fecha_vencimiento.strftime("%Y-%m-%d")

        # Calcular días de crédito
        dias_credito = (fecha_vencimiento - venta.fecha_emision).days

        return f'''<cac:PaymentTerms>
        <cbc:ID>FormaPago</cbc:ID>
        <cbc:PaymentMeansID>Credito</cbc:PaymentMeansID>
        <cbc:Amount currencyID="{venta.moneda}">{venta.importe_total:.2f}</cbc:Amount>
        <cbc:PaymentDueDate>{fecha_vencimiento_str}</cbc:PaymentDueDate>
        <cbc:SettlementPeriod>
            <cbc:DurationMeasure unitCode="DAY">{dias_credito}</cbc:DurationMeasure>
        </cbc:SettlementPeriod>
    </cac:PaymentTerms>'''

    def _escape_xml(self, text: str) -> str:
        """Escapa caracteres especiales de XML."""
        if not text:
            return ""
        return (
            text.replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
            .replace('"', "&quot;")
            .replace("'", "&apos;")
        )
