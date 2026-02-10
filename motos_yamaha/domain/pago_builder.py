from decimal import Decimal
from typing import Optional
from django.core.exceptions import ValidationError


class PagoBuilder:
    def __init__(self):
        self._cliente_id: Optional[int] = None
        self._moto_id: Optional[int] = None
        self._monto_base: Optional[Decimal] = None
        self._metodo_pago: Optional[str] = None
        self._cuotas: int = 1
        self._seguro: bool = False
        
    def para_cliente(self, cliente_id: int) -> 'PagoBuilder':
        if not cliente_id or cliente_id <= 0:
            raise ValidationError('El ID del cliente debe ser mayor a cero')
        self._cliente_id = cliente_id
        return self
    
    def de_moto(self, moto_id: int, precio: Decimal) -> 'PagoBuilder':
        if not moto_id or moto_id <= 0:
            raise ValidationError('El ID de la moto debe ser mayor a cero')
        if not isinstance(precio, Decimal):
            precio = Decimal(str(precio))
        if precio <= 0:
            raise ValidationError('El precio debe ser mayor a cero')
        if precio > Decimal('500000000'):
            raise ValidationError('El precio excede el límite permitido')
        self._moto_id = moto_id
        self._monto_base = precio
        return self
    
    def con_metodo(self, metodo: str) -> 'PagoBuilder':
        metodos_validos = ['PSE', 'TARJETA', 'NEQUI', 'EFECTY', 'DAVIPLATA']
        metodo_upper = metodo.upper().strip()
        if metodo_upper not in metodos_validos:
            raise ValidationError(f'Método de pago inválido. Métodos aceptados: {", ".join(metodos_validos)}')
        self._metodo_pago = metodo_upper
        return self
    
    def en_cuotas(self, num_cuotas: int) -> 'PagoBuilder':
        if not isinstance(num_cuotas, int):
            raise ValidationError('El número de cuotas debe ser un entero')
        if num_cuotas < 1:
            raise ValidationError('Debe haber al menos 1 cuota')
        if num_cuotas > 60:
            raise ValidationError('El número máximo de cuotas es 60')
        self._cuotas = num_cuotas
        return self
    
    def con_seguro(self, incluir: bool = True) -> 'PagoBuilder':
        self._seguro = incluir
        return self
    
    def _calcular_totales(self) -> dict:
        iva = self._monto_base * Decimal('0.19')
        seguro = self._monto_base * Decimal('0.03') if self._seguro else Decimal('0.00')
        total = self._monto_base + iva + seguro
        cuota_mensual = total / self._cuotas if self._cuotas > 1 else total
        return {
            'subtotal': self._monto_base,
            'iva': iva,
            'seguro': seguro,
            'total': total,
            'cuota_mensual': cuota_mensual
        }
    
    def _validar_datos_completos(self) -> None:
        campos_faltantes = []
        if self._cliente_id is None:
            campos_faltantes.append('cliente_id')
        if self._moto_id is None:
            campos_faltantes.append('moto_id')
        if self._monto_base is None:
            campos_faltantes.append('monto_base')
        if self._metodo_pago is None:
            campos_faltantes.append('metodo_pago')
        if campos_faltantes:
            raise ValidationError(f'Faltan datos requeridos para crear el pago: {", ".join(campos_faltantes)}')
    
    def build(self):
        self._validar_datos_completos()
        totales = self._calcular_totales()
        from motos_yamaha.models import Pago
        pago = Pago(
            cliente_id=self._cliente_id,
            moto_id=self._moto_id,
            monto_base=totales['subtotal'],
            iva=totales['iva'],
            seguro=totales['seguro'],
            monto_total=totales['total'],
            metodo_pago=self._metodo_pago,
            cuotas=self._cuotas,
            cuota_mensual=totales['cuota_mensual'],
            estado='PENDIENTE'
        )
        pago.full_clean()
        return pago
    
    def reset(self) -> 'PagoBuilder':
        self.__init__()
        return self
