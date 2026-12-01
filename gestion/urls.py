from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard, name='dashboard'),

    path('ordenes/', views.lista_ordenes, name='lista_ordenes'),
    path('ordenes/nueva/', views.OrdenCrearView.as_view(), name='crear_orden'),
    path('ordenes/<int:pk>/', views.detalle_orden, name='detalle_orden'),
    path('ordenes/<int:pk>/estado/', views.cambiar_estado_orden, name='cambiar_estado_orden'),
    path('ordenes/<int:pk>/eliminar/', views.OrdenEliminarView.as_view(), name='eliminar_orden'),
    path('clientes/', views.ClienteListaView.as_view(), name='lista_clientes'),
    path('clientes/nuevo/', views.ClienteCrearView.as_view(), name='crear_cliente'),
    path('clientes/<int:pk>/editar/', views.ClienteEditarView.as_view(), name='editar_cliente'),
    path('clientes/<int:pk>/eliminar/', views.ClienteEliminarView.as_view(), name='eliminar_cliente'),
    path('vehiculos/', views.VehiculoListaView.as_view(), name='lista_vehiculos'),
    path('vehiculos/nuevo/', views.VehiculoCrearView.as_view(), name='crear_vehiculo'),
    path('vehiculos/<int:pk>/editar/', views.VehiculoEditarView.as_view(), name='editar_vehiculo'),
    path('vehiculos/<int:pk>/eliminar/', views.VehiculoEliminarView.as_view(), name='eliminar_vehiculo'),
    path('repuestos/', views.RepuestoListaView.as_view(), name='lista_repuestos'),
    path('repuestos/nuevo/', views.RepuestoCrearView.as_view(), name='crear_repuesto'),
    path('repuestos/<int:pk>/editar/', views.RepuestoEditarView.as_view(), name='editar_repuesto'),
    path('repuestos/<int:pk>/eliminar/', views.RepuestoEliminarView.as_view(), name='eliminar_repuesto'),
    path('reportes/', views.ReporteOrdenesView.as_view(), name='reportes'),
    path('historial/', views.HistorialListaView.as_view(), name='historial'),
]