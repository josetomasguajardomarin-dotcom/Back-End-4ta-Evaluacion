from django.db import models
from django.conf import settings
from django.core.validators import MinValueValidator

class Cliente(models.Model):
    rut = models.CharField(max_length=12, unique=True, verbose_name='RUT')
    nombre = models.CharField(max_length=120, verbose_name='Nombre Completo')
    telefono = models.CharField(max_length=15, verbose_name='Teléfono')
    email = models.EmailField(verbose_name='Correo Electrónico')
    fecha_registro = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['nombre']

    def __str__(self):
        return f"{self.nombre} ({self.rut})"


class Vehiculo(models.Model):
    patente = models.CharField(max_length=10, unique=True, verbose_name='Patente')
    marca = models.CharField(max_length=50, verbose_name='Marca')
    modelo = models.CharField(max_length=50, verbose_name='Modelo')
    anio = models.PositiveIntegerField(verbose_name='Año')
    cliente = models.ForeignKey(Cliente, on_delete=models.CASCADE, related_name='vehiculos', verbose_name='Propietario')

    class Meta:
        ordering = ['patente']

    def save(self, *args, **kwargs):
        self.patente = self.patente.upper().strip()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.patente} - {self.marca} {self.modelo}"


class Repuesto(models.Model):
    codigo = models.CharField(max_length=20, unique=True, verbose_name='Código SKU')
    nombre = models.CharField(max_length=100, verbose_name='Nombre del Repuesto')
    stock = models.PositiveIntegerField(default=0, verbose_name='Stock Disponible')
    precio_unitario = models.PositiveIntegerField(validators=[MinValueValidator(1)], verbose_name='Precio Unitario ($)')

    class Meta:
        ordering = ['nombre']

    def __str__(self):
        return f"{self.nombre} (Stock: {self.stock})"


class OrdenTrabajo(models.Model):
    ESTADOS = [
        ('PENDIENTE', 'Pendiente'),
        ('EN_REPARACION', 'En reparación'),
        ('FINALIZADO', 'Finalizado'),
        ('ENTREGADO', 'Entregado'),
    ]
    vehiculo = models.ForeignKey(Vehiculo, on_delete=models.CASCADE, related_name='ordenes', verbose_name='Vehículo')
    mecanico = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        limit_choices_to={'rol': 'MECANICO'},
        related_name='ordenes_asignadas',
        verbose_name='Mecánico Asignado'
    )
    descripcion_falla = models.TextField(verbose_name='Descripción de la Falla')
    estado = models.CharField(max_length=20, choices=ESTADOS, default='PENDIENTE', verbose_name='Estado')
    costo_mano_obra = models.PositiveIntegerField(default=0, verbose_name='Mano de Obra ($)')
    fecha_ingreso = models.DateTimeField(auto_now_add=True, verbose_name='Fecha de Ingreso')
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-fecha_ingreso']

    @property
    def total_repuestos(self):
        return sum(item.subtotal for item in self.detalles.all())

    @property
    def total_general(self):
        return self.costo_mano_obra + self.total_repuestos

    def __str__(self):
        return f"OT #{self.id} - {self.vehiculo.patente} [{self.get_estado_display()}]"


class DetalleRepuesto(models.Model):
    orden = models.ForeignKey(OrdenTrabajo, on_delete=models.CASCADE, related_name='detalles')
    repuesto = models.ForeignKey(Repuesto, on_delete=models.PROTECT)
    cantidad = models.PositiveIntegerField(default=1, validators=[MinValueValidator(1)])

    @property
    def subtotal(self):
        return self.repuesto.precio_unitario * self.cantidad

    def __str__(self):
        return f"{self.cantidad}x {self.repuesto.nombre} (OT #{self.orden.id})"


class HistorialOperacion(models.Model):
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    accion = models.CharField(max_length=50, verbose_name='Tipo de Operación')  # Creación, Edición, Cambio de Estado, Eliminación
    detalle = models.TextField(verbose_name='Detalle de la Operación')
    fecha_hora = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-fecha_hora']

    def __str__(self):
        return f"[{self.fecha_hora:%d/%m/%Y %H:%M}] {self.usuario} - {self.accion}"