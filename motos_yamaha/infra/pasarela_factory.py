import os
from abc import ABC, abstractmethod
from typing import Dict, Any
from decimal import Decimal


class IPasarelaPago(ABC):
    @abstractmethod
    def procesar_pago(self, pago_data: Dict[str, Any]) -> Dict[str, Any]:
        pass
    
    @abstractmethod
    def verificar_estado(self, transaccion_id: str) -> Dict[str, Any]:
        pass
    
    @abstractmethod
    def obtener_nombre(self) -> str:
        pass


class PasarelaSimulada(IPasarelaPago):
    def __init__(self):
        self.nombre = 'Pasarela Simulada (Desarrollo)'
    
    def procesar_pago(self, pago_data: Dict[str, Any]) -> Dict[str, Any]:
        transaccion_id = f'SIM-{pago_data['cliente_id']}-{pago_data['moto_id']}-{hash(str(pago_data)) % 100000}'
        import random
        exito = random.random() < 0.9
        if exito:
            return {
                'exito': True,
                'transaccion_id': transaccion_id,
                'mensaje': 'Pago simulado procesado exitosamente',
                'codigo_autorizacion': f'SIM{random.randint(100000, 999999)}',
                'pasarela': self.nombre
            }
        else:
            return {
                'exito': False,
                'transaccion_id': transaccion_id,
                'mensaje': 'Pago simulado rechazado (prueba)',
                'codigo_error': 'SIM_ERROR_001',
                'pasarela': self.nombre
            }
    
    def verificar_estado(self, transaccion_id: str) -> Dict[str, Any]:
        return {
            'estado': 'APROBADO',
            'transaccion_id': transaccion_id,
            'mensaje': 'Estado simulado: Aprobado'
        }
    
    def obtener_nombre(self) -> str:
        return self.nombre


class PasarelaPSE(IPasarelaPago):
    def __init__(self, api_key: str, ambiente: str = 'test'):
        self.api_key = api_key
        self.ambiente = ambiente
        self.nombre = 'PSE - Pagos Seguros en Línea'
        self.url_base = 'https://api.pse.com.co/v1' if ambiente == 'prod' else 'https://sandbox.pse.com.co/v1'
    
    def procesar_pago(self, pago_data: Dict[str, Any]) -> Dict[str, Any]:
        transaccion_id = f'PSE-{pago_data['cliente_id']}-{hash(str(pago_data)) % 1000000}'
        return {
            'exito': True,
            'transaccion_id': transaccion_id,
            'mensaje': 'Redirigir al usuario al banco',
            'url_banco': f'{self.url_base}/redirect?trans={transaccion_id}',
            'codigo_autorizacion': f'PSE{hash(transaccion_id) % 1000000}',
            'pasarela': self.nombre
        }
    
    def verificar_estado(self, transaccion_id: str) -> Dict[str, Any]:
        return {
            'estado': 'PENDIENTE',
            'transaccion_id': transaccion_id,
            'mensaje': 'Esperando confirmación del banco'
        }
    
    def obtener_nombre(self) -> str:
        return self.nombre


class PasarelaNequi(IPasarelaPago):
    def __init__(self, api_key: str, ambiente: str = 'test'):
        self.api_key = api_key
        self.ambiente = ambiente
        self.nombre = 'Nequi - Pago Móvil'
        self.url_base = 'https://api.nequi.com.co/v1' if ambiente == 'prod' else 'https://sandbox.nequi.com.co/v1'
    
    def procesar_pago(self, pago_data: Dict[str, Any]) -> Dict[str, Any]:
        transaccion_id = f'NEQUI-{pago_data['cliente_id']}-{hash(str(pago_data)) % 1000000}'
        return {
            'exito': True,
            'transaccion_id': transaccion_id,
            'mensaje': 'Notificación push enviada a la app Nequi',
            'qr_code': f'data:image/png;base64,iVBORw0KGgoAAAANS...',
            'codigo_autorizacion': f'NQI{hash(transaccion_id) % 1000000}',
            'pasarela': self.nombre,
            'tiempo_expiracion': 300
        }
    
    def verificar_estado(self, transaccion_id: str) -> Dict[str, Any]:
        return {
            'estado': 'PENDIENTE',
            'transaccion_id': transaccion_id,
            'mensaje': 'Esperando confirmación del usuario en la app Nequi'
        }
    
    def obtener_nombre(self) -> str:
        return self.nombre


class PasarelaDaviPlata(IPasarelaPago):
    def __init__(self, api_key: str, ambiente: str = 'test'):
        self.api_key = api_key
        self.ambiente = ambiente
        self.nombre = 'DaviPlata - Banco Davivienda'
    
    def procesar_pago(self, pago_data: Dict[str, Any]) -> Dict[str, Any]:
        transaccion_id = f'DAVI-{pago_data['cliente_id']}-{hash(str(pago_data)) % 1000000}'
        return {
            'exito': True,
            'transaccion_id': transaccion_id,
            'mensaje': 'Ingrese código de verificación enviado a su celular',
            'codigo_autorizacion': f'DVP{hash(transaccion_id) % 1000000}',
            'pasarela': self.nombre
        }
    
    def verificar_estado(self, transaccion_id: str) -> Dict[str, Any]:
        return {
            'estado': 'PENDIENTE',
            'transaccion_id': transaccion_id
        }
    
    def obtener_nombre(self) -> str:
        return self.nombre


class PasarelaFactory:
    @staticmethod
    def crear(tipo: str = None) -> IPasarelaPago:
        if tipo is None:
            tipo = os.getenv('PASARELA_TIPO', 'simulada')
        tipo = tipo.lower().strip()
        env_type = os.getenv('ENV_TYPE', 'DEV').upper()
        if env_type == 'DEV':
            return PasarelaSimulada()
        if tipo == 'simulada':
            return PasarelaSimulada()
        elif tipo == 'pse':
            api_key = os.getenv('PSE_API_KEY')
            if not api_key:
                raise ValueError('PSE_API_KEY no está configurado en las variables de entorno')
            ambiente = os.getenv('PSE_AMBIENTE', 'test')
            return PasarelaPSE(api_key, ambiente)
        elif tipo == 'nequi':
            api_key = os.getenv('NEQUI_API_KEY')
            if not api_key:
                raise ValueError('NEQUI_API_KEY no está configurado en las variables de entorno')
            ambiente = os.getenv('NEQUI_AMBIENTE', 'test')
            return PasarelaNequi(api_key, ambiente)
        elif tipo == 'daviplata':
            api_key = os.getenv('DAVIPLATA_API_KEY')
            if not api_key:
                raise ValueError('DAVIPLATA_API_KEY no está configurado en las variables de entorno')
            ambiente = os.getenv('DAVIPLATA_AMBIENTE', 'test')
            return PasarelaDaviPlata(api_key, ambiente)
        else:
            raise ValueError(f'Tipo de pasarela no soportado: {tipo}. Tipos válidos: simulada, pse, nequi, daviplata')
    
    @staticmethod
    def listar_pasarelas_disponibles() -> list:
        return ['simulada', 'pse', 'nequi', 'daviplata']
