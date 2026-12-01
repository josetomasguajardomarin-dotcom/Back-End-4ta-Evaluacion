from django.urls import path
from . import views

urlpatterns = [
    path('repuestos/', views.RepuestoListCreateAPIView.as_view(), name='api_repuestos'),
    path('ordenes/', views.OrdenTrabajoListCreateAPIView.as_view(), name='api_ordenes'),
]