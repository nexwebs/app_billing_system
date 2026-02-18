"""
Endpoints para gestión de Comprobantes Electrónicos (RESTful)
Reemplaza el módulo de facturación con diseño RESTful según prompt.txt
"""

from fastapi import APIRouter, Depends, HTTPException, status, Query, Body
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List, Optional
from datetime import datetime

from app.api.dependencies import get_db, get_current_user
from app.application.use_cases.emitir_comprobante import (
    EmitirComprobanteUseCase,
    EmitirComprobanteRequest,
    ItemComprobanteRequest,
)
from app.application.use_cases.enviar_comprobante_sunat import (
    EnviarComprobanteSunatUseCase,
    EnviarSunatResult,
)
from app.infrastructure.database.models import Usuario, Venta
from app.repositories import venta_repository
from app.infrastructure.database.models import (
    Credito,
    CuotaCredito,
    PagoCredito,
    MedioPago,
    Caja,
    MovimientoCaja,
)
from sqlalchemy import select, func
from datetime import date, datetime, timedelta
from decimal import Decimal
from app.infrastructure.services import (
    get_generador_xml,
    get_firmador_digital,
    get_generador_pdf,
)
from app.services.asiento_contable_service import AsientoContableService


router = APIRouter(tags=["Comprobantes Electrónicos"])


@router.get("", response_model=dict)
async def listar_comprobantes(
    empresa_id: Optional[str] = Query(
        None, description="ID de la empresa (UUID) o RUC"
    ),
    estado: Optional[str] = Query(None, description="Estado del comprobante"),
    tipo_comprobante: Optional[str] = Query(
        None, description="Tipo de comprobante (01=Factura, 03=Boleta)"
    ),
    cliente_ruc: Optional[str] = Query(
        None, description="RUC del cliente (11 dígitos) para filtrar ventas"
    ),
    fecha_desde: Optional[str] = Query(None, description="Fecha desde (YYYY-MM-DD)"),
    fecha_hasta: Optional[str] = Query(None, description="Fecha hasta (YYYY-MM-DD)"),
    page: int = Query(1, ge=1, description="Número de página"),
    limit: int = Query(20, ge=1, le=100, description="Límite por página"),
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Lista los comprobantes de la empresa con filtros y paginación.

    Parámetros:
    - empresa_id: UUID de la empresa o RUC (11 dígitos). Si no se proporciona, usa la empresa del usuario.
    - estado: Estado del comprobante (REGISTRADO, ENVIADO, ACEPTADO, etc.)
    - tipo_comprobante: Tipo de comprobante (01=Factura, 03=Boleta)
    - cliente_ruc: RUC del cliente (11 dígitos) para filtrar ventas de ese cliente
    - fecha_desde: Fecha desde (YYYY-MM-DD)
    - fecha_hasta: Fecha hasta (YYYY-MM-DD)
    - page: Número de página (default: 1)
    - limit: Límite por página (default: 20, max: 100)
    """
    cliente_id = None

    # Si cliente_ruc está presente, buscar el ID del cliente
    if cliente_ruc:
        from app.infrastructure.database.models import Cliente

        result = await db.execute(
            select(Cliente).where(Cliente.numero_documento == cliente_ruc)
        )
        cliente = result.scalar_one_or_none()
        if cliente:
            cliente_id = cliente.id
            print(
                f"[DEBUG] Cliente encontrado: ID={cliente_id}, empresa_id={cliente.empresa_id}"
            )
            # Usar la empresa del cliente si no se especificó empresa_id
            if not empresa_id:
                empresa_id = str(cliente.empresa_id)
        else:
            print(f"[DEBUG] Cliente con RUC {cliente_ruc} no encontrado")

    # Si no se proporciona empresa_id, usar la del usuario actual
    if not empresa_id:
        empresa_id = str(current_user.empresa_id)
    elif len(empresa_id) == 11 and empresa_id.isdigit():
        # Si empresa_id parece ser un RUC (11 dígitos numéricos), buscar el UUID
        from app.infrastructure.database.models import Empresa

        result = await db.execute(select(Empresa).where(Empresa.ruc == empresa_id))
        empresa = result.scalar_one_or_none()
        if empresa:
            empresa_id = str(empresa.id)
        else:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Empresa con RUC {empresa_id} no encontrada",
            )

    # Calcular offset para paginación
    offset = (page - 1) * limit

    # Obtener ventas de la empresa con filtros
    ventas = await venta_repository.get_by_empresa(
        db,
        empresa_id=empresa_id,
        skip=offset,
        limit=limit,
        estado=estado,
        tipo_comprobante=tipo_comprobante,
        cliente_id=cliente_id,
        fecha_desde=fecha_desde,
        fecha_hasta=fecha_hasta,
    )

    # Contar total para paginación
    total = await venta_repository.count_by_empresa(
        db,
        empresa_id=empresa_id,
        estado=estado,
        tipo_comprobante=tipo_comprobante,
        cliente_id=cliente_id,
        fecha_desde=fecha_desde,
        fecha_hasta=fecha_hasta,
    )

    return {
        "success": True,
        "data": [
            {
                "id": v.id,
                "tipo_comprobante": v.tipo_comprobante,
                "serie": v.serie,
                "numero": v.numero,
                "serie_numero": f"{v.serie}-{v.numero}",
                "cliente": v.nombre_cliente,
                "documento_cliente": f"{v.tipo_documento_cliente}-{v.numero_documento_cliente}",
                "total": float(v.importe_total),
                "estado": v.estado,
                "estado_sunat": v.estado_sunat,
                "fecha_emision": v.fecha_emision.isoformat()
                if v.fecha_emision
                else None,
                "fecha_creacion": v.created_at.isoformat() if v.created_at else None,
            }
            for v in ventas
        ],
        "pagination": {
            "page": page,
            "limit": limit,
            "total": total,
            "pages": (total + limit - 1) // limit if limit > 0 else 0,
            "has_next": page * limit < total,
            "has_prev": page > 1,
        },
    }


@router.post("", status_code=status.HTTP_201_CREATED)
async def crear_comprobante(
    request: dict,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Crea un nuevo comprobante electrónico.

    Si no se proporciona serie y número, se asignan automáticamente según la configuración
    de series de la empresa/sucursal.

    El campo `medio_pago_id` es opcional. Si no se proporciona, se usa el medio de pago
    predeterminado de la empresa.

    Ejemplo de request:
    {
        "tipo_comprobante": "01",  // 01=Factura, 03=Boleta
        "cliente_id": 1,
        "sucursal_id": 1,
        "items": [
            {
                "producto_id": 1,
                "cantidad": 2,
                "precio_unitario": 100.00,
                "descripcion": "Producto de prueba"
            }
        ],
        "forma_pago": "01",
        "tipo_pago": "CONTADO",
        "observaciones": "Comprobante de prueba",
        "medio_pago_id": 1,  // Opcional - usa predeterminado si no se envía
        "caja_id": 1  // Requerido para ventas al contado - especifica la caja donde se recibe el pago
    }
    """
    try:
        # Verificar medio de pago
        medio_pago_id = request.get("medio_pago_id")
        if medio_pago_id is None:
            # Buscar medio de pago predeterminado de la empresa
            from sqlalchemy import select
            from app.infrastructure.database.models import MedioPago

            medio_result = await db.execute(
                select(MedioPago)
                .where(MedioPago.activo == True)
                .order_by(MedioPago.orden)
                .limit(1)
            )
            medio = medio_result.scalar_one_or_none()
            if medio:
                medio_pago_id = medio.id
                print(
                    f"[DEBUG] Usando medio de pago predeterminado: {medio.codigo} - {medio.descripcion}"
                )

        # Preparar request
        items = [
            ItemComprobanteRequest(
                producto_id=item["producto_id"],
                cantidad=item["cantidad"],
                precio_unitario=item["precio_unitario"],
                descripcion=item.get("descripcion"),
            )
            for item in request.get("items", [])
        ]

        emitir_request = EmitirComprobanteRequest(
            empresa_id=current_user.empresa_id,  # type: ignore
            sucursal_id=request.get("sucursal_id", 1),
            tipo_comprobante=request["tipo_comprobante"],
            cliente_id=request["cliente_id"],
            items=items,
            forma_pago=request.get("forma_pago", "01"),
            tipo_pago=request.get("tipo_pago", "CONTADO"),
            moneda=request.get("moneda", "PEN"),
            tipo_cambio=request.get("tipo_cambio", 1.0),
            observaciones=request.get("observaciones"),
            condiciones_pago=request.get("condiciones_pago"),
            medio_pago_id=medio_pago_id,
            usuario_id=current_user.id,
            caja_id=request.get("caja_id"),
        )

        # Ejecutar use case con servicios de XML, firma y PDF
        generador_xml = get_generador_xml()
        firmador = get_firmador_digital()
        generador_pdf = get_generador_pdf()
        print(
            f"[DEBUG] Services: generador_xml={type(generador_xml).__name__}, firmador={type(firmador).__name__}, generador_pdf={type(generador_pdf).__name__}"
        )
        use_case = EmitirComprobanteUseCase(
            generador_xml=generador_xml,
            firmador=firmador,
            generador_pdf=generador_pdf,
        )
        venta = await use_case.execute(db, emitir_request)

        # Si es venta al contado y se especificó caja, crear movimiento de caja automáticamente
        caja_id = request.get("caja_id")
        if caja_id and request.get("tipo_pago", "CONTADO").upper() == "CONTADO":
            # Guardar la referencia a la caja en la venta
            venta.caja_id = caja_id

            caja_result = await db.execute(select(Caja).where(Caja.id == caja_id))
            caja = caja_result.scalar_one_or_none()

            if caja:
                # Calcular saldos
                saldo_anterior = caja.saldo_actual
                monto_decimal = Decimal(str(venta.importe_total))
                saldo_actual = saldo_anterior + monto_decimal

                # Crear movimiento de caja
                movimiento = MovimientoCaja(
                    caja_id=caja_id,
                    fecha_hora=datetime.now(),
                    tipo_movimiento="INGRESO",
                    concepto=f"Venta {venta.serie}-{venta.numero}",
                    monto=monto_decimal,
                    saldo_anterior=saldo_anterior,
                    saldo_actual=saldo_actual,
                    venta_id=venta.id,
                    categoria_movimiento="VENTA",
                )
                db.add(movimiento)

                # Actualizar saldo de la caja
                caja.saldo_actual = saldo_actual
                caja.total_ingresos = (
                    caja.total_ingresos + monto_decimal
                    if caja.total_ingresos
                    else monto_decimal
                )

                await db.flush()

                # Recargar venta desde BD para tener todos los atributos necesarios
                from app.infrastructure.database.models import Venta as VentaModel

                venta_db_result = await db.execute(
                    select(VentaModel).where(VentaModel.id == venta.id)
                )
                venta_db = venta_db_result.scalar_one_or_none()

                if not venta_db:
                    print(f"[ERROR] No se pudo recargar venta {venta.id} desde BD")
                else:
                    print(
                        f"[DEBUG] Venta recargada: empresa_id={venta_db.empresa_id}, fecha={venta_db.fecha_emision}"
                    )

                # Generar asiento contable automático
                print(
                    f"[DEBUG] Generando asiento para venta {venta.id}, caja {caja_id}"
                )
                asiento = await AsientoContableService.generar_asiento_venta(
                    db=db,
                    venta=venta_db if venta_db else venta,
                    usuario_id=current_user.id,
                    caja=caja,
                )

                if asiento:
                    print(f"[DEBUG] Asiento generado: {asiento.id}")
                    await db.flush()
                else:
                    print(f"[ERROR] No se generó asiento para venta {venta.id}")

        else:
            # Venta al crédito - generar asiento con cuenta por cobrar (12)
            # Recargar venta desde BD para tener todos los atributos necesarios
            from app.infrastructure.database.models import Venta as VentaModel

            venta_db_result = await db.execute(
                select(VentaModel).where(VentaModel.id == venta.id)
            )
            venta_db = venta_db_result.scalar_one_or_none()

            print(
                f"[DEBUG] Venta al crédito {venta.id}, recargada: {venta_db is not None}"
            )

            asiento = await AsientoContableService.generar_asiento_venta(
                db=db,
                venta=venta_db if venta_db else venta,
                usuario_id=current_user.id,
                caja=None,  # Indica que es venta al crédito
            )

            if asiento:
                print(f"[DEBUG] Asiento generado para venta crédito: {asiento.id}")
                await db.flush()
            else:
                print(f"[ERROR] No se generó asiento para venta crédito {venta.id}")

        # Guardar todos los cambios en la base de datos (asientos, movimientos, etc.)
        await db.commit()

        return {
            "success": True,
            "message": "Comprobante creado correctamente",
            "data": {
                "id": venta.id,
                "tipo_comprobante": venta.tipo_comprobante,
                "serie": venta.serie,
                "numero": venta.numero,
                "serie_numero": f"{venta.serie}-{venta.numero}",
                "cliente": venta.nombre_cliente,
                "importe_total": float(venta.importe_total),
                "estado": venta.estado,
                "pdf_url": venta.pdf_url,
                "fecha_emision": venta.fecha_emision.isoformat()
                if venta.fecha_emision
                else None,
            },
        }

    except Exception as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.get("/estado-pago")
async def listar_comprobantes_estado_pago(
    estado_pago: Optional[str] = Query(
        None, description="PENDIENTE, VENCIDO, PAGADO, PARCIAL"
    ),
    empresa_id: Optional[str] = Query(None),
    fecha_desde: Optional[str] = Query(None),
    fecha_hasta: Optional[str] = Query(None),
    page: int = Query(1, ge=1, description="Número de página"),
    limit: int = Query(20, ge=1, le=100, description="Límite por página"),
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Lista comprobantes por estado de pago.
    """
    # Validar estado_pago si se proporciona
    if estado_pago:
        estados_validos = ["PENDIENTE", "VENCIDO", "PAGADO", "PARCIAL"]
        if estado_pago.upper() not in estados_validos:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Estado de pago inválido. Use: {', '.join(estados_validos)}",
            )
        estado_pago = estado_pago.upper()

    # Si no se proporciona empresa_id, usar la del usuario actual
    if not empresa_id:
        empresa_id = str(current_user.empresa_id)
    else:
        # Si empresa_id parece ser un RUC (11 dígitos numéricos), buscar el UUID
        if len(empresa_id) == 11 and empresa_id.isdigit():
            from app.infrastructure.database.models import Empresa

            result = await db.execute(select(Empresa).where(Empresa.ruc == empresa_id))
            empresa = result.scalar_one_or_none()
            if empresa:
                empresa_id = str(empresa.id)
            else:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Empresa con RUC {empresa_id} no encontrada",
                )

    # Calcular offset para paginación
    offset = (page - 1) * limit

    # Construir query base
    query = select(Venta).where(Venta.empresa_id == empresa_id)

    # Aplicar filtros de fecha
    if fecha_desde:
        query = query.where(Venta.fecha_emision >= datetime.fromisoformat(fecha_desde))
    if fecha_hasta:
        query = query.where(Venta.fecha_emision <= datetime.fromisoformat(fecha_hasta))

    # Si no se proporciona estado_pago, retornar todos
    if not estado_pago:
        result = await db.execute(query.offset(offset).limit(limit))
        ventas = result.scalars().all()

        # Obtener créditos asociados
        ventas_ids = [v.id for v in ventas]
        credito_query = select(Credito).where(Credito.venta_id.in_(ventas_ids))
        credito_result = await db.execute(credito_query)
        creditos = {c.venta_id: c for c in credito_result.scalars().all()}

        total_query = (
            select(func.count())
            .select_from(Venta)
            .where(Venta.empresa_id == empresa_id)
        )
        if fecha_desde:
            total_query = total_query.where(
                Venta.fecha_emision >= datetime.fromisoformat(fecha_desde)
            )
        if fecha_hasta:
            total_query = total_query.where(
                Venta.fecha_emision <= datetime.fromisoformat(fecha_hasta)
            )
        total_result = await db.execute(total_query)
        total = total_result.scalar()

        return {
            "success": True,
            "data": [
                {
                    "id": v.id,
                    "tipo_comprobante": v.tipo_comprobante,
                    "serie": v.serie,
                    "numero": v.numero,
                    "serie_numero": f"{v.serie}-{v.numero}",
                    "cliente": v.nombre_cliente,
                    "documento_cliente": f"{v.tipo_documento_cliente}-{v.numero_documento_cliente}",
                    "total": float(v.importe_total) if v.importe_total else 0.0,
                    "estado_pago": creditos.get(v.id).estado
                    if creditos.get(v.id)
                    else ("PENDIENTE" if v.forma_pago == "02" else "PAGADO"),
                    "fecha_emision": v.fecha_emision.isoformat()
                    if v.fecha_emision
                    else None,
                    "fecha_vencimiento_pago": creditos.get(
                        v.id
                    ).fecha_vencimiento.isoformat()
                    if creditos.get(v.id) and creditos.get(v.id).fecha_vencimiento
                    else None,
                }
                for v in ventas
            ],
            "pagination": {
                "page": page,
                "limit": limit,
                "total": total,
                "pages": (total + limit - 1) // limit if limit > 0 else 0,
                "has_next": page * limit < total,
                "has_prev": page > 1,
            },
        }

    # Filtrar por estado de pago específico
    # Primero obtenemos todas las ventas y luego filtramos en Python
    # (para simplicidad, en producción usar subquery o join)
    result = await db.execute(query.offset(offset).limit(limit))
    ventas = result.scalars().all()

    # Obtener créditos asociados en una sola consulta
    ventas_ids = [v.id for v in ventas]
    credito_query = select(Credito).where(Credito.venta_id.in_(ventas_ids))
    credito_result = await db.execute(credito_query)
    creditos = {c.venta_id: c for c in credito_result.scalars().all()}

    # Filtrar por estado de pago
    ventas_filtradas = []
    for venta in ventas:
        credito = creditos.get(venta.id)
        estado_real = "PAGADO"  # Por defecto contado
        if credito:
            estado_real = credito.estado
        elif venta.forma_pago == "02" or (
            venta.tipo_pago and venta.tipo_pago.upper() == "CREDITO"
        ):
            estado_real = "PENDIENTE"

        if estado_real == estado_pago:
            ventas_filtradas.append(venta)

    # Contar total (necesitaríamos una consulta más eficiente)
    total_query = (
        select(func.count()).select_from(Venta).where(Venta.empresa_id == empresa_id)
    )
    if fecha_desde:
        total_query = total_query.where(
            Venta.fecha_emision >= datetime.fromisoformat(fecha_desde)
        )
    if fecha_hasta:
        total_query = total_query.where(
            Venta.fecha_emision <= datetime.fromisoformat(fecha_hasta)
        )
    total_result = await db.execute(total_query)
    total = total_result.scalar()

    return {
        "success": True,
        "data": [
            {
                "id": v.id,
                "tipo_comprobante": v.tipo_comprobante,
                "serie": v.serie,
                "numero": v.numero,
                "serie_numero": f"{v.serie}-{v.numero}",
                "cliente": v.nombre_cliente,
                "documento_cliente": f"{v.tipo_documento_cliente}-{v.numero_documento_cliente}",
                "total": float(v.importe_total) if v.importe_total else 0.0,
                "estado_pago": creditos.get(v.id).estado
                if creditos.get(v.id)
                else ("PENDIENTE" if v.forma_pago == "02" else "PAGADO"),
                "fecha_emision": v.fecha_emision.isoformat()
                if v.fecha_emision
                else None,
                "fecha_vencimiento_pago": creditos.get(
                    v.id
                ).fecha_vencimiento.isoformat()
                if creditos.get(v.id) and creditos.get(v.id).fecha_vencimiento
                else None,
            }
            for v in ventas_filtradas
        ],
        "pagination": {
            "page": page,
            "limit": limit,
            "total": total,
            "pages": (total + limit - 1) // limit if limit > 0 else 0,
            "has_next": page * limit < total,
            "has_prev": page > 1,
        },
    }


@router.get("/pendientes-vencimiento")
async def listar_pendientes_vencimiento(
    dias: int = Query(7, description="Días para vencer"),
    empresa_id: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Lista comprobantes a crédito próximos a vencer.
    """
    # Si no se proporciona empresa_id, usar la del usuario actual
    if not empresa_id:
        empresa_id = str(current_user.empresa_id)
    else:
        # Si empresa_id parece ser un RUC (11 dígitos numéricos), buscar el UUID
        if len(empresa_id) == 11 and empresa_id.isdigit():
            from app.infrastructure.database.models import Empresa

            result = await db.execute(select(Empresa).where(Empresa.ruc == empresa_id))
            empresa = result.scalar_one_or_none()
            if empresa:
                empresa_id = str(empresa.id)
            else:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Empresa con RUC {empresa_id} no encontrada",
                )

    # Calcular fecha límite
    from datetime import date, timedelta

    fecha_limite = date.today() + timedelta(days=dias)

    # Consultar créditos próximos a vencer
    query = (
        select(Credito)
        .join(Venta, Venta.id == Credito.venta_id)
        .where(Venta.empresa_id == empresa_id)
        .where(Credito.estado.in_(["PENDIENTE", "PARCIAL"]))
        .where(Credito.fecha_vencimiento <= fecha_limite)
        .where(Credito.fecha_vencimiento >= date.today())
        .order_by(Credito.fecha_vencimiento)
    )

    result = await db.execute(query)
    creditos = result.scalars().all()

    # Obtener ventas asociadas
    ventas_ids = [c.venta_id for c in creditos]
    ventas_query = select(Venta).where(Venta.id.in_(ventas_ids))
    ventas_result = await db.execute(ventas_query)
    ventas = {v.id: v for v in ventas_result.scalars().all()}

    return {
        "success": True,
        "data": [
            {
                "venta_id": credito.venta_id,
                "credito_id": credito.id,
                "tipo_comprobante": ventas[credito.venta_id].tipo_comprobante,
                "serie_numero": f"{ventas[credito.venta_id].serie}-{ventas[credito.venta_id].numero}",
                "cliente": ventas[credito.venta_id].nombre_cliente,
                "monto_total": float(credito.monto_total),
                "monto_pendiente": float(credito.monto_pendiente),
                "fecha_vencimiento": credito.fecha_vencimiento.isoformat(),
                "dias_restantes": (credito.fecha_vencimiento - date.today()).days,
                "estado": credito.estado,
            }
            for credito in creditos
        ],
    }


# ============================================================================
# Endpoints de compatibilidad con módulo antiguo de facturación
# ============================================================================


@router.get("/{comprobante_id}")
async def obtener_comprobante(
    comprobante_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Obtiene los detalles de un comprobante específico.
    """
    venta = await venta_repository.get(db, comprobante_id)

    if not venta:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Comprobante no encontrado"
        )

    # Verificar que el comprobante pertenece a la empresa del usuario
    if str(venta.empresa_id) != str(current_user.empresa_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tienes permisos para ver este comprobante",
        )

    # Obtener detalles de la venta
    from sqlalchemy import select
    from app.infrastructure.database.models import DetalleVenta

    result = await db.execute(
        select(DetalleVenta).where(DetalleVenta.venta_id == venta.id)
    )
    detalles = result.scalars().all()

    return {
        "success": True,
        "data": {
            "id": venta.id,
            "tipo_comprobante": venta.tipo_comprobante,
            "serie": venta.serie,
            "numero": venta.numero,
            "serie_numero": f"{venta.serie}-{venta.numero}",
            "cliente": {
                "id": venta.cliente_id,
                "nombre": venta.nombre_cliente,
                "documento": f"{venta.tipo_documento_cliente}-{venta.numero_documento_cliente}",
                "direccion": venta.direccion_cliente,
            },
            "totales": {
                "subtotal_gravado": float(venta.subtotal_gravado),
                "igv_gravado": float(venta.igv_gravado),
                "importe_total": float(venta.importe_total),
            },
            "items": [
                {
                    "producto_id": detalle.producto_id,
                    "descripcion": detalle.descripcion,
                    "cantidad": float(detalle.cantidad),
                    "precio_unitario": float(detalle.precio_unitario),
                    "subtotal": float(detalle.subtotal),
                    "igv": float(detalle.total_igv) if detalle.total_igv else 0,
                    "total": float(detalle.total_linea) if detalle.total_linea else 0,
                }
                for detalle in detalles
            ],
            "estado": venta.estado,
            "estado_sunat": venta.estado_sunat,
            "xml_generado": venta.xml_generado is not None,
            "xml_firmado": venta.xml_firmado is not None,
            "hash_cpe": venta.hash_cpe,
            "ticket_sunat": venta.ticket_sunat,
            "pdf_url": venta.pdf_url,
            "fecha_emision": venta.fecha_emision.isoformat()
            if venta.fecha_emision
            else None,
            "fecha_creacion": venta.created_at.isoformat()
            if venta.created_at
            else None,
            "observaciones": venta.observaciones,
        },
    }


@router.put("/{comprobante_id}")
async def actualizar_comprobante(
    comprobante_id: int,
    request: dict = Body(...),
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Actualiza un comprobante (SOLO ANTES de enviar a SUNAT).

    Reglas de negocio:
    - El comprobante debe pertenecer a la empresa del usuario
    - El estado SUNAT debe ser GENERADO o PENDIENTE (NO enviado)
    - Solo se pueden modificar ciertos campos (observaciones, tipo_pago, etc.)

    Campos permitidos:
    - observaciones
    - tipo_pago
    - forma_pago
    - direccion_entrega
    - items (lista de ítems a agregar/actualizar)
    """
    try:
        # Verificar que el comprobante existe
        venta = await venta_repository.get(db, comprobante_id)
        if not venta:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Comprobante no encontrado",
            )

        # Verificar que el comprobante pertenece a la empresa del usuario
        if str(venta.empresa_id) != str(current_user.empresa_id):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="No tienes permisos para modificar este comprobante",
            )

        # Verificar que el comprobante no haya sido enviado a SUNAT
        if venta.estado_sunat in ["ENVIADO", "ACEPTADO", "RECHAZADO", "OBSERVADO"]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"No se puede modificar un comprobante con estado SUNAT: {venta.estado_sunat}",
            )

        # Actualizar campos permitidos
        campos_permitidos = [
            "observaciones",
            "tipo_pago",
            "forma_pago",
            "direccion_entrega",
            "condiciones_pago",
        ]
        actualizado = False

        for campo in campos_permitidos:
            if campo in request:
                setattr(venta, campo, request[campo])
                actualizado = True

        # Si se proporcionan items, actualizar los detalles
        if "items" in request and request["items"]:
            from app.infrastructure.database.models import DetalleVenta

            # Eliminar detalles existentes
            from sqlalchemy import delete

            await db.execute(
                delete(DetalleVenta).where(DetalleVenta.venta_id == comprobante_id)
            )

            # Agregar nuevos detalles
            for item in request["items"]:
                detalle = DetalleVenta(
                    venta_id=comprobante_id,
                    producto_id=item["producto_id"],
                    descripcion=item.get("descripcion", ""),
                    cantidad=item["cantidad"],
                    precio_unitario=item["precio_unitario"],
                    valor_unitario=item.get(
                        "valor_unitario", item["precio_unitario"] / 1.18
                    ),
                    codigo_afectacion_igv=item.get("codigo_afectacion_igv", "10"),
                    subtotal=item["cantidad"]
                    * item.get("valor_unitario", item["precio_unitario"] / 1.18),
                    igv=item["cantidad"]
                    * (
                        item.get("valor_unitario", item["precio_unitario"] / 1.18)
                        * 0.18
                    ),
                    total=item["cantidad"] * item["precio_unitario"],
                )
                db.add(detalle)

            # Recalcular totales
            venta.subtotal_gravado = sum(
                [d.subtotal for d in venta.detalles if d.codigo_afectacion_igv == "10"]
            )  # type: ignore
            venta.igv_gravado = sum(
                [d.igv for d in venta.detalles if d.codigo_afectacion_igv == "10"]
            )  # type: ignore
            venta.importe_total = venta.subtotal_gravado + venta.igv_gravado  # type: ignore
            actualizado = True

        if not actualizado:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No se proporcionaron campos válidos para actualizar",
            )

        await db.commit()
        await db.refresh(venta)

        return {
            "success": True,
            "message": "Comprobante actualizado correctamente",
            "data": {
                "id": venta.id,
                "tipo_comprobante": venta.tipo_comprobante,
                "serie_numero": f"{venta.serie}-{venta.numero}",
                "importe_total": float(venta.importe_total),
                "estado": venta.estado,
                "estado_sunat": venta.estado_sunat,
            },
        }

    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.delete("/{comprobante_id}")
async def eliminar_comprobante(
    comprobante_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Elimina un comprobante (SOLO ANTES de enviar a SUNAT).

    Reglas de negocio:
    - El comprobante debe pertenecer a la empresa del usuario
    - El estado SUNAT debe ser GENERADO o PENDIENTE (NO enviado)
    - Marca el comprobante como ANULADO en lugar de eliminarlo físicamente
    """
    try:
        # Verificar que el comprobante existe
        venta = await venta_repository.get(db, comprobante_id)
        if not venta:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Comprobante no encontrado",
            )

        # Verificar que el comprobante pertenece a la empresa del usuario
        if str(venta.empresa_id) != str(current_user.empresa_id):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="No tienes permisos para eliminar este comprobante",
            )

        # Verificar que el comprobante no haya sido enviado a SUNAT
        if venta.estado_sunat in ["ENVIADO", "ACEPTADO", "RECHAZADO", "OBSERVADO"]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"No se puede anular un comprobante con estado SUNAT: {venta.estado_sunat}",
            )

        # Marcar como anulado en lugar de eliminar físicamente
        venta.estado = "ANULADO"  # type: ignore
        venta.estado_sunat = "ANULADO"  # type: ignore
        venta.observaciones = (
            f"{venta.observaciones or ''} | ANULADO POR: {current_user.username}"  # type: ignore
        )

        await db.commit()
        await db.refresh(venta)

        return {
            "success": True,
            "message": "Comprobante anulado correctamente",
            "data": {
                "id": venta.id,
                "tipo_comprobante": venta.tipo_comprobante,
                "serie_numero": f"{venta.serie}-{venta.numero}",
                "estado": venta.estado,
                "estado_sunat": venta.estado_sunat,
            },
        }

    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.post("/{comprobante_id}/enviar-sunat")
async def enviar_comprobante_sunat(
    comprobante_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Envía un comprobante a SUNAT para su validación.
    """
    try:
        # Verificar que el comprobante existe y pertenece a la empresa
        venta = await venta_repository.get(db, comprobante_id)
        if not venta:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Comprobante no encontrado",
            )

        if str(venta.empresa_id) != str(current_user.empresa_id):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="No tienes permisos para enviar este comprobante",
            )

        use_case = EnviarComprobanteSunatUseCase()
        resultado = await use_case.execute(db, comprobante_id)

        return {
            "success": resultado.estado == "ACEPTADO",
            "message": resultado.mensaje_sunat,
            "data": {
                "comprobante_id": comprobante_id,
                "estado": resultado.estado,
                "codigo_sunat": resultado.codigo_sunat,
                "ticket": resultado.ticket,
                "mensaje_sunat": resultado.mensaje_sunat,
                "fecha_envio": datetime.now().isoformat(),
            },
        }

    except Exception as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.get("/{comprobante_id}/estado-sunat")
async def obtener_estado_sunat(
    comprobante_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Obtiene el estado actual del comprobante en SUNAT.
    """
    venta = await venta_repository.get(db, comprobante_id)

    if not venta:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Comprobante no encontrado"
        )

    if str(venta.empresa_id) != str(current_user.empresa_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tienes permisos para ver este comprobante",
        )

    return {
        "success": True,
        "data": {
            "comprobante_id": venta.id,
            "serie_numero": f"{venta.serie}-{venta.numero}",
            "estado_sunat": venta.estado_sunat,
            "codigo_sunat": venta.codigo_respuesta_sunat,
            "mensaje_sunat": venta.mensaje_respuesta_sunat,
            "ticket_sunat": venta.ticket_sunat,
            "hash_cpe": venta.hash_cpe,
            "xml_generado": venta.xml_generado is not None,
            "xml_firmado": venta.xml_firmado is not None,
            "cdr_recepcionado": venta.cdr_xml is not None,
            "ultima_consulta_sunat": venta.fecha_envio_sunat.isoformat()
            if venta.fecha_envio_sunat
            else None,
        },
    }


@router.get("/{comprobante_id}/descargar-pdf")
async def descargar_pdf_comprobante(
    comprobante_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Descarga el PDF de un comprobante específico.
    """
    venta = await venta_repository.get(db, comprobante_id)

    if not venta:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Comprobante no encontrado"
        )

    # Verificar que el comprobante pertenece a la empresa del usuario
    if str(venta.empresa_id) != str(current_user.empresa_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tienes permisos para descargar este PDF",
        )

    if not venta.pdf_url:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="PDF no generado para este comprobante",
        )

    # Construir ruta completa al archivo
    import os
    from pathlib import Path

    pdf_filename = venta.pdf_url.split("/")[-1]
    project_root = Path(__file__).parent.parent.parent.parent
    pdf_path = project_root / "uploads" / "pdfs" / pdf_filename

    if not pdf_path.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Archivo PDF no encontrado en el servidor",
        )

    # Leer archivo y retornar como respuesta
    from fastapi.responses import FileResponse

    return FileResponse(
        path=str(pdf_path),
        filename=pdf_filename,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename={pdf_filename}"},
    )


# ============================================================================
# Endpoints para gestión de pagos y crédito
# ============================================================================


@router.get("/{comprobante_id}/credito")
async def obtener_info_credito(
    comprobante_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Obtiene información de crédito: días, vencimiento, pagos.
    """
    # Verificar que el comprobante existe y pertenece a la empresa
    venta = await venta_repository.get(db, comprobante_id)
    if not venta:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Comprobante no encontrado"
        )
    if str(venta.empresa_id) != str(current_user.empresa_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tienes permisos para ver este comprobante",
        )

    # Buscar crédito asociado
    credito_result = await db.execute(
        select(Credito).where(Credito.venta_id == comprobante_id)
    )
    credito = credito_result.scalar_one_or_none()

    # Si no hay crédito, verificar si es a crédito según campos de venta
    if not credito and (
        venta.forma_pago == "02" or venta.tipo_pago.upper() == "CREDITO"
    ):
        # Es a crédito pero no tiene registro de crédito (crear uno básico)
        # O simplemente retornar información basada en venta
        from datetime import timedelta

        fecha_vencimiento = None
        if venta.fecha_vencimiento:
            fecha_vencimiento = venta.fecha_vencimiento
        elif venta.condiciones_pago:
            import re

            match = re.search(
                r"(\d+)\s*(d[ií]a|d)", venta.condiciones_pago, re.IGNORECASE
            )
            if match:
                dias = int(match.group(1))
                fecha_vencimiento = venta.fecha_emision + timedelta(days=dias)

        return {
            "success": True,
            "data": {
                "venta_id": venta.id,
                "tiene_credito_registro": False,
                "estado": "PENDIENTE",
                "monto_total": float(venta.importe_total),
                "monto_pagado": 0.0,
                "monto_pendiente": float(venta.importe_total),
                "dias_credito": 0,
                "fecha_vencimiento": fecha_vencimiento.isoformat()
                if fecha_vencimiento
                else None,
                "cuotas": [],
                "pagos": [],
            },
        }

    # Si hay crédito, obtener cuotas y pagos
    cuotas_result = await db.execute(
        select(CuotaCredito).where(CuotaCredito.credito_id == credito.id)
    )
    cuotas = cuotas_result.scalars().all()

    pagos_result = await db.execute(
        select(PagoCredito).where(PagoCredito.credito_id == credito.id)
    )
    pagos = pagos_result.scalars().all()

    return {
        "success": True,
        "data": {
            "venta_id": venta.id,
            "tiene_credito_registro": True,
            "credito_id": credito.id,
            "estado": credito.estado,
            "monto_total": float(credito.monto_total),
            "monto_pagado": float(credito.monto_pagado),
            "monto_pendiente": float(credito.monto_pendiente),
            "dias_credito": credito.dias_credito,
            "fecha_credito": credito.fecha_credito.isoformat()
            if credito.fecha_credito
            else None,
            "fecha_vencimiento": credito.fecha_vencimiento.isoformat()
            if credito.fecha_vencimiento
            else None,
            "dias_vencido": credito.dias_vencido,
            "cuotas": [
                {
                    "id": c.id,
                    "numero_cuota": c.numero_cuota,
                    "monto_cuota": float(c.monto_cuota),
                    "fecha_vencimiento": c.fecha_vencimiento.isoformat(),
                    "monto_pagado": float(c.monto_pagado),
                    "monto_pendiente": float(c.monto_pendiente),
                    "estado": c.estado,
                }
                for c in cuotas
            ],
            "pagos": [
                {
                    "id": p.id,
                    "fecha_pago": p.fecha_pago.isoformat() if p.fecha_pago else None,
                    "monto": float(p.monto),
                    "medio_pago": p.medio_pago.codigo if p.medio_pago else None,
                    "referencia": p.referencia,
                }
                for p in pagos
            ],
        },
    }


@router.post("/{comprobante_id}/pagar")
async def registrar_pago_comprobante(
    comprobante_id: int,
    pago_request: dict = Body(...),
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Registra pago parcial/total de comprobante a crédito.

    Ejemplo de request:
    {
        "monto": 100.50,
        "medio_pago_id": 1,
        "referencia": "TRF-001",
        "fecha_pago": "2025-02-09",
        "es_abono": false  // Si es true, se aplica como abono general, no a cuota específica
    }
    """
    # Verificar que el comprobante existe y pertenece a la empresa
    venta = await venta_repository.get(db, comprobante_id)
    if not venta:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Comprobante no encontrado"
        )
    if str(venta.empresa_id) != str(current_user.empresa_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tienes permisos para registrar pagos en este comprobante",
        )

    # Buscar crédito asociado
    credito_result = await db.execute(
        select(Credito).where(Credito.venta_id == comprobante_id)
    )
    credito = credito_result.scalar_one_or_none()

    # Si no hay crédito, verificar si es a crédito
    if not credito:
        if venta.forma_pago == "01" or venta.tipo_pago.upper() == "CONTADO":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Este comprobante está marcado como CONTADO, no se puede registrar pago",
            )
        # Crear registro de crédito automáticamente
        from datetime import timedelta

        dias_credito = 0
        fecha_vencimiento = None
        if venta.condiciones_pago:
            import re

            match = re.search(
                r"(\d+)\s*(d[ií]a|d)", venta.condiciones_pago, re.IGNORECASE
            )
            if match:
                dias_credito = int(match.group(1))
                fecha_vencimiento = venta.fecha_emision + timedelta(days=dias_credito)
        else:
            dias_credito = 30
            fecha_vencimiento = venta.fecha_emision + timedelta(days=30)

        credito = Credito(
            venta_id=comprobante_id,
            cliente_id=venta.cliente_id,
            monto_total=venta.importe_total,
            monto_pagado=0,
            monto_pendiente=venta.importe_total,
            fecha_credito=venta.fecha_emision.date()
            if hasattr(venta.fecha_emision, "date")
            else venta.fecha_emision,
            fecha_vencimiento=fecha_vencimiento,
            dias_credito=dias_credito,
            estado="PENDIENTE",
        )
        db.add(credito)
        await db.flush()

    # Validar monto
    monto = pago_request.get("monto")
    if monto is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Monto de pago no proporcionado",
        )

    from decimal import Decimal, InvalidOperation

    try:
        if isinstance(monto, (int, float)):
            monto_decimal = Decimal(str(monto))
        elif isinstance(monto, str):
            monto_decimal = Decimal(monto)
        else:
            raise ValueError("Tipo de monto no soportado")
    except (InvalidOperation, ValueError) as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Monto de pago inválido: {e}",
        )

    if monto_decimal <= 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Monto de pago debe ser mayor a cero",
        )
    print(f"[DEBUG PAYMENT] monto: {monto}, type: {type(monto)}")
    print(
        f"[DEBUG PAYMENT] monto_decimal: {monto_decimal}, type: {type(monto_decimal)}"
    )
    print(
        f"[DEBUG PAYMENT] credito.monto_pagado: {credito.monto_pagado}, type: {type(credito.monto_pagado)}"
    )
    print(
        f"[DEBUG PAYMENT] credito.monto_pendiente: {credito.monto_pendiente}, type: {type(credito.monto_pendiente)}"
    )

    # Verificar que el monto no exceda el pendiente
    if monto_decimal > credito.monto_pendiente:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Monto excede el saldo pendiente ({credito.monto_pendiente})",
        )

    # Determinar cuota a la que aplicar el pago (si no es abono)
    cuota_id = None
    if not pago_request.get("es_abono", False):
        # Buscar cuota pendiente más antigua
        cuota_result = await db.execute(
            select(CuotaCredito)
            .where(
                CuotaCredito.credito_id == credito.id,
                CuotaCredito.estado == "PENDIENTE",
            )
            .order_by(CuotaCredito.fecha_vencimiento)
        )
        cuota = cuota_result.scalar_one_or_none()
        if cuota:
            cuota_id = cuota.id

    # Registrar pago
    # Verificar medio de pago
    medio_pago_id = pago_request.get("medio_pago_id")

    # Si se proporciona un ID, verificar que exista
    if medio_pago_id is not None:
        medio_result = await db.execute(
            select(MedioPago).where(MedioPago.id == medio_pago_id)
        )
        if not medio_result.scalar_one_or_none():
            # Si no existe, buscar el primer medio de pago activo
            medio_result = await db.execute(
                select(MedioPago)
                .where(MedioPago.activo == True)
                .order_by(MedioPago.id)
                .limit(1)
            )
            medio = medio_result.scalar_one_or_none()
            if medio:
                medio_pago_id = medio.id
            else:
                # Crear medio de pago por defecto si no hay ninguno
                medio = MedioPago(
                    codigo="001",
                    descripcion="EFECTIVO",
                    tipo="EFECTIVO",
                    requiere_referencia=False,
                    requiere_banco=False,
                    activo=True,
                )
                db.add(medio)
                await db.flush()
                medio_pago_id = medio.id

    # Si no se proporcionó medio_pago_id, usar el primero activo
    if medio_pago_id is None:
        medio_result = await db.execute(
            select(MedioPago)
            .where(MedioPago.activo == True)
            .order_by(MedioPago.id)
            .limit(1)
        )
        medio = medio_result.scalar_one_or_none()
        if medio:
            medio_pago_id = medio.id
        else:
            # Crear medio de pago por defecto si no hay ninguno activo
            medio = MedioPago(
                codigo="001",
                descripcion="EFECTIVO",
                tipo="EFECTIVO",
                requiere_referencia=False,
                requiere_banco=False,
                activo=True,
            )
            db.add(medio)
            await db.flush()
            medio_pago_id = medio.id

    pago = PagoCredito(
        credito_id=credito.id,
        cuota_id=cuota_id,
        medio_pago_id=medio_pago_id,
        monto=monto_decimal,
        monto_capital=monto_decimal,  # Por defecto todo es capital (sin intereses)
        referencia=pago_request.get("referencia"),
        banco=pago_request.get("banco"),
        numero_operacion=pago_request.get("numero_operacion"),
        fecha_operacion=pago_request.get("fecha_operacion"),
        usuario_id=current_user.id,
        caja_id=pago_request.get("caja_id"),
    )
    db.add(pago)

    # Actualizar crédito
    credito.monto_pagado += monto_decimal
    credito.monto_pendiente -= monto_decimal
    if credito.monto_pendiente <= 0:
        credito.estado = "PAGADO"
    elif credito.monto_pagado > 0:
        credito.estado = "PARCIAL"

    # Actualizar cuota si aplica
    if cuota_id:
        cuota_result = await db.execute(
            select(CuotaCredito).where(CuotaCredito.id == cuota_id)
        )
        cuota = cuota_result.scalar_one()
        cuota.monto_pagado += monto_decimal
        cuota.monto_pendiente -= monto_decimal
        if cuota.monto_pendiente <= 0:
            cuota.estado = "PAGADO"
            cuota.fecha_pago = datetime.now()

    # Crear movimiento de caja si se especificó una caja
    caja_id = pago_request.get("caja_id")
    if caja_id:
        # Actualizar la referencia a la caja en la venta (para pagos de crédito)
        if not venta.caja_id:
            venta.caja_id = caja_id

        # Obtener información de la caja
        caja_result = await db.execute(select(Caja).where(Caja.id == caja_id))
        caja = caja_result.scalar_one_or_none()

        if caja:
            # Calcular saldos para el movimiento
            saldo_anterior = caja.saldo_actual
            saldo_actual = saldo_anterior + monto_decimal

            # Crear movimiento de caja
            movimiento = MovimientoCaja(
                caja_id=caja_id,
                fecha_hora=datetime.now(),
                tipo_movimiento="INGRESO",
                concepto=f"Pago de comprobante {venta.serie}-{venta.numero}",
                monto=monto_decimal,
                saldo_anterior=saldo_anterior,
                saldo_actual=saldo_actual,
            )
            db.add(movimiento)

            # Actualizar saldo de la caja
            caja.saldo_actual = saldo_actual
            caja.total_ingresos = (
                caja.total_ingresos + monto_decimal
                if caja.total_ingresos
                else monto_decimal
            )

    await db.commit()

    return {
        "success": True,
        "message": "Pago registrado correctamente",
        "data": {
            "pago_id": pago.id,
            "credito_id": credito.id,
            "monto": float(monto),
            "monto_pagado_total": float(credito.monto_pagado),
            "monto_pendiente": float(credito.monto_pendiente),
            "estado_credito": credito.estado,
        },
    }


@router.post("/emitir", include_in_schema=False)
async def emitir_comprobante_compatibilidad(
    request: dict,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Endpoint de compatibilidad para migración desde facturacion/emitir
    """
    return await crear_comprobante(request, db, current_user)


@router.get("/comprobantes", include_in_schema=False)
async def listar_comprobantes_compatibilidad(
    estado: Optional[str] = None,
    tipo: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Endpoint de compatibilidad para migración desde facturacion/comprobantes
    """
    # Mapear parámetros antiguos a nuevos
    tipo_comprobante = tipo

    return await listar_comprobantes(
        empresa_id=str(current_user.empresa_id),
        estado=estado,
        tipo_comprobante=tipo_comprobante,
        page=1,
        limit=100,
        db=db,
        current_user=current_user,
    )


@router.get("/comprobantes/{venta_id}", include_in_schema=False)
async def obtener_comprobante_compatibilidad(
    venta_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Endpoint de compatibilidad para migración desde facturacion/comprobantes/{id}
    """
    return await obtener_comprobante(venta_id, db, current_user)


@router.post("/enviar-sunat/{venta_id}", include_in_schema=False)
async def enviar_sunat_compatibilidad(
    venta_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Endpoint de compatibilidad para migración desde facturacion/enviar-sunat/{id}
    """
    return await enviar_comprobante_sunat(venta_id, db, current_user)


@router.get("/comprobantes/{venta_id}/descargar-pdf", include_in_schema=False)
async def descargar_pdf_compatibilidad(
    venta_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Endpoint de compatibilidad para migración desde facturacion/comprobantes/{id}/descargar-pdf
    """
    return await descargar_pdf_comprobante(venta_id, db, current_user)


@router.get("/{comprobante_id}/preview-pdf")
async def preview_pdf_comprobante(
    comprobante_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Genera una vista previa del PDF del comprobante sin guardarlo en disco.

    Este endpoint es útil para mostrar una previsualización del comprobante
    antes de emitirlo definitivamente o antes de enviarlo a SUNAT.

    Returns:
    - HTML con el PDF embebido para visualización directa
    - O JSON con datos del comprobante si no se puede generar el PDF
    """
    from app.infrastructure.services import get_generador_pdf

    venta = await venta_repository.get(db, comprobante_id)

    if not venta:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Comprobante no encontrado"
        )

    if str(venta.empresa_id) != str(current_user.empresa_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tienes permisos para ver este comprobante",
        )

    try:
        generador_pdf = get_generador_pdf()

        pdf_base64 = await generador_pdf.generar_preview(venta)

        return {
            "success": True,
            "message": "Preview generado correctamente",
            "data": {
                "comprobante_id": venta.id,
                "serie_numero": f"{venta.serie}-{venta.numero}",
                "pdf_base64": pdf_base64,
                "content_type": "application/pdf",
            },
        }

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Error al generar preview: {str(e)}",
        )


@router.get("/{comprobante_id}/xml")
async def obtener_xml_comprobante(
    comprobante_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Obtiene el XML generado del comprobante electrónico.

    Returns:
    - XML del comprobante en formato texto
    """
    from app.infrastructure.services import get_generador_xml

    venta = await venta_repository.get(db, comprobante_id)

    if not venta:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Comprobante no encontrado"
        )

    if str(venta.empresa_id) != str(current_user.empresa_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tienes permisos para ver este comprobante",
        )

    if not venta.xml_generado:
        try:
            generador_xml = get_generador_xml()
            xml_content = await generador_xml.generar(venta)
            return {"success": True, "xml": xml_content}
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Error al generar XML: {str(e)}",
            )

    return {"success": True, "xml": venta.xml_generado}
