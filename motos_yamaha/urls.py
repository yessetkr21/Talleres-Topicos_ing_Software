from django.urls import path
from motos_yamaha import views

app_name = 'motos_yamaha'

urlpatterns = [
    path('health/', views.VerificarServicio.as_view(), name='health'),
    path('pagos/procesar/', views.CrearPago.as_view(), name='crear_pago'),
    path('pagos/estado/<str:transaccion_id>/', views.ConsultarEstado.as_view(), name='consultar_estado'),
    path('pagos/<int:pago_id>/', views.ObtenerPago.as_view(), name='obtener_pago'),
    path('pagos/cliente/<int:cliente_id>/', views.ListarPagosCliente.as_view(), name='listar_pagos'),
]
