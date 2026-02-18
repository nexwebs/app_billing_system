"""
Servicio para generación de reportes contables
Balance General, Estado de Resultados, etc.
"""

from datetime import date, datetime
from decimal import Decimal
from typing import Dict, List, Optional, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, text

from app.infrastructure.database.models import (
    AsientoContable,
    AsientoLinea,
    PlanCuenta,
    PeriodoContable,
    CuentaDefecto,
)


class ReportesContablesService:
    """Servicio para generar reportes contables"""

    @staticmethod
    async def generar_balance_general(
        db: AsyncSession,
        empresa_id,
        fecha_corte: date = None,
    ) -> Dict[str, Any]:
        """
        Genera el Balance General (Situación Financiera)

        Estructura:
        - ACTIVO: Cuentas que empiezan con 1 y 2
        - PASIVO: Cuentas que empiezan con 4
        - PATRIMONIO: Cuentas que empiezan con 5

        Returns:
            Dict con estructura del balance general
        """
        try:
            if fecha_corte is None:
                fecha_corte = datetime.now().date()

            # Obtener todas las cuentas transaccionales con saldos
            query = text("""
                SELECT 
                    pc.codigo,
                    pc.nombre,
                    pc.tipo_cuenta,
                    pc.naturaleza,
                    COALESCE(
                        SUM(CASE 
                            WHEN pc.naturaleza = 'D' THEN al.debe - al.haber
                            ELSE al.haber - al.debe 
                        END), 
                        0
                    ) as saldo
                FROM plan_cuentas pc
                LEFT JOIN asiento_lineas al ON al.cuenta_codigo = pc.codigo
                LEFT JOIN asientos_contables ac ON ac.id = al.asiento_id
                WHERE pc.empresa_id = :empresa_id
                    AND pc.activo = true
                    AND pc.es_transaccional = true
                    AND (ac.fecha_contable <= :fecha_corte OR ac.fecha_contable IS NULL)
                    AND (ac.estado = 'APROBADO' OR ac.estado IS NULL)
                GROUP BY pc.codigo, pc.nombre, pc.tipo_cuenta, pc.naturaleza
                ORDER BY pc.codigo
            """)

            result = await db.execute(
                query, {"empresa_id": str(empresa_id), "fecha_corte": fecha_corte}
            )
            cuentas = result.fetchall()

            # Estructurar el balance
            activo_corriente = []
            activo_no_corriente = []
            pasivo_corriente = []
            pasivo_no_corriente = []
            patrimonio = []

            total_activo = Decimal("0")
            total_pasivo = Decimal("0")
            total_patrimonio = Decimal("0")

            for cuenta in cuentas:
                codigo = cuenta.codigo
                nombre = cuenta.nombre
                saldo = Decimal(str(cuenta.saldo)) if cuenta.saldo else Decimal("0")

                if saldo == 0:
                    continue

                cuenta_data = {
                    "codigo": codigo,
                    "nombre": nombre,
                    "saldo": float(saldo),
                }

                # Clasificar según el código
                if codigo.startswith("1"):
                    # ACTIVO
                    if (
                        codigo.startswith("10")
                        or codigo.startswith("11")
                        or codigo.startswith("12")
                        or codigo.startswith("13")
                        or codigo.startswith("14")
                        or codigo.startswith("16")
                        or codigo.startswith("17")
                        or codigo.startswith("18")
                    ):
                        activo_corriente.append(cuenta_data)
                    else:
                        activo_no_corriente.append(cuenta_data)
                    total_activo += saldo

                elif codigo.startswith("2"):
                    # ACTIVO NO CORRIENTE (cuentas 2xxx)
                    activo_no_corriente.append(cuenta_data)
                    total_activo += saldo

                elif codigo.startswith("4"):
                    # PASIVO
                    if (
                        codigo.startswith("40")
                        or codigo.startswith("41")
                        or codigo.startswith("42")
                        or codigo.startswith("43")
                    ):
                        pasivo_corriente.append(cuenta_data)
                    else:
                        pasivo_no_corriente.append(cuenta_data)
                    total_pasivo += saldo

                elif codigo.startswith("5"):
                    # PATRIMONIO
                    patrimonio.append(cuenta_data)
                    total_patrimonio += saldo

            return {
                "success": True,
                "fecha_corte": fecha_corte.isoformat(),
                "moneda": "PEN",
                "activo": {
                    "corriente": {
                        "items": activo_corriente,
                        "total": float(total_activo),
                    },
                    "no_corriente": {
                        "items": activo_no_corriente,
                        "total": 0.0,  # Se calcula aparte si es necesario
                    },
                    "total": float(total_activo),
                },
                "pasivo": {
                    "corriente": {
                        "items": pasivo_corriente,
                        "total": float(total_pasivo),
                    },
                    "no_corriente": {"items": pasivo_no_corriente, "total": 0.0},
                    "total": float(total_pasivo),
                },
                "patrimonio": {"items": patrimonio, "total": float(total_patrimonio)},
                "total_pasivo_patrimonio": float(total_pasivo + total_patrimonio),
                "diferencia": float(total_activo - (total_pasivo + total_patrimonio)),
            }

        except Exception as e:
            print(f"[REPORTE] Error generando balance general: {e}")
            import traceback

            traceback.print_exc()
            return {"success": False, "error": str(e)}

    @staticmethod
    async def generar_libro_mayor(
        db: AsyncSession,
        empresa_id,
        cuenta_codigo: str,
        fecha_desde: date = None,
        fecha_hasta: date = None,
    ) -> Dict[str, Any]:
        """
        Genera el Libro Mayor (Mayor de una cuenta específica)
        """
        try:
            if fecha_hasta is None:
                fecha_hasta = datetime.now().date()
            if fecha_desde is None:
                fecha_desde = date(fecha_hasta.year, 1, 1)

            # Obtener movimientos de la cuenta
            query = (
                select(
                    AsientoLinea,
                    AsientoContable.fecha_contable,
                    AsientoContable.glosa,
                    AsientoContable.numero_asiento,
                )
                .join(AsientoContable, AsientoLinea.asiento_id == AsientoContable.id)
                .where(
                    and_(
                        AsientoLinea.cuenta_codigo == cuenta_codigo,
                        AsientoContable.empresa_id == empresa_id,
                        AsientoContable.fecha_contable >= fecha_desde,
                        AsientoContable.fecha_contable <= fecha_hasta,
                        AsientoContable.estado == "APROBADO",
                    )
                )
                .order_by(AsientoContable.fecha_contable)
            )

            result = await db.execute(query)
            movimientos = result.all()

            # Calcular saldo inicial
            saldo_inicial_query = (
                select(func.sum(AsientoLinea.debe), func.sum(AsientoLinea.haber))
                .join(AsientoContable, AsientoLinea.asiento_id == AsientoContable.id)
                .where(
                    and_(
                        AsientoLinea.cuenta_codigo == cuenta_codigo,
                        AsientoContable.empresa_id == empresa_id,
                        AsientoContable.fecha_contable < fecha_desde,
                        AsientoContable.estado == "APROBADO",
                    )
                )
            )

            saldo_result = await db.execute(saldo_inicial_query)
            total_debe, total_haber = saldo_result.fetchone()

            saldo_inicial = Decimal("0")
            if total_debe and total_haber:
                saldo_inicial = Decimal(str(total_debe)) - Decimal(str(total_haber))

            # Procesar movimientos
            items = []
            saldo = saldo_inicial

            for linea, fecha, glosa, numero in movimientos:
                debe = Decimal(str(linea.debe)) if linea.debe else Decimal("0")
                haber = Decimal(str(linea.haber)) if linea.haber else Decimal("0")
                saldo += debe - haber

                items.append(
                    {
                        "fecha": fecha.isoformat(),
                        "asiento": numero,
                        "glosa": glosa,
                        "debe": float(debe),
                        "haber": float(haber),
                        "saldo": float(saldo),
                    }
                )

            return {
                "success": True,
                "cuenta_codigo": cuenta_codigo,
                "cuenta_nombre": movimientos[0][0].cuenta_nombre if movimientos else "",
                "fecha_desde": fecha_desde.isoformat(),
                "fecha_hasta": fecha_hasta.isoformat(),
                "saldo_inicial": float(saldo_inicial),
                "movimientos": items,
                "saldo_final": float(saldo),
            }

        except Exception as e:
            print(f"[REPORTE] Error generando libro mayor: {e}")
            import traceback

            traceback.print_exc()
            return {"success": False, "error": str(e)}
