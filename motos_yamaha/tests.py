import unittest
from decimal import Decimal
from django.test import TestCase
from django.core.exceptions import ValidationError

from motos_yamaha.domain.pago_builder import PagoBuilder
from motos_yamaha.infra.pasarela_factory import PasarelaFactory, PasarelaSimulada
from motos_yamaha.services import PagoService
from motos_yamaha.models import Pago


class PagoBuilderTest(TestCase):
    def test_construccion_exitosa(self):
        pago = (PagoBuilder()
                .para_cliente(1)
                .de_moto(1, Decimal('10000000'))
                .con_metodo('PSE')
                .en_cuotas(1)
                .con_seguro(False)
                .build())
        self.assertEqual(pago.cliente_id, 1)
        self.assertEqual(pago.moto_id, 1)
        self.assertEqual(pago.monto_base, Decimal('10000000'))
        self.assertEqual(pago.metodo_pago, 'PSE')
        self.assertEqual(pago.cuotas, 1)
        self.assertEqual(pago.iva, Decimal('1900000.00'))
        self.assertEqual(pago.monto_total, Decimal('11900000.00'))
    
    def test_calculo_con_seguro(self):
        pago = (PagoBuilder()
                .para_cliente(1)
                .de_moto(1, Decimal('10000000'))
                .con_metodo('PSE')
                .con_seguro(True)
                .build())
        self.assertEqual(pago.seguro, Decimal('300000.00'))
        self.assertEqual(pago.monto_total, Decimal('12200000.00'))
    
    def test_validacion_precio_negativo(self):
        with self.assertRaises(ValidationError):
            (PagoBuilder()
             .para_cliente(1)
             .de_moto(1, Decimal('-1000'))
             .build())
    
    def test_validacion_cliente_invalido(self):
        with self.assertRaises(ValidationError):
            (PagoBuilder()
             .para_cliente(0)
             .de_moto(1, Decimal('10000000'))
             .build())
    
    def test_validacion_metodo_pago_invalido(self):
        with self.assertRaises(ValidationError):
            (PagoBuilder()
             .para_cliente(1)
             .de_moto(1, Decimal('10000000'))
             .con_metodo('BITCOIN')
             .build())
    
    def test_validacion_cuotas_invalidas(self):
        with self.assertRaises(ValidationError):
            (PagoBuilder()
             .para_cliente(1)
             .de_moto(1, Decimal('10000000'))
             .con_metodo('PSE')
             .en_cuotas(100)
             .build())
    
    def test_datos_incompletos(self):
        with self.assertRaises(ValidationError):
            (PagoBuilder()
             .para_cliente(1)
             .build())


class PasarelaFactoryTest(TestCase):
    def test_crear_pasarela_simulada(self):
        pasarela = PasarelaFactory.crear('simulada')
        self.assertIsInstance(pasarela, PasarelaSimulada)
    
    def test_crear_pasarela_por_defecto(self):
        pasarela = PasarelaFactory.crear()
        self.assertIsInstance(pasarela, PasarelaSimulada)
    
    def test_tipo_invalido(self):
        with self.assertRaises(ValueError):
            PasarelaFactory.crear('paypal')


class PagoServiceTest(TestCase):
    def test_procesar_pago_exitoso(self):
        servicio = PagoService(tipo_pasarela='simulada')
        resultado = servicio.procesar_pago({
            'cliente_id': 1,
            'moto_id': 1,
            'precio': Decimal('10000000'),
            'metodo_pago': 'PSE',
            'cuotas': 1,
            'incluir_seguro': False
        })
        self.assertTrue(resultado.get('exito'))
        self.assertIn('pago_id', resultado)
        self.assertIn('transaccion_id', resultado)
        self.assertEqual(resultado['total'], 11900000.00)
    
    def test_pago_guardado_en_bd(self):
        servicio = PagoService(tipo_pasarela='simulada')
        resultado = servicio.procesar_pago({
            'cliente_id': 1,
            'moto_id': 1,
            'precio': Decimal('10000000'),
            'metodo_pago': 'PSE',
            'cuotas': 1,
            'incluir_seguro': False
        })
        pago_id = resultado['pago_id']
        pago = Pago.objects.get(id=pago_id)
        self.assertEqual(pago.cliente_id, 1)
        self.assertEqual(pago.moto_id, 1)
        self.assertIn(pago.estado, ['APROBADO', 'RECHAZADO'])
    
    def test_obtener_pago_por_id(self):
        servicio = PagoService(tipo_pasarela='simulada')
        resultado = servicio.procesar_pago({
            'cliente_id': 1,
            'moto_id': 1,
            'precio': Decimal('10000000'),
            'metodo_pago': 'PSE',
            'cuotas': 1,
            'incluir_seguro': False
        })
        pago_id = resultado['pago_id']
        pago_obtenido = servicio.obtener_pago_por_id(pago_id)
        self.assertIsNotNone(pago_obtenido)
        self.assertEqual(pago_obtenido['id'], pago_id)
    
    def test_listar_pagos_cliente(self):
        servicio = PagoService(tipo_pasarela='simulada')
        for i in range(3):
            servicio.procesar_pago({
                'cliente_id': 123,
                'moto_id': i + 1,
                'precio': Decimal('10000000'),
                'metodo_pago': 'PSE',
                'cuotas': 1,
                'incluir_seguro': False
            })
        pagos = servicio.listar_pagos_cliente(123)
        self.assertEqual(len(pagos), 3)


class IntegracionCompletaTest(TestCase):
    def test_flujo_completo(self):
        servicio = PagoService(tipo_pasarela='simulada')
        resultado = servicio.procesar_pago({
            'cliente_id': 999,
            'moto_id': 777,
            'precio': Decimal('35000000'),
            'metodo_pago': 'NEQUI',
            'cuotas': 12,
            'incluir_seguro': True
        })
        self.assertTrue(resultado['exito'])
        self.assertEqual(resultado['cuotas'], 12)
        pago = Pago.objects.get(id=resultado['pago_id'])
        self.assertEqual(pago.cliente_id, 999)
        self.assertEqual(pago.moto_id, 777)
        self.assertEqual(pago.cuotas, 12)
        self.assertEqual(pago.seguro, Decimal('1050000.00'))


if __name__ == '__main__':
    unittest.main()
