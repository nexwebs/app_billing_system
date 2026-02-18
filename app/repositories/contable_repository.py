"""
Repositories para Entidades Contables
Patrón Repository para acceso a datos contables
"""

from typing import Optional, List
from decimal import Decimal
from datetime import date
from uuid import UUID

from sqlalchemy import select, and_, or_, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.database.models import (
    PlanCuenta,
    CuentaDefecto,
    EjercicioFiscal,
    PeriodoContable,
    AsientoContable,
    AsientoLinea,
)
from app.repositories.base import BaseRepository


# =============================================================================
# PLAN DE CUENTAS REPOSITORY
# =============================================================================


class PlanCuentaRepository(BaseRepository[PlanCuenta]):
    """Repository para Plan de Cuentas Contables"""

    def __init__(self):
        super().__init__(PlanCuenta)

    async def get_by_codigo(
        self, db: AsyncSession, empresa_id: UUID, codigo: str
    ) -> Optional[PlanCuenta]:
        """Busca cuenta por código y empresa"""
        result = await db.execute(
            select(PlanCuenta).where(
                and_(PlanCuenta.empresa_id == empresa_id, PlanCuenta.codigo == codigo)
            )
        )
        return result.scalar_one_or_none()

    async def get_by_empresa(
        self,
        db: AsyncSession,
        empresa_id: UUID,
        skip: int = 0,
        limit: int = 100,
        tipo_cuenta: Optional[str] = None,
        nivel: Optional[int] = None,
        solo_transaccionales: bool = False,
        activo: Optional[bool] = True,
    ) -> List[PlanCuenta]:
        """Obtiene cuentas de una empresa con filtros"""
        query = select(PlanCuenta).where(PlanCuenta.empresa_id == empresa_id)

        if activo is not None:
            query = query.where(PlanCuenta.activo == activo)
        if tipo_cuenta:
            query = query.where(PlanCuenta.tipo_cuenta == tipo_cuenta)
        if nivel:
            query = query.where(PlanCuenta.nivel == nivel)
        if solo_transaccionales:
            query = query.where(PlanCuenta.es_transaccional == True)

        query = query.order_by(PlanCuenta.codigo).offset(skip).limit(limit)
        result = await db.execute(query)
        return result.scalars().all()

    async def get_cuentas_transaccionales(
        self, db: AsyncSession, empresa_id: UUID
    ) -> List[PlanCuenta]:
        """Obtiene solo cuentas de último nivel (que permiten movimientos)"""
        result = await db.execute(
            select(PlanCuenta)
            .where(
                and_(
                    PlanCuenta.empresa_id == empresa_id,
                    PlanCuenta.es_transaccional == True,
                    PlanCuenta.activo == True,
                )
            )
            .order_by(PlanCuenta.codigo)
        )
        return result.scalars().all()

    async def get_hijos(
        self, db: AsyncSession, empresa_id: UUID, codigo_padre: str
    ) -> List[PlanCuenta]:
        """Obtiene cuentas hijas de un código padre"""
        result = await db.execute(
            select(PlanCuenta)
            .where(
                and_(
                    PlanCuenta.empresa_id == empresa_id,
                    PlanCuenta.codigo_padre == codigo_padre,
                )
            )
            .order_by(PlanCuenta.codigo)
        )
        return result.scalars().all()

    async def search(
        self,
        db: AsyncSession,
        empresa_id: UUID,
        query: str,
        skip: int = 0,
        limit: int = 50,
    ) -> List[PlanCuenta]:
        """Busca cuentas por código o nombre"""
        search_pattern = f"%{query}%"
        result = await db.execute(
            select(PlanCuenta)
            .where(
                and_(
                    PlanCuenta.empresa_id == empresa_id,
                    or_(
                        PlanCuenta.codigo.ilike(search_pattern),
                        PlanCuenta.nombre.ilike(search_pattern),
                    ),
                )
            )
            .order_by(PlanCuenta.codigo)
            .offset(skip)
            .limit(limit)
        )
        return result.scalars().all()

    async def codigo_exists(
        self, db: AsyncSession, empresa_id: UUID, codigo: str
    ) -> bool:
        """Verifica si un código de cuenta ya existe"""
        result = await db.execute(
            select(func.count(PlanCuenta.id)).where(
                and_(PlanCuenta.empresa_id == empresa_id, PlanCuenta.codigo == codigo)
            )
        )
        return result.scalar() > 0

    async def get_cuentas_especiales(
        self,
        db: AsyncSession,
        empresa_id: UUID,
        es_efectivo: bool = False,
        es_banco: bool = False,
        es_cliente: bool = False,
        es_proveedor: bool = False,
    ) -> List[PlanCuenta]:
        """Obtiene cuentas con flags especiales"""
        query = select(PlanCuenta).where(
            and_(PlanCuenta.empresa_id == empresa_id, PlanCuenta.activo == True)
        )

        if es_efectivo:
            query = query.where(PlanCuenta.es_efectivo == True)
        if es_banco:
            query = query.where(PlanCuenta.es_banco == True)
        if es_cliente:
            query = query.where(PlanCuenta.es_cliente == True)
        if es_proveedor:
            query = query.where(PlanCuenta.es_proveedor == True)

        result = await db.execute(query.order_by(PlanCuenta.codigo))
        return result.scalars().all()


# =============================================================================
# CUENTAS POR DEFECTO REPOSITORY
# =============================================================================


class CuentaDefectoRepository(BaseRepository[CuentaDefecto]):
    """Repository para Cuentas por Defecto"""

    def __init__(self):
        super().__init__(CuentaDefecto)

    async def get_by_empresa(
        self, db: AsyncSession, empresa_id: UUID
    ) -> Optional[CuentaDefecto]:
        """Obtiene las cuentas por defecto de una empresa"""
        result = await db.execute(
            select(CuentaDefecto).where(CuentaDefecto.empresa_id == empresa_id)
        )
        return result.scalar_one_or_none()

    async def get_or_create(self, db: AsyncSession, empresa_id: UUID) -> CuentaDefecto:
        """Obtiene o crea las cuentas por defecto"""
        cuenta_defecto = await self.get_by_empresa(db, empresa_id)
        if not cuenta_defecto:
            cuenta_defecto = CuentaDefecto(empresa_id=empresa_id)
            db.add(cuenta_defecto)
            await db.flush()
            await db.refresh(cuenta_defecto)
        return cuenta_defecto


# =============================================================================
# EJERCICIOS FISCALES REPOSITORY
# =============================================================================


class EjercicioFiscalRepository(BaseRepository[EjercicioFiscal]):
    """Repository para Ejercicios Fiscales"""

    def __init__(self):
        super().__init__(EjercicioFiscal)

    async def get_by_anio(
        self, db: AsyncSession, empresa_id: UUID, anio: int
    ) -> Optional[EjercicioFiscal]:
        """Busca ejercicio fiscal por año"""
        result = await db.execute(
            select(EjercicioFiscal).where(
                and_(
                    EjercicioFiscal.empresa_id == empresa_id,
                    EjercicioFiscal.anio == anio,
                )
            )
        )
        return result.scalar_one_or_none()

    async def get_by_empresa(
        self, db: AsyncSession, empresa_id: UUID, skip: int = 0, limit: int = 10
    ) -> List[EjercicioFiscal]:
        """Obtiene ejercicios fiscales de una empresa"""
        result = await db.execute(
            select(EjercicioFiscal)
            .where(EjercicioFiscal.empresa_id == empresa_id)
            .order_by(EjercicioFiscal.anio.desc())
            .offset(skip)
            .limit(limit)
        )
        return result.scalars().all()

    async def get_abiertos(
        self, db: AsyncSession, empresa_id: UUID
    ) -> List[EjercicioFiscal]:
        """Obtiene ejercicios fiscales abiertos"""
        result = await db.execute(
            select(EjercicioFiscal)
            .where(
                and_(
                    EjercicioFiscal.empresa_id == empresa_id,
                    EjercicioFiscal.estado == "ABIERTO",
                )
            )
            .order_by(EjercicioFiscal.anio.desc())
        )
        return result.scalars().all()


# =============================================================================
# PERIODOS CONTABLES REPOSITORY
# =============================================================================


class PeriodoContableRepository(BaseRepository[PeriodoContable]):
    """Repository para Períodos Contables"""

    def __init__(self):
        super().__init__(PeriodoContable)

    async def get_by_periodo(
        self, db: AsyncSession, empresa_id: UUID, anio: int, mes: int
    ) -> Optional[PeriodoContable]:
        """Busca período por año y mes"""
        result = await db.execute(
            select(PeriodoContable).where(
                and_(
                    PeriodoContable.empresa_id == empresa_id,
                    PeriodoContable.anio == anio,
                    PeriodoContable.mes == mes,
                )
            )
        )
        return result.scalar_one_or_none()

    async def get_by_ejercicio(
        self, db: AsyncSession, ejercicio_id: int
    ) -> List[PeriodoContable]:
        """Obtiene períodos de un ejercicio fiscal"""
        result = await db.execute(
            select(PeriodoContable)
            .where(PeriodoContable.ejercicio_id == ejercicio_id)
            .order_by(PeriodoContable.mes)
        )
        return result.scalars().all()

    async def get_abiertos(
        self, db: AsyncSession, empresa_id: UUID
    ) -> List[PeriodoContable]:
        """Obtiene períodos contables abiertos"""
        result = await db.execute(
            select(PeriodoContable)
            .where(
                and_(
                    PeriodoContable.empresa_id == empresa_id,
                    PeriodoContable.estado == "ABIERTO",
                )
            )
            .order_by(PeriodoContable.anio.desc(), PeriodoContable.mes.desc())
        )
        return result.scalars().all()

    async def get_periodo_actual(
        self, db: AsyncSession, empresa_id: UUID
    ) -> Optional[PeriodoContable]:
        """Obtiene el período contable actual (basado en fecha del sistema)"""
        today = date.today()
        return await self.get_by_periodo(db, empresa_id, today.year, today.month)


# =============================================================================
# ASIENTOS CONTABLES REPOSITORY
# =============================================================================


class AsientoContableRepository(BaseRepository[AsientoContable]):
    """Repository para Asientos Contables"""

    def __init__(self):
        super().__init__(AsientoContable)

    async def get_by_numero(
        self, db: AsyncSession, empresa_id: UUID, numero_asiento: str
    ) -> Optional[AsientoContable]:
        """Busca asiento por número"""
        result = await db.execute(
            select(AsientoContable).where(
                and_(
                    AsientoContable.empresa_id == empresa_id,
                    AsientoContable.numero_asiento == numero_asiento,
                )
            )
        )
        return result.scalar_one_or_none()

    async def get_by_periodo(
        self,
        db: AsyncSession,
        periodo_id: int,
        skip: int = 0,
        limit: int = 100,
        estado: Optional[str] = None,
    ) -> List[AsientoContable]:
        """Obtiene asientos de un período"""
        query = select(AsientoContable).where(AsientoContable.periodo_id == periodo_id)

        if estado:
            query = query.where(AsientoContable.estado == estado)

        query = query.order_by(AsientoContable.fecha_contable.desc())
        query = query.offset(skip).limit(limit)

        result = await db.execute(query)
        return result.scalars().all()

    async def get_by_origen(
        self, db: AsyncSession, empresa_id: UUID, origen: str, documento_origen_id: int
    ) -> Optional[AsientoContable]:
        """Busca asiento por documento origen (venta, compra, etc.)"""
        result = await db.execute(
            select(AsientoContable).where(
                and_(
                    AsientoContable.empresa_id == empresa_id,
                    AsientoContable.origen == origen,
                    AsientoContable.documento_origen_id == documento_origen_id,
                )
            )
        )
        return result.scalar_one_or_none()

    async def get_lineas(self, db: AsyncSession, asiento_id: int) -> List[AsientoLinea]:
        """Obtiene las líneas de un asiento"""
        result = await db.execute(
            select(AsientoLinea)
            .where(AsientoLinea.asiento_id == asiento_id)
            .order_by(AsientoLinea.linea)
        )
        return result.scalars().all()

    async def create_with_lineas(
        self, db: AsyncSession, asiento_data: dict, lineas_data: List[dict]
    ) -> AsientoContable:
        """Crea un asiento con sus líneas"""
        # Crear asiento
        asiento = AsientoContable(**asiento_data)
        db.add(asiento)
        await db.flush()
        await db.refresh(asiento)

        # Crear líneas
        for linea_data in lineas_data:
            linea_data["asiento_id"] = asiento.id
            linea = AsientoLinea(**linea_data)
            db.add(linea)

        await db.flush()
        return asiento

    async def anular(
        self, db: AsyncSession, asiento_id: int, anulado_por: int, motivo: str
    ) -> bool:
        """Anula un asiento contable"""
        asiento = await self.get(db, asiento_id)
        if not asiento:
            return False

        asiento.estado = "ANULADO"
        asiento.anulado = True
        asiento.anulado_por = anulado_por
        asiento.motivo_anulacion = motivo

        await db.flush()
        return True

    async def aprobar(
        self, db: AsyncSession, asiento_id: int, aprobado_por: int
    ) -> bool:
        """Aprueba un asiento contable"""
        from datetime import datetime

        asiento = await self.get(db, asiento_id)
        if not asiento:
            return False

        asiento.estado = "APROBADO"
        asiento.approved_by = aprobado_por
        asiento.fecha_aprobacion = datetime.now()

        await db.flush()
        return True

    async def get_totales_periodo(self, db: AsyncSession, periodo_id: int) -> tuple:
        """Obtiene totales de debe y haber de un período"""
        result = await db.execute(
            select(
                func.sum(AsientoContable.total_debe),
                func.sum(AsientoContable.total_haber),
            ).where(
                and_(
                    AsientoContable.periodo_id == periodo_id,
                    AsientoContable.estado != "ANULADO",
                )
            )
        )
        return result.fetchone()


# =============================================================================
# INSTANCIAS SINGLETON
# =============================================================================

plan_cuenta_repository = PlanCuentaRepository()
cuenta_defecto_repository = CuentaDefectoRepository()
ejercicio_fiscal_repository = EjercicioFiscalRepository()
periodo_contable_repository = PeriodoContableRepository()
asiento_contable_repository = AsientoContableRepository()
