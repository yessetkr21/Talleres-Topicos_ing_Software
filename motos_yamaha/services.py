from typing import Dict, Any, Optional
from decimal import Decimal
from django.db import transaction
from django.core.exceptions import ValidationError

from motos_yamaha.domain.pago_builder import PagoBuilder
from motos_yamaha.infra.pasarela_factory import PasarelaFactory, IPasarelaPago


class PagoService:
    def __init__(self, tipo_pasarela: Optional[str] = None):
        self.pasarela: IPasarelaPago = PasarelaFactory.crear(tipo_pasarela)
    
    def procesar_pago(self, datos: Dict[str, Any]) -> Dict[str, Any]:
        try:
            precio = datos['precio']
            if not isinstance(precio, Decimal):
                precio = Decimal(str(precio))
            
            pago = (PagoBuilder()
                    .para_cliente(datos['cliente_id'])
                    .de_moto(datos['moto_id'], precio)
                    .con_metodo(datos['metodo_pago'])
                    .en_cuotas(datos.get('cuotas', 1))
                    .con_seguro(datos.get('incluir_seguro', False))
                    .build())
            
            
            
            pago_data = {
                'cliente_id': pago.cliente_id,
                'moto_id': pago.moto_id,
                'monto_base': float(pago.monto_base),
                'iva': float(pago.iva),
                'seguro': float(pago.seguro),
                'monto_total': float(pago.monto_total),
                'metodo_pago': pago.metodo_pago,
                'cuotas': pago.cuotas,
                'cuota_mensual': float(pago.cuota_mensual)
            }
            
            resultado = self.pasarela.procesar_pago(pago_data)
            
            with transaction.atomic():
                if resultado.get('exito'):
                    pago.estado = 'APROBADO'
                    pago.transaccion_id = resultado.get('transaccion_id', '')
                    pago.codigo_autorizacion = resultado.get('codigo_autorizacion', '')
                else:
                    pago.estado = 'RECHAZADO'
                    pago.transaccion_id = resultado.get('transaccion_id', '')
                pago.save()
            
            return {
                'exito': resultado.get('exito', False),
                'pago_id': pago.id,
                'transaccion_id': pago.transaccion_id,
                'mensaje': resultado.get('mensaje', 'Procesado'),
                'total': float(pago.monto_total),
                'metodo_pago': pago.metodo_pago,
                'cuotas': pago.cuotas,
                'cuota_mensual': float(pago.cuota_mensual),
                'pasarela': resultado.get('pasarela', self.pasarela.obtener_nombre()),
                'codigo_autorizacion': pago.codigo_autorizacion,
                'url_banco': resultado.get('url_banco'),
                'qr_code': resultado.get('qr_code')
            }
        except ValidationError as e:
            return {
                'exito': False,
                'mensaje': f'Error de validación: {str(e)}',
                'error_tipo': 'ValidationError'
            }
        except Exception as e:
            return {
                'exito': False,
                'mensaje': f'Error al procesar pago: {str(e)}',
                'error_tipo': type(e).__name__
            }
    
    def consultar_estado(self, transaccion_id: str) -> Dict[str, Any]:
        try:
            resultado = self.pasarela.verificar_estado(transaccion_id)
            from motos_yamaha.models import Pago
            try:
                pago = Pago.objects.get(transaccion_id=transaccion_id)
                estado_actual = resultado.get('estado', '').upper()
                if estado_actual in ['APROBADO', 'RECHAZADO'] and pago.estado != estado_actual:
                    pago.estado = estado_actual
                    pago.save(update_fields=['estado'])
            except Pago.DoesNotExist:
                pass
            return resultado
        except Exception as e:
            return {
                'error': str(e),
                'mensaje': 'Error al consultar estado de transacción'
            }
    
    def obtener_pago_por_id(self, pago_id: int) -> Optional[Dict[str, Any]]:
        try:
            from motos_yamaha.models import Pago
            pago = Pago.objects.get(id=pago_id)
            return {
                'id': pago.id,
                'cliente_id': pago.cliente_id,
                'moto_id': pago.moto_id,
                'monto_base': float(pago.monto_base),
                'iva': float(pago.iva),
                'seguro': float(pago.seguro),
                'monto_total': float(pago.monto_total),
                'metodo_pago': pago.metodo_pago,
                'cuotas': pago.cuotas,
                'cuota_mensual': float(pago.cuota_mensual),
                'estado': pago.estado,
                'transaccion_id': pago.transaccion_id,
                'codigo_autorizacion': pago.codigo_autorizacion,
                'fecha_creacion': pago.fecha_creacion.isoformat()
            }
        except:
            return None
    
    def listar_pagos_cliente(self, cliente_id: int) -> list:
        from motos_yamaha.models import Pago
        pagos = Pago.objects.filter(cliente_id=cliente_id).order_by('-fecha_creacion')
        return [
            {
                'id': p.id,
                'moto_id': p.moto_id,
                'monto_total': float(p.monto_total),
                'metodo_pago': p.metodo_pago,
                'estado': p.estado,
                'fecha_creacion': p.fecha_creacion.isoformat()
            }
            for p in pagos
        ]
