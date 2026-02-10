from django.db import models
from decimal import Decimal


class Pago(models.Model):
    ESTADOS = [
        ('PENDIENTE', 'Pendiente'),
        ('APROBADO', 'Aprobado'),
        ('RECHAZADO', 'Rechazado'),
        ('PROCESANDO', 'Procesando'),
    ]
    
    METODOS_PAGO = [
        ('PSE', 'PSE - Pagos Seguros en Línea'),
        ('TARJETA', 'Tarjeta de Crédito'),
        ('NEQUI', 'Nequi'),
        ('EFECTY', 'Efecty'),
        ('DAVIPLATA', 'DaviPlata'),
    ]
    
    cliente_id = models.IntegerField(verbose_name='ID Cliente')
    moto_id = models.IntegerField(verbose_name='ID Moto')
    
    monto_base = models.DecimalField(max_digits=14, decimal_places=2, verbose_name='Monto Base')
    iva = models.DecimalField(max_digits=14, decimal_places=2, verbose_name='IVA (19%)')
    seguro = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0.00'), verbose_name='Seguro Todo Riesgo (3%)')
    monto_total = models.DecimalField(max_digits=14, decimal_places=2, verbose_name='Monto Total')
    
    metodo_pago = models.CharField(max_length=20, choices=METODOS_PAGO, verbose_name='Método de Pago')
    cuotas = models.IntegerField(default=1, verbose_name='Número de Cuotas')
    cuota_mensual = models.DecimalField(max_digits=14, decimal_places=2, verbose_name='Cuota Mensual')
    
    estado = models.CharField(max_length=20, choices=ESTADOS, default='PENDIENTE', verbose_name='Estado')
    transaccion_id = models.CharField(max_length=100, blank=True, verbose_name='ID de Transacción')
    codigo_autorizacion = models.CharField(max_length=50, blank=True, verbose_name='Código de Autorización')
    
    fecha_creacion = models.DateTimeField(auto_now_add=True, verbose_name='Fecha de Creación')
    fecha_actualizacion = models.DateTimeField(auto_now=True, verbose_name='Última Actualización')
    
    class Meta:
        db_table = 'pagos'
        verbose_name = 'Pago'
        verbose_name_plural = 'Pagos'
        ordering = ['-fecha_creacion']
    
    def __str__(self):
        return f"Pago {self.id} - {self.estado} - ${self.monto_total}"
    
    def calcular_intereses(self):
        if self.cuotas > 1:
            tasa_mensual = Decimal('0.015')
            interes_total = self.monto_total * tasa_mensual * self.cuotas
            return interes_total
        return Decimal('0.00')
