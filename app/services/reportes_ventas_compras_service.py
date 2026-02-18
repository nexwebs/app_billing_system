"""
Servicio para reportes de ventas y compras
"""

from datetime import date, datetime
from typing import Dict, List, Optional, Any
from decimal import Decimal
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, text
from uuid import UUID


class ReportesVentasComprasService:
    """Servicio para generar reportes de ventas y compras"""

    @staticmethod
    async def reporte_ventas(
        db: AsyncSession,
        empresa_id: UUID,
        fecha_desde: Optional[date] = None,
        fecha_hasta: Optional[date] = None,
        sucursal_id: Optional[int] = None,
        caja_id: Optional[int] = None,
        page: int = 1,
        limit: int = 100,
    ) -> Dict[str, Any]:
        """
        Genera reporte detallado de ventas con información de productos y cajas
        """
        try:
            # Construir query base
            query_str = """
                SELECT 
                    v.id as venta_id,
                    v.sucursal_id,
                    v.serie,
                    v.numero,
                    CAST(v.fecha_emision as DATE) as fecha,
                    v.cliente_id,
                    v.numero_documento_cliente,
                    v.nombre_cliente,
                    v.email_cliente,
                    v.telefono_cliente,
                    v.caja_id,
                    c.nombre as caja_nombre,
                    c.total_ingresos as caja_total_ingresos,
                    c.estado as caja_estado,
                    vdll.codigo_producto,
                    vdll.descripcion as descripcion_producto,
                    vdll.cantidad,
                    vdll.precio_unitario,
                    v.subtotal_gravado,
                    v.igv_gravado,
                    v.importe_total,
                    v.forma_pago,
                    v.estado,
                    v.created_at
                FROM ventas v
                LEFT JOIN detalle_ventas vdll ON vdll.venta_id = v.id
                LEFT JOIN cajas c ON c.id = v.caja_id
                WHERE v.empresa_id = :empresa_id
            """

            params = {"empresa_id": str(empresa_id)}

            # Filtros opcionales
            if fecha_desde:
                query_str += " AND CAST(v.fecha_emision as DATE) >= :fecha_desde"
                params["fecha_desde"] = fecha_desde

            if fecha_hasta:
                query_str += " AND CAST(v.fecha_emision as DATE) <= :fecha_hasta"
                params["fecha_hasta"] = fecha_hasta

            if sucursal_id:
                query_str += " AND v.sucursal_id = :sucursal_id"
                params["sucursal_id"] = sucursal_id

            if caja_id:
                query_str += " AND v.caja_id = :caja_id"
                params["caja_id"] = caja_id

            # Ordenamiento
            query_str += " ORDER BY v.fecha_emision ASC"

            # Paginación
            query_str += " LIMIT :limit OFFSET :offset"
            params["limit"] = limit
            params["offset"] = (page - 1) * limit

            # Ejecutar query
            result = await db.execute(text(query_str), params)
            rows = result.fetchall()

            # Contar total
            count_query = """
                SELECT COUNT(*) 
                FROM ventas v
                WHERE v.empresa_id = :empresa_id
            """
            count_params = {"empresa_id": str(empresa_id)}

            if fecha_desde:
                count_query += " AND CAST(v.fecha_emision as DATE) >= :fecha_desde"
                count_params["fecha_desde"] = fecha_desde
            if fecha_hasta:
                count_query += " AND CAST(v.fecha_emision as DATE) <= :fecha_hasta"
                count_params["fecha_hasta"] = fecha_hasta
            if sucursal_id:
                count_query += " AND v.sucursal_id = :sucursal_id"
                count_params["sucursal_id"] = sucursal_id
            if caja_id:
                count_query += " AND v.caja_id = :caja_id"
                count_params["caja_id"] = caja_id

            count_result = await db.execute(text(count_query), count_params)
            total = count_result.scalar()

            # Calcular totales
            totales_query = """
                SELECT 
                    COALESCE(SUM(v.subtotal_gravado), 0) as total_subtotal,
                    COALESCE(SUM(v.igv_gravado), 0) as total_igv,
                    COALESCE(SUM(v.importe_total), 0) as total_importe
                FROM ventas v
                WHERE v.empresa_id = :empresa_id
            """
            totales_params = {"empresa_id": str(empresa_id)}

            if fecha_desde:
                totales_query += " AND CAST(v.fecha_emision as DATE) >= :fecha_desde"
                totales_params["fecha_desde"] = fecha_desde
            if fecha_hasta:
                totales_query += " AND CAST(v.fecha_emision as DATE) <= :fecha_hasta"
                totales_params["fecha_hasta"] = fecha_hasta
            if sucursal_id:
                totales_query += " AND v.sucursal_id = :sucursal_id"
                totales_params["sucursal_id"] = sucursal_id
            if caja_id:
                totales_query += " AND v.caja_id = :caja_id"
                totales_params["caja_id"] = caja_id

            totales_result = await db.execute(text(totales_query), totales_params)
            totales_row = totales_result.fetchone()

            # Formatear resultados
            items = []
            for row in rows:
                items.append(
                    {
                        "venta_id": row.venta_id,
                        "sucursal_id": row.sucursal_id,
                        "serie": row.serie,
                        "numero": row.numero,
                        "fecha": row.fecha.isoformat() if row.fecha else None,
                        "cliente": {
                            "id": row.cliente_id,
                            "numero_documento": row.numero_documento_cliente,
                            "nombre": row.nombre_cliente,
                            "email": row.email_cliente,
                            "telefono": row.telefono_cliente,
                        },
                        "caja": {
                            "id": row.caja_id,
                            "nombre": row.caja_nombre,
                            "total_ingresos": float(row.caja_total_ingresos)
                            if row.caja_total_ingresos
                            else 0,
                            "estado": row.caja_estado,
                        },
                        "producto": {
                            "codigo": row.codigo_producto,
                            "descripcion": row.descripcion_producto,
                            "cantidad": float(row.cantidad) if row.cantidad else 0,
                            "precio_unitario": float(row.precio_unitario)
                            if row.precio_unitario
                            else 0,
                        },
                        "montos": {
                            "subtotal_gravado": float(row.subtotal_gravado)
                            if row.subtotal_gravado
                            else 0,
                            "igv_gravado": float(row.igv_gravado)
                            if row.igv_gravado
                            else 0,
                            "importe_total": float(row.importe_total)
                            if row.importe_total
                            else 0,
                        },
                        "forma_pago": row.forma_pago,
                        "estado": row.estado,
                        "created_at": row.created_at.isoformat()
                        if row.created_at
                        else None,
                    }
                )

            return {
                "success": True,
                "data": items,
                "pagination": {
                    "page": page,
                    "limit": limit,
                    "total": total,
                    "pages": (total // limit) + (1 if total % limit > 0 else 0),
                },
                "totales": {
                    "subtotal_gravado": float(totales_row.total_subtotal)
                    if totales_row
                    else 0,
                    "igv_gravado": float(totales_row.total_igv) if totales_row else 0,
                    "importe_total": float(totales_row.total_importe)
                    if totales_row
                    else 0,
                },
            }

        except Exception as e:
            print(f"[ERROR] Error generando reporte de ventas: {e}")
            import traceback

            traceback.print_exc()
            return {"success": False, "error": str(e)}

    @staticmethod
    async def reporte_compras(
        db: AsyncSession,
        empresa_id: UUID,
        fecha_desde: Optional[date] = None,
        fecha_hasta: Optional[date] = None,
        sucursal_id: Optional[int] = None,
        caja_id: Optional[int] = None,
        page: int = 1,
        limit: int = 100,
    ) -> Dict[str, Any]:
        """
        Genera reporte detallado de compras con información de productos, proveedores y cajas
        """
        try:
            # Construir query base
            query_str = """
                SELECT 
                    cc.id as compra_id,
                    cc.sucursal_id,
                    cc.serie,
                    cc.numero,
                    CAST(cc.fecha_emision as DATE) as fecha,
                    p.id as proveedor_id,
                    p.numero_documento as proveedor_documento,
                    p.razon_social as proveedor_razon_social,
                    p.email as proveedor_email,
                    p.telefono as proveedor_telefono,
                    cc.caja_id,
                    c.nombre as caja_nombre,
                    c.total_egresos as caja_total_egresos,
                    c.estado as caja_estado,
                    cdll.codigo_producto,
                    cdll.descripcion as descripcion_producto,
                    cdll.cantidad,
                    cdll.precio_unitario,
                    cc.total_gravado,
                    cc.total_igv,
                    cc.importe_total,
                    cc.forma_pago,
                    cc.estado,
                    cc.created_at
                FROM compras cc
                LEFT JOIN detalle_compras cdll ON cdll.compra_id = cc.id
                LEFT JOIN proveedores p ON p.id = cc.proveedor_id
                LEFT JOIN cajas c ON c.id = cc.caja_id
                WHERE cc.empresa_id = :empresa_id
            """

            params = {"empresa_id": str(empresa_id)}

            # Filtros opcionales
            if fecha_desde:
                query_str += " AND CAST(cc.fecha_emision as DATE) >= :fecha_desde"
                params["fecha_desde"] = fecha_desde

            if fecha_hasta:
                query_str += " AND CAST(cc.fecha_emision as DATE) <= :fecha_hasta"
                params["fecha_hasta"] = fecha_hasta

            if sucursal_id:
                query_str += " AND cc.sucursal_id = :sucursal_id"
                params["sucursal_id"] = sucursal_id

            if caja_id:
                query_str += " AND cc.caja_id = :caja_id"
                params["caja_id"] = caja_id

            # Ordenamiento
            query_str += " ORDER BY cc.fecha_emision ASC"

            # Paginación
            query_str += " LIMIT :limit OFFSET :offset"
            params["limit"] = limit
            params["offset"] = (page - 1) * limit

            # Ejecutar query
            result = await db.execute(text(query_str), params)
            rows = result.fetchall()

            # Contar total
            count_query = """
                SELECT COUNT(*) 
                FROM compras cc
                WHERE cc.empresa_id = :empresa_id
            """
            count_params = {"empresa_id": str(empresa_id)}

            if fecha_desde:
                count_query += " AND CAST(cc.fecha_emision as DATE) >= :fecha_desde"
                count_params["fecha_desde"] = fecha_desde
            if fecha_hasta:
                count_query += " AND CAST(cc.fecha_emision as DATE) <= :fecha_hasta"
                count_params["fecha_hasta"] = fecha_hasta
            if sucursal_id:
                count_query += " AND cc.sucursal_id = :sucursal_id"
                count_params["sucursal_id"] = sucursal_id
            if caja_id:
                count_query += " AND cc.caja_id = :caja_id"
                count_params["caja_id"] = caja_id

            count_result = await db.execute(text(count_query), count_params)
            total = count_result.scalar()

            # Calcular totales
            totales_query = """
                SELECT 
                    COALESCE(SUM(cc.total_gravado), 0) as total_gravado,
                    COALESCE(SUM(cc.total_igv), 0) as total_igv,
                    COALESCE(SUM(cc.importe_total), 0) as total_importe
                FROM compras cc
                WHERE cc.empresa_id = :empresa_id
            """
            totales_params = {"empresa_id": str(empresa_id)}

            if fecha_desde:
                totales_query += " AND CAST(cc.fecha_emision as DATE) >= :fecha_desde"
                totales_params["fecha_desde"] = fecha_desde
            if fecha_hasta:
                totales_query += " AND CAST(cc.fecha_emision as DATE) <= :fecha_hasta"
                totales_params["fecha_hasta"] = fecha_hasta
            if sucursal_id:
                totales_query += " AND cc.sucursal_id = :sucursal_id"
                totales_params["sucursal_id"] = sucursal_id
            if caja_id:
                totales_query += " AND cc.caja_id = :caja_id"
                totales_params["caja_id"] = caja_id

            totales_result = await db.execute(text(totales_query), totales_params)
            totales_row = totales_result.fetchone()

            # Formatear resultados
            items = []
            for row in rows:
                items.append(
                    {
                        "compra_id": row.compra_id,
                        "sucursal_id": row.sucursal_id,
                        "serie": row.serie,
                        "numero": row.numero,
                        "fecha": row.fecha.isoformat() if row.fecha else None,
                        "proveedor": {
                            "id": row.proveedor_id,
                            "numero_documento": row.proveedor_documento,
                            "razon_social": row.proveedor_razon_social,
                            "email": row.proveedor_email,
                            "telefono": row.proveedor_telefono,
                        },
                        "caja": {
                            "id": row.caja_id,
                            "nombre": row.caja_nombre,
                            "total_egresos": float(row.caja_total_egresos)
                            if row.caja_total_egresos
                            else 0,
                            "estado": row.caja_estado,
                        },
                        "producto": {
                            "codigo": row.codigo_producto,
                            "descripcion": row.descripcion_producto,
                            "cantidad": float(row.cantidad) if row.cantidad else 0,
                            "precio_unitario": float(row.precio_unitario)
                            if row.precio_unitario
                            else 0,
                        },
                        "montos": {
                            "total_gravado": float(row.total_gravado)
                            if row.total_gravado
                            else 0,
                            "total_igv": float(row.total_igv) if row.total_igv else 0,
                            "importe_total": float(row.importe_total)
                            if row.importe_total
                            else 0,
                        },
                        "forma_pago": row.forma_pago,
                        "estado": row.estado,
                        "created_at": row.created_at.isoformat()
                        if row.created_at
                        else None,
                    }
                )

            return {
                "success": True,
                "data": items,
                "pagination": {
                    "page": page,
                    "limit": limit,
                    "total": total,
                    "pages": (total // limit) + (1 if total % limit > 0 else 0),
                },
                "totales": {
                    "total_gravado": float(totales_row.total_gravado)
                    if totales_row
                    else 0,
                    "total_igv": float(totales_row.total_igv) if totales_row else 0,
                    "importe_total": float(totales_row.total_importe)
                    if totales_row
                    else 0,
                },
            }

        except Exception as e:
            print(f"[ERROR] Error generando reporte de compras: {e}")
            import traceback

            traceback.print_exc()
            return {"success": False, "error": str(e)}
