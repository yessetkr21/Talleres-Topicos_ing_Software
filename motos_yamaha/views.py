from django.views.generic import View
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from django.core.exceptions import ValidationError
from decimal import Decimal, InvalidOperation
import json

from motos_yamaha.services import PagoService


@method_decorator(csrf_exempt, name='dispatch')
class CrearPago(View):
    def post(self, request):
        try:
            datos = json.loads(request.body)
            servicio_pagos = PagoService(tipo_pasarela=datos.get('tipo_pasarela'))
            resultado = servicio_pagos.procesar_pago({
                'cliente_id': datos['cliente_id'],
                'moto_id': datos['moto_id'],
                'precio': Decimal(datos['precio']),
                'metodo_pago': datos['metodo_pago'],
                'cuotas': datos.get('cuotas', 1),
                'incluir_seguro': datos.get('incluir_seguro', False)
            })
            codigo_http = 200 if resultado['exito'] else 400
            return JsonResponse(resultado, status=codigo_http)
        except (KeyError, InvalidOperation, json.JSONDecodeError) as error:
            return JsonResponse({'exito': False, 'mensaje': f'Datos invalidos: {str(error)}'}, status=400)


@method_decorator(csrf_exempt, name='dispatch')
class ConsultarEstado(View):
    def get(self, request, transaccion_id):
        servicio_pagos = PagoService()
        resultado = servicio_pagos.consultar_estado(transaccion_id)
        return JsonResponse(resultado)


@method_decorator(csrf_exempt, name='dispatch')
class ObtenerPago(View):
    def get(self, request, pago_id):
        servicio_pagos = PagoService()
        resultado = servicio_pagos.obtener_pago_por_id(pago_id)
        if resultado:
            return JsonResponse(resultado)
        else:
            return JsonResponse({'error': 'Pago no encontrado'}, status=404)


@method_decorator(csrf_exempt, name='dispatch')
class ListarPagosCliente(View):
    def get(self, request, cliente_id):
        servicio_pagos = PagoService()
        pagos = servicio_pagos.listar_pagos_cliente(cliente_id)
        return JsonResponse({'pagos': pagos, 'total': len(pagos)})


class VerificarServicio(View):
    def get(self, request):
        return JsonResponse({
            'estado': 'ok',
            'servicio': 'Pagos Motos Yamaha',
            'version': '1.0.0'
        })
