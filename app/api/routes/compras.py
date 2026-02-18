"""
Endpoints para gestión de Compras.
Usa Clean Architecture: Routes -> Use Cases -> Entities
"""

from typing import List, Optional, Any
from fastapi import APIRouter, Depends, HTTPException, status, Query, Body
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from datetime import datetime
from decimal import Decimal, InvalidOperation

from app.api.dependencies import get_db, get_current_user
from app.application.use_cases.crear_compra import (
    CrearCompraUseCase,
    CrearCompraRequest,
    ItemCompraRequest,
)
from app.repositories import compra_repository, proveedor_repository
from app.schemas import (
    CompraCreate,
    CompraUpdate,
    CompraResponse,
    CompraListResponse,
    DetalleCompraResponse,
    PaginationParams,
)
from app.infrastructure.database.models import Usuario, Caja, MovimientoCaja
from app.services.asiento_contable_service import AsientoContableService
from sqlalchemy import select


router = APIRouter(tags=["Compras"])


@router.get("", response_model=List[CompraListResponse])
async def list_compras(
    empresa_id: str,
    estado: Optional[str] = None,
    proveedor_id: Optional[int] = None,
    proveedor_ruc: Optional[str] = Query(
        None, description="RUC del proveedor (11 dígitos) para filtrar compras"
    ),
    tipo_compra: Optional[str] = Query(
        None, description="Tipo de compra: PRODUCTO o GASTO"
    ),
    fecha_desde: Optional[str] = Query(None, description="Fecha desde (YYYY-MM-DD)"),
    fecha_hasta: Optional[str] = Query(None, description="Fecha hasta (YYYY-MM-DD)"),
    anulado: Optional[bool] = None,
    q: Optional[str] = Query(
        None,
        description="Texto a buscar en número, observaciones, orden de compra o guía",
    ),
    pagination: PaginationParams = Depends(),
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Lista todas las compras de una empresa.

    Si se proporciona el parámetro `q`, realiza una búsqueda por número, observaciones, orden de compra o guía.

    El parámetro empresa_id puede ser un UUID o un RUC (11 dígitos).
    """
    print("[DEBUG] list_compras llamado")
    print(f"[DEBUG] empresa_id={empresa_id}, proveedor_ruc={proveedor_ruc}")

    # Si proveedor_ruc está presente, buscar el ID del proveedor
    if proveedor_ruc:
        from sqlalchemy import select
        from app.infrastructure.database.models import Proveedor

        # Buscar el proveedor por RUC
        result = await db.execute(
            select(Proveedor).where(Proveedor.numero_documento == proveedor_ruc)
        )
        proveedor = result.scalar_one_or_none()
        if proveedor:
            proveedor_id = proveedor.id
            print(
                f"[DEBUG] Proveedor encontrado: ID={proveedor_id}, empresa_id={proveedor.empresa_id}"
            )
            # Usar la empresa del proveedor si no se especificó empresa_id
            if not empresa_id or empresa_id == proveedor_ruc:
                empresa_id = str(proveedor.empresa_id)
                print(f"[DEBUG] Usando empresa_id del proveedor: {empresa_id}")
        else:
            print(f"[DEBUG] Proveedor con RUC {proveedor_ruc} no encontrado")
            # No lanzar error, simplemente no filtrar por proveedor

    # Si empresa_id parece ser un RUC (11 dígitos numéricos), buscar el UUID de la empresa
    elif len(empresa_id) == 11 and empresa_id.isdigit():
        from sqlalchemy import select
        from app.infrastructure.database.models import Empresa

        result = await db.execute(select(Empresa).where(Empresa.ruc == empresa_id))
        empresa = result.scalar_one_or_none()
        if empresa:
            empresa_id = str(empresa.id)
            print(f"[DEBUG] RUC convertido a UUID: {empresa_id}")
        else:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Empresa con RUC {empresa_id} no encontrada",
            )

    print(
        f"[DEBUG] filtros: estado={estado}, tipo_compra={tipo_compra}, fecha_desde={fecha_desde}, fecha_hasta={fecha_hasta}, q={q}"
    )

    # Si hay parámetro de búsqueda, usar el método search
    if q:
        compras = await compra_repository.search(
            db, empresa_id=empresa_id, query_text=q, limit=pagination.limit
        )
    else:
        # Comportamiento normal: listar con filtros
        compras = await compra_repository.get_by_empresa(
            db,
            empresa_id=empresa_id,
            skip=(pagination.page - 1) * pagination.limit,
            limit=pagination.limit,
            estado=estado,
            proveedor_id=proveedor_id,
            tipo_compra=tipo_compra,
            fecha_desde=fecha_desde,
            fecha_hasta=fecha_hasta,
            anulado=anulado,
        )

    # Convertir compras a diccionarios
    print(f"[DEBUG] Número de compras: {len(compras)}")
    compras_data = []
    for idx, compra in enumerate(compras):
        # Get razon_social from proveedor if relationship exists
        razon_social = None
        if hasattr(compra, "proveedor") and compra.proveedor:
            razon_social = compra.proveedor.razon_social
        else:
            razon_social = "Proveedor no disponible"

        print(f"[DEBUG] Compra {idx}: razon_social_proveedor = {razon_social}")
        compra_dict = {
            "id": compra.id,
            "serie": compra.serie,
            "numero": compra.numero,
            "fecha_emision": compra.fecha_emision,
            "razon_social_proveedor": razon_social,
            "importe_total": compra.importe_total,
            "estado": compra.estado,
            "estado_pago": compra.estado_pago,
            "anulado": compra.anulado,
        }
        compras_data.append(compra_dict)

    print(f"[DEBUG] Compras data: {compras_data}")
    return compras_data


# Endpoint de compatibilidad temporal - usar /compras?q=... en su lugar
@router.get("/search", response_model=List[CompraListResponse], include_in_schema=False)
async def search_compras(
    empresa_id: str,
    q: str,
    limit: int = 20,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    [DEPRECATED] Busca compras por número, observaciones, orden de compra o guía.
    Usar GET /compras?q=texto en su lugar.
    """
    compras = await compra_repository.search(db, empresa_id, q, limit)
    return compras


@router.post("", response_model=CompraResponse, status_code=201)
async def create_compra_endpoint(
    compra_data: CompraCreate,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Crea una nueva compra.

    El campo `tipo_compra` determina el tratamiento contable:
    - PRODUCTO: Compra de bienes para inventario (afecta kardex, costo promedio)
    - UTILES: Útiles de oficina (origen desde inventario, se registra como gasto)
    - SERVICIO: Servicios/suministros (gasto directo, no afecta inventario)

    El campo `origen_compra` indica si afecta inventario o es gasto directo:
    - INVENTARIO: Afecta kardex y costo promedio del producto
    - SUMINISTROS: Gasto directo sin afectar inventario
    """
    try:
        # Convertir items del schema a DTOs del caso de uso

        # Convertir items del schema a DTOs del caso de uso
        items = []
        if compra_data.detalles:
            items = [
                ItemCompraRequest(
                    tipo_item=item.tipo_item,
                    referencia_id=item.referencia_id or item.producto_id,
                    producto_id=item.producto_id,  # type: ignore
                    cantidad=float(item.cantidad),
                    precio_unitario=float(item.precio_unitario),
                    valor_unitario=float(item.valor_unitario)
                    if item.valor_unitario
                    else None,
                    descripcion=item.descripcion,
                    codigo_afectacion_igv=item.codigo_afectacion_igv,
                    descuento=float(item.descuento),
                    almacen_id=item.almacen_id,
                    numero_lote=item.numero_lote,
                    fecha_produccion=item.fecha_produccion,
                    fecha_vencimiento=item.fecha_vencimiento,
                    cuenta_contable=item.cuenta_contable,
                    centro_costo=item.centro_costo,
                )
                for item in compra_data.detalles
            ]
        print(f"[DEBUG] Items created: {len(items)}")

        # Get enum values
        tipo_compra_value = (
            compra_data.tipo_compra.value
            if hasattr(compra_data.tipo_compra, "value")
            else str(compra_data.tipo_compra)
        )
        origen_compra_value = (
            compra_data.origen_compra.value
            if hasattr(compra_data.origen_compra, "value")
            else str(compra_data.origen_compra)
        )
        print(
            f"[DEBUG] tipo_compra: {tipo_compra_value}, origen_compra: {origen_compra_value}"
        )

        request = CrearCompraRequest(
            empresa_id=compra_data.empresa_id,
            sucursal_id=compra_data.sucursal_id,
            proveedor_id=compra_data.proveedor_id,
            tipo_comprobante=compra_data.tipo_comprobante,
            serie=compra_data.serie,
            numero=compra_data.numero,
            fecha_emision=compra_data.fecha_emision,
            importe_total=float(compra_data.importe_total),
            items=items,
            fecha_recepcion=compra_data.fecha_recepcion,
            fecha_vencimiento=compra_data.fecha_vencimiento,
            orden_compra=compra_data.orden_compra,
            guia_remision=compra_data.guia_remision,
            moneda=compra_data.moneda,
            tipo_cambio=float(compra_data.tipo_cambio),
            forma_pago=compra_data.forma_pago,
            almacen_destino_id=compra_data.almacen_destino_id,
            detraccion_aplicable=compra_data.detraccion_aplicable,
            monto_detraccion=float(compra_data.monto_detraccion)
            if compra_data.monto_detraccion
            else None,
            retencion_aplicable=compra_data.retencion_aplicable,
            monto_retencion=float(compra_data.monto_retencion)
            if compra_data.monto_retencion
            else None,
            observaciones=compra_data.observaciones,
            usuario_id=current_user.id,
            caja_id=compra_data.caja_id,
            tipo_compra=tipo_compra_value,
            origen_compra=origen_compra_value,
        )

        print(f"[DEBUG] Calling use case...")
        use_case = CrearCompraUseCase()
        db_compra = await use_case.execute(db, request)
        print(f"[DEBUG] Compra created: {db_compra.id}")

        # Generar asiento contable automático
        caja = None
        if compra_data.caja_id:
            # Es compra al contado con caja
            caja_result = await db.execute(
                select(Caja).where(Caja.id == compra_data.caja_id)
            )
            caja = caja_result.scalar_one_or_none()

            if caja:
                # Calcular saldos para el movimiento de caja
                saldo_anterior = caja.saldo_actual
                monto_decimal = Decimal(str(db_compra.importe_total))
                saldo_actual = saldo_anterior - monto_decimal

                # Determinar categoría según el tipo de items en el detalle
                # Consultar detalles de la compra para ver si son GASTO o PRODUCTO
                from app.infrastructure.database.models import DetalleCompra

                detalles_result = await db.execute(
                    select(DetalleCompra.tipo_item).where(
                        DetalleCompra.compra_id == db_compra.id
                    )
                )
                tipos_items = [row[0] for row in detalles_result.all()]

                # Si todos los items son GASTO → GASTO_SERVICIO
                # Si hay PRODUCTO o mixto → COMPRA_PRODUCTO
                if tipos_items and all(tipo == "GASTO" for tipo in tipos_items):
                    categoria = "GASTO_SERVICIO"
                    concepto = f"Gasto {db_compra.serie}-{db_compra.numero}"
                else:
                    categoria = "COMPRA_PRODUCTO"
                    concepto = f"Compra {db_compra.serie}-{db_compra.numero}"

                # Crear movimiento de caja (EGRESO)
                movimiento = MovimientoCaja(
                    caja_id=compra_data.caja_id,
                    fecha_hora=datetime.now(),
                    tipo_movimiento="EGRESO",
                    concepto=concepto,
                    monto=monto_decimal,
                    saldo_anterior=saldo_anterior,
                    saldo_actual=saldo_actual,
                    compra_id=db_compra.id,
                    categoria_movimiento=categoria,
                )
                db.add(movimiento)

                # Actualizar saldo de la caja
                caja.saldo_actual = saldo_actual
                caja.total_egresos = (
                    caja.total_egresos + monto_decimal
                    if caja.total_egresos
                    else monto_decimal
                )

                await db.flush()

        # Generar asiento contable
        asiento = await AsientoContableService.generar_asiento_compra(
            db=db,
            compra=db_compra,
            usuario_id=current_user.id,
            caja=caja,
        )

        if asiento:
            await db.flush()

        # Guardar todos los cambios en la base de datos (asientos, movimientos, etc.)
        await db.commit()

        detalles_response = []

        return {
            "id": db_compra.id,
            "empresa_id": str(db_compra.empresa_id),
            "sucursal_id": db_compra.sucursal_id,
            "proveedor_id": db_compra.proveedor_id,
            "tipo_comprobante": db_compra.tipo_comprobante,
            "serie": db_compra.serie,
            "numero": db_compra.numero,
            "fecha_emision": db_compra.fecha_emision,
            "importe_total": float(db_compra.importe_total),
            "total_gravado": float(getattr(db_compra, "total_gravado", 0) or 0),
            "total_exonerado": float(getattr(db_compra, "total_exonerado", 0) or 0),
            "total_inafecto": float(getattr(db_compra, "total_inafecto", 0) or 0),
            "total_igv": float(getattr(db_compra, "total_igv", 0) or 0),
            "total_isc": float(getattr(db_compra, "total_isc", 0) or 0),
            "total_icbper": float(getattr(db_compra, "total_icbper", 0) or 0),
            "total_otros_cargos": float(
                getattr(db_compra, "total_otros_cargos", 0) or 0
            ),
            "descuento_global": float(getattr(db_compra, "descuento_global", 0) or 0),
            "total_descuentos": float(getattr(db_compra, "total_descuentos", 0) or 0),
            "moneda": db_compra.moneda,
            "tipo_cambio": float(getattr(db_compra, "tipo_cambio", 1) or 1),
            "forma_pago": db_compra.forma_pago,
            "estado_pago": getattr(db_compra, "estado_pago", "PENDIENTE"),
            "detraccion_aplicable": getattr(db_compra, "detraccion_aplicable", False),
            "monto_detraccion": float(getattr(db_compra, "monto_detraccion", 0) or 0)
            if getattr(db_compra, "monto_detraccion", None)
            else None,
            "retencion_aplicable": getattr(db_compra, "retencion_aplicable", False),
            "monto_retencion": float(getattr(db_compra, "monto_retencion", 0) or 0)
            if getattr(db_compra, "monto_retencion", None)
            else None,
            "estado": db_compra.estado,
            "anulado": getattr(db_compra, "anulado", False),
            "observaciones": getattr(db_compra, "observaciones", None),
            "usuario_id": getattr(db_compra, "usuario_id", None),
            "caja_id": getattr(db_compra, "caja_id", None),
            "created_at": getattr(db_compra, "created_at", None),
            "updated_at": getattr(db_compra, "updated_at", None),
            "asiento_id": getattr(db_compra, "asiento_id", None),
            "detalles": detalles_response,
        }

    except Exception as e:
        import traceback

        traceback.print_exc()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.get("/{compra_id}", response_model=CompraResponse)
async def get_compra(
    compra_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Obtiene una compra por ID.
    """
    compra = await compra_repository.get(db, compra_id)
    if not compra:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Compra no encontrada"
        )

    # Verificar que la compra pertenezca a la empresa del usuario
    if str(compra.empresa_id) != str(current_user.empresa_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tiene permiso para acceder a esta compra",
        )

    return compra


@router.get("/{compra_id}/detalles", response_model=List[DetalleCompraResponse])
async def get_detalles_compra(
    compra_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Obtiene los detalles de una compra.
    """
    compra = await compra_repository.get(db, compra_id)
    if not compra:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Compra no encontrada"
        )

    if str(compra.empresa_id) != str(current_user.empresa_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tiene permiso para acceder a esta compra",
        )

    detalles = await compra_repository.get_detalles(db, compra_id)
    return detalles


@router.put("/{compra_id}", response_model=CompraResponse)
async def update_compra(
    compra_id: int,
    compra_data: CompraUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Actualiza una compra.
    """
    compra = await compra_repository.get(db, compra_id)
    if not compra:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Compra no encontrada"
        )

    if str(compra.empresa_id) != str(current_user.empresa_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tiene permiso para modificar esta compra",
        )

    # No permitir modificar compras anuladas
    if compra.anulado:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No se puede modificar una compra anulada",
        )

    update_data = compra_data.model_dump(exclude_unset=True)
    compra = await compra_repository.update(db, db_obj=compra, obj_in=update_data)
    await db.commit()

    return compra


@router.delete("/{compra_id}", status_code=204)
async def delete_compra(
    compra_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Anula (soft delete) una compra.
    """
    compra = await compra_repository.get(db, compra_id)
    if not compra:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Compra no encontrada"
        )

    if str(compra.empresa_id) != str(current_user.empresa_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tiene permiso para anular esta compra",
        )

    # Verificar que no esté ya anulada
    if compra.anulado:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="La compra ya está anulada"
        )

    # Anular la compra
    from datetime import datetime

    await compra_repository.update(
        db,
        db_obj=compra,
        obj_in={
            "anulado": True,
            "fecha_anulacion": datetime.now(),
            "estado": "ANULADO",
        },
    )
    await db.commit()

    return None


@router.get("/proveedor/{proveedor_id}", response_model=List[CompraListResponse])
async def list_compras_proveedor(
    proveedor_id: int,
    empresa_id: str,
    estado: Optional[str] = None,
    fecha_desde: Optional[str] = None,
    fecha_hasta: Optional[str] = None,
    pagination: PaginationParams = Depends(),
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Lista compras de un proveedor específico.
    """
    # Verificar que el proveedor pertenezca a la empresa
    proveedor = await proveedor_repository.get(db, proveedor_id)
    if not proveedor or str(proveedor.empresa_id) != empresa_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Proveedor no encontrado o no pertenece a la empresa",
        )

    compras = await compra_repository.get_by_empresa(
        db,
        empresa_id=empresa_id,
        skip=(pagination.page - 1) * pagination.limit,
        limit=pagination.limit,
        estado=estado,
        proveedor_id=proveedor_id,
        fecha_desde=fecha_desde,
        fecha_hasta=fecha_hasta,
    )

    return compras


@router.get("/reportes/sunat/registro-compras", response_model=dict)
async def get_registro_compras_sunat(
    empresa_id: str,
    periodo: str = Query(..., description="Periodo en formato YYYYMM (ej: 202401)"),
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Genera el Registro de Compras (Formato 8.1) para SUNAT.

    Este reporte incluye todas las compras del periodo en formato oficial SUNAT
    con las columnas requeridas:
    - Fecha de emisión
    - Tipo de comprobante
    - Serie y número
    - RUC del proveedor
    - Razón social
    - Base imponible
    - IGV
    - Total
    - Detracción (si aplica)
    """
    from datetime import datetime
    from decimal import Decimal

    # Validar periodo
    try:
        year = int(periodo[:4])
        month = int(periodo[4:])
        if not (1 <= month <= 12):
            raise ValueError
    except (ValueError, IndexError):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Periodo inválido. Use formato YYYYMM (ej: 202401)",
        )

    # Convertir RUC a UUID si es necesario
    if len(empresa_id) == 11 and empresa_id.isdigit():
        from sqlalchemy import select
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

    # Calcular fechas del periodo
    fecha_desde = f"{year}-{month:02d}-01"
    if month == 12:
        fecha_hasta = f"{year + 1}-01-01"
    else:
        fecha_hasta = f"{year}-{month + 1:02d}-01"

    # Obtener compras del periodo
    compras = await compra_repository.get_by_empresa(
        db,
        empresa_id=empresa_id,
        fecha_desde=fecha_desde,
        fecha_hasta=fecha_hasta,
        skip=0,
        limit=10000,  # Sin límite práctico para reportes
    )

    # Mapear a formato SUNAT 8.1
    registros = []
    total_base = Decimal("0")
    total_igv = Decimal("0")
    total_total = Decimal("0")

    for compra in compras:
        # Calcular base e IGV
        total_linea = Decimal(str(compra.total)) if compra.total else Decimal("0")
        igv_linea = total_linea * Decimal("0.18") / Decimal("1.18")
        base_linea = total_linea - igv_linea

        total_base += base_linea
        total_igv += igv_linea
        total_total += total_linea

        registro = {
            "periodo": periodo,
            "cuo": f"{compra.id:010d}",  # Código Único de Operación
            "correlativo": f"{compra.id:05d}",
            "fecha_emision": compra.fecha_emision.strftime("%d/%m/%Y")
            if compra.fecha_emision
            else "",
            "fecha_vencimiento": compra.fecha_vencimiento.strftime("%d/%m/%Y")
            if compra.fecha_vencimiento
            else "",
            "tipo_comprobante": compra.tipo_comprobante or "01",
            "serie": compra.serie or "",
            "numero": compra.numero or "",
            "tipo_documento_proveedor": "6",  # RUC
            "numero_documento_proveedor": compra.proveedor.ruc
            if compra.proveedor
            else "",
            "razon_social_proveedor": compra.razon_social_proveedor or "",
            "base_imponible": float(base_linea.quantize(Decimal("0.01"))),
            "igv": float(igv_linea.quantize(Decimal("0.01"))),
            "total": float(total_linea.quantize(Decimal("0.01"))),
            "moneda": compra.moneda or "PEN",
            "tipo_cambio": float(compra.tipo_cambio) if compra.tipo_cambio else 1.0,
            "detraccion": float(compra.monto_detraccion)
            if compra.monto_detraccion
            else 0.0,
            "estado": "1" if not compra.anulado else "9",  # 1=Normal, 9=Anulado
        }
        registros.append(registro)

    return {
        "success": True,
        "periodo": periodo,
        "empresa_id": empresa_id,
        "cantidad_registros": len(registros),
        "totales": {
            "base_imponible": float(total_base.quantize(Decimal("0.01"))),
            "igv": float(total_igv.quantize(Decimal("0.01"))),
            "total": float(total_total.quantize(Decimal("0.01"))),
        },
        "registros": registros,
        "formato": "8.1 - Registro de Compras SUNAT",
    }


@router.get("/reportes/sunat/registro-compras/exportar")
async def export_registro_compras_sunat(
    empresa_id: str,
    periodo: str = Query(..., description="Periodo en formato YYYYMM (ej: 202401)"),
    formato: str = Query("txt", description="Formato de exportación: txt, csv, excel"),
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Exporta el Registro de Compras (8.1) en formato para SUNAT.

    Genera archivo TXT con formato PIPE (|) delimitado listo para PDT.
    """
    from datetime import datetime
    from decimal import Decimal
    from fastapi.responses import PlainTextResponse

    # Obtener datos
    reporte = await get_registro_compras_sunat(empresa_id, periodo, db, current_user)

    if formato.lower() == "txt":
        # Generar formato TXT para SUNAT (PDT)
        lineas = []
        for reg in reporte["registros"]:
            linea = (
                f"{reg['periodo']}|"
                f"{reg['cuo']}|"
                f"{reg['correlativo']}|"
                f"{reg['fecha_emision']}|"
                f"{reg['fecha_vencimiento']}|"
                f"{reg['tipo_comprobante']}|"
                f"{reg['serie']}|"
                f"{reg['numero']}|"
                f"{reg['tipo_documento_proveedor']}|"
                f"{reg['numero_documento_proveedor']}|"
                f"{reg['razon_social_proveedor']}|"
                f"{reg['base_imponible']:.2f}|"
                f"{reg['igv']:.2f}|"
                f"{reg['total']:.2f}|"
                f"{reg['moneda']}|"
                f"{reg['tipo_cambio']:.3f}|"
                f"{reg['detraccion']:.2f}|"
                f"{reg['estado']}"
            )
            lineas.append(linea)

        contenido = "\n".join(lineas)

        return PlainTextResponse(
            content=contenido,
            media_type="text/plain",
            headers={
                "Content-Disposition": f"attachment; filename=RC_{periodo}_{empresa_id[:8]}.txt"
            },
        )

    elif formato.lower() in ["csv", "excel"]:
        # Para CSV/Excel, devolver JSON que el frontend procesará
        return reporte

    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Formato no soportado. Use: txt, csv, excel",
        )


@router.post("/{compra_id}/pagar")
async def registrar_pago_compra(
    compra_id: int,
    pago_request: dict = Body(...),
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Registra un pago parcial/total de una compra a crédito.

    Ejemplo de request:
    {
        "monto": 100.50,
        "caja_id": 1,
        "referencia": "TRF-001",
        "fecha_pago": "2025-02-09"
    }
    """
    # Verificar que la compra existe
    compra = await compra_repository.get(db, compra_id)
    if not compra:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Compra no encontrada"
        )

    if str(compra.empresa_id) != str(current_user.empresa_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tienes permisos para registrar pagos en esta compra",
        )

    # Validar monto
    monto = pago_request.get("monto")
    if monto is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Monto de pago no proporcionado",
        )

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

    # Obtener caja
    caja_id = pago_request.get("caja_id")
    if not caja_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Debe especificar una caja para el pago",
        )

    caja_result = await db.execute(select(Caja).where(Caja.id == caja_id))
    caja = caja_result.scalar_one_or_none()

    if not caja:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Caja no encontrada",
        )

    if caja.estado != "ABIERTA":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="La caja debe estar abierta para registrar pagos",
        )

    # Calcular saldos para el movimiento de caja
    saldo_anterior = caja.saldo_actual
    saldo_actual = saldo_anterior - monto_decimal

    # Crear movimiento de caja (EGRESO)
    movimiento = MovimientoCaja(
        caja_id=caja_id,
        fecha_hora=datetime.now(),
        tipo_movimiento="EGRESO",
        concepto=f"Pago compra {compra.serie}-{compra.numero}",
        monto=monto_decimal,
        saldo_anterior=saldo_anterior,
        saldo_actual=saldo_actual,
    )
    db.add(movimiento)

    # Actualizar saldo de la caja
    caja.saldo_actual = saldo_actual
    caja.total_egresos = (
        caja.total_egresos + monto_decimal if caja.total_egresos else monto_decimal
    )

    # Generar asiento contable de pago a proveedor
    asiento = await AsientoContableService.generar_asiento_pago_proveedor(
        db=db,
        compra=compra,
        caja=caja,
        monto=monto_decimal,
        usuario_id=current_user.id,
    )

    if asiento:
        await db.flush()

    await db.commit()

    return {
        "success": True,
        "message": "Pago registrado correctamente",
        "data": {
            "compra_id": compra.id,
            "monto": float(monto),
            "caja_id": caja_id,
        },
    }
