import re
from django import forms
from .models import Cliente, Vehiculo, Repuesto, OrdenTrabajo, DetalleRepuesto

class ClienteForm(forms.ModelForm):
    class Meta:
        model = Cliente
        fields = ['rut', 'nombre', 'telefono', 'email']
        widgets = {
            'rut': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej: 12345678-9'}),
            'nombre': forms.TextInput(attrs={'class': 'form-control'}),
            'telefono': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '+56912345678'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
        }

    def clean_rut(self):
        rut = self.cleaned_data['rut'].upper().strip().replace('.', '')
        if not re.match(r'^\d{7,8}-[\dK]$', rut):
            raise forms.ValidationError("Formato de RUT inválido. Use el formato 12345678-9.")
        return rut


class VehiculoForm(forms.ModelForm):
    class Meta:
        model = Vehiculo
        fields = ['patente', 'marca', 'modelo', 'anio', 'cliente']
        widgets = {
            'patente': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej: ABCD12'}),
            'marca': forms.TextInput(attrs={'class': 'form-control'}),
            'modelo': forms.TextInput(attrs={'class': 'form-control'}),
            'anio': forms.NumberInput(attrs={'class': 'form-control', 'min': 1970, 'max': 2027}),
            'cliente': forms.Select(attrs={'class': 'form-select'}),
        }

    def clean_patente(self):
        patente = self.cleaned_data['patente'].upper().strip()
        if len(patente) < 5 or len(patente) > 8:
            raise forms.ValidationError("La patente debe tener entre 5 y 8 caracteres.")
        return patente


class RepuestoForm(forms.ModelForm):
    class Meta:
        model = Repuesto
        fields = ['codigo', 'nombre', 'stock', 'precio_unitario']
        widgets = {
            'codigo': forms.TextInput(attrs={'class': 'form-control'}),
            'nombre': forms.TextInput(attrs={'class': 'form-control'}),
            'stock': forms.NumberInput(attrs={'class': 'form-control', 'min': 0}),
            'precio_unitario': forms.NumberInput(attrs={'class': 'form-control', 'min': 1}),
        }


class OrdenTrabajoForm(forms.ModelForm):
    class Meta:
        model = OrdenTrabajo
        fields = ['vehiculo', 'mecanico', 'descripcion_falla', 'estado', 'costo_mano_obra']
        widgets = {
            'vehiculo': forms.Select(attrs={'class': 'form-select'}),
            'mecanico': forms.Select(attrs={'class': 'form-select'}),
            'descripcion_falla': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'estado': forms.Select(attrs={'class': 'form-select'}),
            'costo_mano_obra': forms.NumberInput(attrs={'class': 'form-control', 'min': 0}),
        }

    def clean(self):
        cleaned_data = super().clean()
        vehiculo = cleaned_data.get('vehiculo')
        estado = cleaned_data.get('estado')

        if vehiculo and estado in ['PENDIENTE', 'EN_REPARACION']:
            ordenes_activas = OrdenTrabajo.objects.filter(
                vehiculo=vehiculo,
                estado__in=['PENDIENTE', 'EN_REPARACION']
            )
            if self.instance.pk:
                ordenes_activas = ordenes_activas.exclude(pk=self.instance.pk)
            if ordenes_activas.exists():
                raise forms.ValidationError(
                    f"El vehículo {vehiculo.patente} ya posee una orden activa en curso."
                )
        return cleaned_data


class DetalleRepuestoForm(forms.ModelForm):
    class Meta:
        model = DetalleRepuesto
        fields = ['repuesto', 'cantidad']
        widgets = {
            'repuesto': forms.Select(attrs={'class': 'form-select'}),
            'cantidad': forms.NumberInput(attrs={'class': 'form-control', 'min': 1}),
        }

    def clean(self):
        cleaned_data = super().clean()
        repuesto = cleaned_data.get('repuesto')
        cantidad = cleaned_data.get('cantidad')

        if repuesto and cantidad:
            if repuesto.stock < cantidad:
                raise forms.ValidationError(
                    f"Stock insuficiente para '{repuesto.nombre}'. Disponible: {repuesto.stock} unidades."
                )
        return cleaned_data