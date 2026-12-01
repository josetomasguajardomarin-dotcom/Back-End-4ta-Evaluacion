# cuentas/admin.py
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import Usuario

@admin.register(Usuario)
class CustomUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (
        ('Información del Taller', {'fields': ('rol', 'telefono', 'especialidad')}),
    )
    list_display = ('username', 'email', 'first_name', 'last_name', 'rol', 'is_staff')