"""
Router para estadísticas del Dashboard
Consolida datos clave en un solo endpoint eficiente
"""

from datetime import date, datetime, timedelta
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_

from app.api.dependencies import get_db, get_current_user
from app.infrastructure.database.models import (
    Usuario,
    Venta,
    Cliente,
    Producto,
    Empresa,
    Rol,
    Sucursal,
    SerieComprobante,
    DetalleVenta,
    Caja,
    Compra,
)

router = APIRouter(tags=["Dashboard"])


@router.get("/estadisticas")
async def obtener_estadisticas_dashboard(
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Obtiene estadísticas consolidadas para el Dashboard

    Retorna:
    - Ventas totales, del mes y semana
    - Comprobantes por estado SUNAT
    - Clientes activos y nuevos
    - Productos activos, bajo stock, sin stock
    - Datos del sistema (empresas, usuarios, roles, etc.)
    """
    try:
        # Fechas de referencia
        hoy = date.today()
        inicio_mes = date(hoy.year, hoy.month, 1)
        inicio_semana = hoy - timedelta(days=hoy.weekday())

        empresa_id = current_user.empresa_id
        is_superadmin = current_user.rol_id == 1

        # ========== VENTAS Y COMPROBANTES ==========
        # Base query para ventas
        ventas_query = select(Venta)
        if not is_superadmin and empresa_id:
            ventas_query = ventas_query.where(Venta.empresa_id == empresa_id)

        result = await db.execute(ventas_query)
        ventas = result.scalars().all()

        # Calcular totales
        ventas_total = sum(float(v.importe_total or 0) for v in ventas)

        # Ventas del mes
        ventas_mes = sum(
            float(v.importe_total or 0)
            for v in ventas
            if v.fecha_emision and v.fecha_emision.date() >= inicio_mes
        )

        # Ventas de la semana
        ventas_semana = sum(
            float(v.importe_total or 0)
            for v in ventas
            if v.fecha_emision and v.fecha_emision.date() >= inicio_semana
        )

        # Contar comprobantes por estado SUNAT
        comprobantes_total = len(ventas)
        aceptados = sum(1 for v in ventas if v.estado_sunat == "ACEPTADO")
        rechazados = sum(1 for v in ventas if v.estado_sunat == "RECHAZADO")
        pendientes = sum(
            1 for v in ventas if v.estado_sunat in ["GENERADO", "PENDIENTE"]
        )
        anulados = sum(1 for v in ventas if v.estado == "ANULADO")

        tasa_exito = (
            (aceptados / comprobantes_total * 100) if comprobantes_total > 0 else 100
        )

        # Comprobantes recientes (últimos 10)
        comprobantes_recientes = sorted(
            ventas, key=lambda x: x.created_at or datetime.min, reverse=True
        )[:10]

        # ========== CLIENTES ==========
        clientes_query = select(Cliente)
        if not is_superadmin and empresa_id:
            clientes_query = clientes_query.where(Cliente.empresa_id == empresa_id)

        result = await db.execute(clientes_query)
        clientes = result.scalars().all()

        clientes_total = len(clientes)
        clientes_nuevos = sum(
            1 for c in clientes if c.created_at and c.created_at.date() >= inicio_mes
        )

        # ========== PRODUCTOS ==========
        productos_query = select(Producto)
        if not is_superadmin and empresa_id:
            productos_query = productos_query.where(Producto.empresa_id == empresa_id)

        result = await db.execute(productos_query)
        productos = result.scalars().all()

        productos_total = len(productos)
        productos_bajo_stock = sum(
            1
            for p in productos
            if hasattr(p, "stock_actual")
            and p.stock_actual is not None
            and 0 < p.stock_actual <= 10
            and not p.es_servicio
        )
        productos_sin_stock = sum(
            1
            for p in productos
            if hasattr(p, "stock_actual")
            and (p.stock_actual is None or p.stock_actual == 0)
            and not p.es_servicio
        )

        # ========== DATOS SISTEMA (SuperAdmin) ==========
        empresas_total = 0
        usuarios_total = 0
        roles_total = 0
        sucursales_total = 0
        series_total = 0

        if is_superadmin:
            # Contar empresas
            result = await db.execute(select(func.count(Empresa.id)))
            empresas_total = result.scalar() or 0

            # Contar usuarios
            result = await db.execute(select(func.count(Usuario.id)))
            usuarios_total = result.scalar() or 0

            # Contar roles
            result = await db.execute(select(func.count(Rol.id)))
            roles_total = result.scalar() or 0

            # Contar sucursales
            result = await db.execute(select(func.count(Sucursal.id)))
            sucursales_total = result.scalar() or 0

            # Contar series
            result = await db.execute(select(func.count(SerieComprobante.id)))
            series_total = result.scalar() or 0
        else:
            # Para usuarios normales, solo ver su empresa
            if empresa_id:
                result = await db.execute(
                    select(func.count(Usuario.id)).where(
                        Usuario.empresa_id == empresa_id
                    )
                )
                usuarios_total = result.scalar() or 0

                result = await db.execute(
                    select(func.count(Sucursal.id)).where(
                        Sucursal.empresa_id == empresa_id
                    )
                )
                sucursales_total = result.scalar() or 0

        # ========== CAJA ==========
        saldo_caja_total = 0
        cajas_abiertas = 0

        # Obtener cajas abiertas de la empresa
        caja_query = select(Caja).where(Caja.estado == "ABIERTA")
        if not is_superadmin and empresa_id:
            caja_query = caja_query.where(Caja.empresa_id == empresa_id)

        result = await db.execute(caja_query)
        cajas = result.scalars().all()

        if cajas:
            cajas_abiertas = len(cajas)
            saldo_caja_total = sum(float(c.saldo_actual or 0) for c in cajas)

        # ========== COMPRAS ==========
        compras_mes = 0

        # Obtener compras del mes
        compras_query = select(Compra).where(Compra.fecha_emision >= inicio_mes)
        if not is_superadmin and empresa_id:
            compras_query = compras_query.where(Compra.empresa_id == empresa_id)

        result = await db.execute(compras_query)
        compras = result.scalars().all()

        if compras:
            compras_mes = sum(float(c.importe_total or 0) for c in compras)

        # ========== ALERTAS ==========
        alertas = []
        if rechazados > 0:
            alertas.append(
                {
                    "tipo": "error",
                    "mensaje": f"{rechazados} comprobantes rechazados por SUNAT",
                    "accion": "Revisar",
                    "link": "/facturas",
                }
            )
        if pendientes > 0:
            alertas.append(
                {
                    "tipo": "warning",
                    "mensaje": f"{pendientes} comprobantes pendientes de envío a SUNAT",
                    "accion": "Enviar",
                    "link": "/facturas",
                }
            )
        if productos_bajo_stock > 0:
            alertas.append(
                {
                    "tipo": "warning",
                    "mensaje": f"{productos_bajo_stock} productos con stock bajo",
                    "accion": "Ver",
                    "link": "/productos",
                }
            )
        if productos_sin_stock > 0:
            alertas.append(
                {
                    "tipo": "error",
                    "mensaje": f"{productos_sin_stock} productos sin stock",
                    "accion": "Reponer",
                    "link": "/productos",
                }
            )

        return {
            "success": True,
            "data": {
                "facturacion": {
                    "ventas_totales": ventas_total,
                    "ventas_mes": ventas_mes,
                    "ventas_semana": ventas_semana,
                    "comprobantes_total": comprobantes_total,
                    "aceptados": aceptados,
                    "rechazados": rechazados,
                    "pendientes": pendientes,
                    "anulados": anulados,
                    "tasa_exito": round(tasa_exito, 1),
                    "comprobantes_recientes": [
                        {
                            "id": v.id,
                            "serie_numero": f"{v.serie}-{v.numero}",
                            "tipo_comprobante": v.tipo_comprobante,
                            "cliente": v.nombre_cliente,
                            "total": float(v.importe_total or 0),
                            "estado": v.estado,
                            "estado_sunat": v.estado_sunat,
                            "fecha_emision": v.fecha_emision.isoformat()
                            if v.fecha_emision
                            else None,
                            "created_at": v.created_at.isoformat()
                            if v.created_at
                            else None,
                        }
                        for v in comprobantes_recientes
                    ],
                },
                "clientes": {"total": clientes_total, "nuevos_mes": clientes_nuevos},
                "productos": {
                    "total": productos_total,
                    "bajo_stock": productos_bajo_stock,
                    "sin_stock": productos_sin_stock,
                },
                "sistema": {
                    "empresas": empresas_total,
                    "usuarios": usuarios_total,
                    "roles": roles_total,
                    "sucursales": sucursales_total,
                    "series": series_total,
                    "is_superadmin": is_superadmin,
                },
                "caja": {
                    "saldo_total": saldo_caja_total,
                    "cajas_abiertas": cajas_abiertas,
                },
                "compras": {
                    "compras_mes": compras_mes,
                },
                "alertas": alertas,
            },
        }

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error obteniendo estadísticas: {str(e)}",
        )


@router.get("/notificaciones")
async def obtener_notificaciones(
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Obtiene notificaciones pendientes para el usuario

    Retorna:
    - conteo: Número total de notificaciones
    - notificaciones: Lista de notificaciones con prioridad
    """
    try:
        empresa_id = current_user.empresa_id
        is_superadmin = current_user.rol_id == 1
        hoy = date.today()

        notificaciones = []
        conteo_total = 0

        # ========== COMPROBANTES RECHAZADOS (Prioridad Alta) ==========
        rechazados_query = select(Venta).where(Venta.estado_sunat == "RECHAZADO")
        if not is_superadmin and empresa_id:
            rechazados_query = rechazados_query.where(Venta.empresa_id == empresa_id)

        result = await db.execute(rechazados_query)
        rechazados = result.scalars().all()

        if rechazados:
            conteo_rechazados = len(rechazados)
            conteo_total += conteo_rechazados
            notificaciones.append(
                {
                    "id": "rechazados",
                    "tipo": "error",
                    "titulo": "Comprobantes rechazados",
                    "mensaje": f"{conteo_rechazados} comprobantes fueron rechazados por SUNAT",
                    "conteo": conteo_rechazados,
                    "link": "/facturas",
                    "icono": "XCircle",
                    "prioridad": 1,
                    "fecha": rechazados[0].updated_at.isoformat()
                    if rechazados[0].updated_at
                    else None,
                }
            )

        # ========== COMPROBANTES PENDIENTES ==========
        pendientes_query = select(Venta).where(
            Venta.estado_sunat.in_(["GENERADO", "PENDIENTE"])
        )
        if not is_superadmin and empresa_id:
            pendientes_query = pendientes_query.where(Venta.empresa_id == empresa_id)

        result = await db.execute(pendientes_query)
        pendientes = result.scalars().all()

        if pendientes:
            conteo_pendientes = len(pendientes)
            conteo_total += conteo_pendientes
            notificaciones.append(
                {
                    "id": "pendientes",
                    "tipo": "warning",
                    "titulo": "Pendientes de envío",
                    "mensaje": f"{conteo_pendientes} comprobantes por enviar a SUNAT",
                    "conteo": conteo_pendientes,
                    "link": "/facturas",
                    "icono": "Clock",
                    "prioridad": 2,
                    "fecha": pendientes[0].updated_at.isoformat()
                    if pendientes[0].updated_at
                    else None,
                }
            )

        # ========== PRODUCTOS SIN STOCK (Prioridad Alta) ==========
        productos_query = select(Producto).where(
            ((Producto.stock_actual == 0) | (Producto.stock_actual.is_(None)))
            & (Producto.es_servicio == False)
        )
        if not is_superadmin and empresa_id:
            productos_query = productos_query.where(Producto.empresa_id == empresa_id)

        result = await db.execute(productos_query)
        productos_sin_stock = result.scalars().all()

        if productos_sin_stock:
            conteo_sin_stock = len(productos_sin_stock)
            conteo_total += conteo_sin_stock
            notificaciones.append(
                {
                    "id": "sin_stock",
                    "tipo": "error",
                    "titulo": "Productos agotados",
                    "mensaje": f"{conteo_sin_stock} productos sin stock disponible",
                    "conteo": conteo_sin_stock,
                    "link": "/productos",
                    "icono": "Package",
                    "prioridad": 1,
                    "fecha": None,
                }
            )

        # ========== PRODUCTOS BAJO STOCK ==========
        bajo_stock_query = select(Producto).where(
            ((Producto.stock_actual > 0) & (Producto.stock_actual <= 10))
            & (Producto.es_servicio == False)
        )
        if not is_superadmin and empresa_id:
            bajo_stock_query = bajo_stock_query.where(Producto.empresa_id == empresa_id)

        result = await db.execute(bajo_stock_query)
        productos_bajo_stock = result.scalars().all()

        if productos_bajo_stock:
            conteo_bajo = len(productos_bajo_stock)
            conteo_total += conteo_bajo
            notificaciones.append(
                {
                    "id": "bajo_stock",
                    "tipo": "warning",
                    "titulo": "Stock bajo",
                    "mensaje": f"{conteo_bajo} productos con stock menor a 10 unidades",
                    "conteo": conteo_bajo,
                    "link": "/productos",
                    "icono": "AlertTriangle",
                    "prioridad": 3,
                    "fecha": None,
                }
            )

        # ========== CLIENTES NUEVOS (últimos 7 días) ==========
        if is_superadmin:
            siete_dias = hoy - timedelta(days=7)
            clientes_nuevos_query = select(Cliente).where(
                Cliente.created_at >= datetime.combine(siete_dias, datetime.min.time())
            )
            if empresa_id:
                clientes_nuevos_query = clientes_nuevos_query.where(
                    Cliente.empresa_id == empresa_id
                )

            result = await db.execute(clientes_nuevos_query)
            clientes_nuevos = result.scalars().all()

            if clientes_nuevos:
                conteo_nuevos = len(clientes_nuevos)
                conteo_total += conteo_nuevos
                notificaciones.append(
                    {
                        "id": "clientes_nuevos",
                        "tipo": "info",
                        "titulo": "Nuevos clientes",
                        "mensaje": f"{conteo_nuevos} clientes registrados esta semana",
                        "conteo": conteo_nuevos,
                        "link": "/stakeholders",
                        "icono": "Users",
                        "prioridad": 4,
                        "fecha": clientes_nuevos[0].created_at.isoformat()
                        if clientes_nuevos[0].created_at
                        else None,
                    }
                )

        # Ordenar por prioridad
        notificaciones.sort(key=lambda x: x["prioridad"])

        return {
            "success": True,
            "data": {"conteo": conteo_total, "notificaciones": notificaciones},
        }

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error obteniendo notificaciones: {str(e)}",
        )
