from django.contrib.auth.models import AbstractUser
from django.db import models

class Usuario(AbstractUser):
    ROLES = [
        ('ADMIN', 'Administrador'),
        ('RECEPCIONISTA', 'Recepcionista'),
        ('MECANICO', 'Mecánico'),
    ]
    rol = models.CharField(max_length=20, choices=ROLES, default='MECANICO', verbose_name='Rol')
    telefono = models.CharField(max_length=15, blank=True, verbose_name='Teléfono')
    especialidad = models.CharField(max_length=100, blank=True, verbose_name='Especialidad (Mecánicos)')

    def __str__(self):
        return f"{self.get_full_name() or self.username} ({self.get_rol_display()})"