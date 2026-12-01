from rest_framework import serializers
from gestion.models import Repuesto, OrdenTrabajo

class RepuestoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Repuesto
        fields = ['id', 'codigo', 'nombre', 'stock', 'precio_unitario']


class OrdenTrabajoSerializer(serializers.ModelSerializer):
    patente_vehiculo = serializers.CharField(source='vehiculo.patente', read_only=True)
    estado_texto = serializers.CharField(source='get_estado_display', read_only=True)

    class Meta:
        model = OrdenTrabajo
        fields = [
            'id',
            'vehiculo',
            'patente_vehiculo',
            'mecanico',
            'descripcion_falla',
            'estado',
            'estado_texto',
            'costo_mano_obra',
            'fecha_ingreso',
        ]