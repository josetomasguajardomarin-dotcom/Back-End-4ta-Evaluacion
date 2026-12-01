import base64
import csv
from io import BytesIO
import qrcode

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.views.generic import CreateView, DeleteView, ListView, UpdateView

from cuentas.mixins import RolRequeridoMixin
from cuentas.models import Usuario
from .forms import (
    ClienteForm,
    DetalleRepuestoForm,
    OrdenTrabajoForm,
    RepuestoForm,
    VehiculoForm,
)
from .models import (
    Cliente,
    DetalleRepuesto,
    HistorialOperacion,
    OrdenTrabajo,
    Repuesto,
    Vehiculo,
)
# Create your views here.
def registrar_historial(usuario, accion, detalle):
    HistorialOperacion.objects.create(
        usuario=usuario,
        accion=accion,
        detalle=detalle,
    )

@login_required
def dashboard(request):
    ordenes_activas = OrdenTrabajo.objects.filter(
        estado__in=['PENDIENTE', 'EN_REPARACION']
    ).count()
    total_vehiculos = Vehiculo.objects.count()
    repuestos_bajo_stock = Repuesto.objects.filter(stock__lt=5).count()

    ordenes_finalizadas = OrdenTrabajo.objects.filter(
        estado__in=['FINALIZADO', 'ENTREGADO']
    )
    ingresos_totales = sum(orden.total_general for orden in ordenes_finalizadas)

    conteo_estados = (
        OrdenTrabajo.objects.values('estado')
        .annotate(total=Count('id'))
        .order_by('estado')
    )
    mapa_nombres = dict(OrdenTrabajo.ESTADOS)
    etiquetas_grafico = [mapa_nombres[item['estado']] for item in conteo_estados]
    valores_grafico = [item['total'] for item in conteo_estados]

    ultimas_ordenes = OrdenTrabajo.objects.select_related('vehiculo', 'mecanico')[:5]

    contexto = {
        'ordenes_activas': ordenes_activas,
        'total_vehiculos': total_vehiculos,
        'repuestos_bajo_stock': repuestos_bajo_stock,
        'ingresos_totales': ingresos_totales,
        'etiquetas_grafico': etiquetas_grafico,
        'valores_grafico': valores_grafico,
        'ultimas_ordenes': ultimas_ordenes,
    }
    return render(request, 'gestion/dashboard.html', contexto)

@login_required
def lista_ordenes(request):
    queryset = OrdenTrabajo.objects.select_related('vehiculo', 'vehiculo__cliente', 'mecanico').all()

    if request.user.rol == 'MECANICO' and not request.user.is_superuser:
        queryset = queryset.filter(mecanico=request.user)

    busqueda = request.GET.get('q', '').strip()
    filtro_estado = request.GET.get('estado', '').strip()
    filtro_mecanico = request.GET.get('mecanico', '').strip()

    if busqueda:
        queryset = queryset.filter(
            Q(vehiculo__patente__icontains=busqueda)
            | Q(vehiculo__cliente__rut__icontains=busqueda)
            | Q(vehiculo__cliente__nombre__icontains=busqueda)
        )
    if filtro_estado:
        queryset = queryset.filter(estado=filtro_estado)
    if filtro_mecanico:
        queryset = queryset.filter(mecanico_id=filtro_mecanico)

    paginador = Paginator(queryset, 8)
    numero_pagina = request.GET.get('page')
    page_obj = paginador.get_page(numero_pagina)

    mecanicos = Usuario.objects.filter(rol='MECANICO')

    contexto = {
        'page_obj': page_obj,
        'busqueda': busqueda,
        'filtro_estado': filtro_estado,
        'filtro_mecanico': filtro_mecanico,
        'estados': OrdenTrabajo.ESTADOS,
        'mecanicos': mecanicos,
    }
    return render(request, 'gestion/ordenes_lista.html', contexto)

class OrdenCrearView(RolRequeridoMixin, CreateView):
    model = OrdenTrabajo
    form_class = OrdenTrabajoForm
    template_name = 'gestion/formulario_generico.html'
    success_url = reverse_lazy('lista_ordenes')
    roles_permitidos = ['ADMIN', 'RECEPCIONISTA']

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        contexto['titulo'] = 'Nueva Orden de Trabajo'
        return contexto

    def form_valid(self, form):
        respuesta = super().form_valid(form)
        registrar_historial(
            self.request.user,
            'Creación',
            f'Creó la Orden de Trabajo #{self.object.id} para el vehículo {self.object.vehiculo.patente}.',
        )
        messages.success(self.request, f'Orden #{self.object.id} creada correctamente.')
        return respuesta


@login_required
def detalle_orden(request, pk):
    orden = get_object_or_404(
        OrdenTrabajo.objects.select_related('vehiculo', 'vehiculo__cliente', 'mecanico'),
        pk=pk,
    )

    if (
        request.user.rol == 'MECANICO'
        and not request.user.is_superuser
        and orden.mecanico != request.user
    ):
        raise PermissionDenied("No puedes ver órdenes asignadas a otro mecánico.")

    if request.method == 'POST' and 'agregar_repuesto' in request.POST:
        form_repuesto = DetalleRepuestoForm(request.POST)
        if form_repuesto.is_valid():
            detalle = form_repuesto.save(commit=False)
            detalle.orden = orden
            detalle.save()

            repuesto = detalle.repuesto
            repuesto.stock -= detalle.cantidad
            repuesto.save()

            registrar_historial(
                request.user,
                'Asignación de Repuesto',
                f'Agregó {detalle.cantidad}x {repuesto.nombre} a la Orden #{orden.id}.',
            )
            messages.success(request, 'Repuesto agregado y stock actualizado.')
            return redirect('detalle_orden', pk=orden.pk)
    else:
        form_repuesto = DetalleRepuestoForm()

    url_orden = request.build_absolute_uri()
    imagen_qr = qrcode.make(url_orden)
    buffer = BytesIO()
    imagen_qr.save(buffer, format='PNG')
    qr_base64 = base64.b64encode(buffer.getvalue()).decode('utf-8')

    contexto = {
        'orden': orden,
        'detalles': orden.detalles.select_related('repuesto').all(),
        'form_repuesto': form_repuesto,
        'estados': OrdenTrabajo.ESTADOS,
        'qr_base64': qr_base64,
    }
    return render(request, 'gestion/orden_detalle.html', contexto)

@login_required
def cambiar_estado_orden(request, pk):
    """RF10: Cambio de estado controlado desde la interfaz."""
    orden = get_object_or_404(OrdenTrabajo, pk=pk)

    if (
        request.user.rol == 'MECANICO'
        and not request.user.is_superuser
        and orden.mecanico != request.user
    ):
        raise PermissionDenied("No tienes permiso para modificar esta orden.")

    if request.method == 'POST':
        nuevo_estado = request.POST.get('estado')
        estados_validos = dict(OrdenTrabajo.ESTADOS)
        if nuevo_estado in estados_validos:
            estado_anterior = orden.get_estado_display()
            orden.estado = nuevo_estado
            orden.save()

            registrar_historial(
                request.user,
                'Cambio de Estado',
                f'Orden #{orden.id}: cambió de "{estado_anterior}" a "{orden.get_estado_display()}".',
            )
            messages.success(request, f'Estado actualizado a {orden.get_estado_display()}.')

    return redirect('detalle_orden', pk=orden.pk)

class OrdenEliminarView(RolRequeridoMixin, DeleteView):
    model = OrdenTrabajo
    template_name = 'gestion/confirmar_eliminar.html'
    success_url = reverse_lazy('lista_ordenes')
    roles_permitidos = ['ADMIN']

    def delete(self, request, *args, **kwargs):
        orden = self.get_object()
        registrar_historial(
            request.user,
            'Eliminación',
            f'Eliminó la Orden de Trabajo #{orden.id} ({orden.vehiculo.patente}).',
        )
        messages.success(request, 'Orden eliminada correctamente.')
        return super().delete(request, *args, **kwargs)

class ClienteListaView(RolRequeridoMixin, ListView):
    model = Cliente
    template_name = 'gestion/clientes_lista.html'
    context_object_name = 'clientes'
    roles_permitidos = ['ADMIN', 'RECEPCIONISTA']


class ClienteCrearView(RolRequeridoMixin, CreateView):
    model = Cliente
    form_class = ClienteForm
    template_name = 'gestion/formulario_generico.html'
    success_url = reverse_lazy('lista_clientes')
    roles_permitidos = ['ADMIN', 'RECEPCIONISTA']

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        contexto['titulo'] = 'Registrar Cliente'
        return contexto

    def form_valid(self, form):
        respuesta = super().form_valid(form)
        registrar_historial(self.request.user, 'Creación', f'Registró al cliente {self.object.nombre}.')
        messages.success(self.request, 'Cliente registrado con éxito.')
        return respuesta

class ClienteEditarView(RolRequeridoMixin, UpdateView):
    model = Cliente
    form_class = ClienteForm
    template_name = 'gestion/formulario_generico.html'
    success_url = reverse_lazy('lista_clientes')
    roles_permitidos = ['ADMIN', 'RECEPCIONISTA']

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        contexto['titulo'] = 'Editar Cliente'
        return contexto

    def form_valid(self, form):
        respuesta = super().form_valid(form)
        registrar_historial(self.request.user, 'Edición', f'Editó al cliente {self.object.nombre}.')
        messages.success(self.request, 'Cliente actualizado con éxito.')
        return respuesta

class ClienteEliminarView(RolRequeridoMixin, DeleteView):
    model = Cliente
    template_name = 'gestion/confirmar_eliminar.html'
    success_url = reverse_lazy('lista_clientes')
    roles_permitidos = ['ADMIN']

    def delete(self, request, *args, **kwargs):
        cliente = self.get_object()
        registrar_historial(request.user, 'Eliminación', f'Eliminó al cliente {cliente.nombre}.')
        messages.success(request, 'Cliente eliminado correctamente.')
        return super().delete(request, *args, **kwargs)

class VehiculoListaView(RolRequeridoMixin, ListView):
    model = Vehiculo
    template_name = 'gestion/vehiculos_lista.html'
    context_object_name = 'vehiculos'
    roles_permitidos = ['ADMIN', 'RECEPCIONISTA', 'MECANICO']


class VehiculoCrearView(RolRequeridoMixin, CreateView):
    model = Vehiculo
    form_class = VehiculoForm
    template_name = 'gestion/formulario_generico.html'
    success_url = reverse_lazy('lista_vehiculos')
    roles_permitidos = ['ADMIN', 'RECEPCIONISTA']

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        contexto['titulo'] = 'Registrar Vehículo'
        return contexto

    def form_valid(self, form):
        respuesta = super().form_valid(form)
        registrar_historial(self.request.user, 'Creación', f'Registró el vehículo {self.object.patente}.')
        messages.success(self.request, 'Vehículo registrado con éxito.')
        return respuesta

class VehiculoEditarView(RolRequeridoMixin, UpdateView):
    model = Vehiculo
    form_class = VehiculoForm
    template_name = 'gestion/formulario_generico.html'
    success_url = reverse_lazy('lista_vehiculos')
    roles_permitidos = ['ADMIN', 'RECEPCIONISTA']

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        contexto['titulo'] = 'Editar Vehículo'
        return contexto

    def form_valid(self, form):
        respuesta = super().form_valid(form)
        registrar_historial(self.request.user, 'Edición', f'Editó el vehículo {self.object.patente}.')
        messages.success(self.request, 'Vehículo actualizado con éxito.')
        return respuesta

class VehiculoEliminarView(RolRequeridoMixin, DeleteView):
    model = Vehiculo
    template_name = 'gestion/confirmar_eliminar.html'
    success_url = reverse_lazy('lista_vehiculos')
    roles_permitidos = ['ADMIN']

    def delete(self, request, *args, **kwargs):
        vehiculo = self.get_object()
        registrar_historial(request.user, 'Eliminación', f'Eliminó el vehículo {vehiculo.patente}.')
        messages.success(request, 'Vehículo eliminado correctamente.')
        return super().delete(request, *args, **kwargs)

class RepuestoListaView(RolRequeridoMixin, ListView):
    model = Repuesto
    template_name = 'gestion/repuestos_lista.html'
    context_object_name = 'repuestos'
    roles_permitidos = ['ADMIN', 'RECEPCIONISTA', 'MECANICO']


class RepuestoCrearView(RolRequeridoMixin, CreateView):
    model = Repuesto
    form_class = RepuestoForm
    template_name = 'gestion/formulario_generico.html'
    success_url = reverse_lazy('lista_repuestos')
    roles_permitidos = ['ADMIN']

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        contexto['titulo'] = 'Registrar Repuesto'
        return contexto

    def form_valid(self, form):
        respuesta = super().form_valid(form)
        registrar_historial(self.request.user, 'Creación', f'Registró el repuesto {self.object.nombre}.')
        messages.success(self.request, 'Repuesto registrado con éxito.')
        return respuesta

class RepuestoEditarView(RolRequeridoMixin, UpdateView):
    model = Repuesto
    form_class = RepuestoForm
    template_name = 'gestion/formulario_generico.html'
    success_url = reverse_lazy('lista_repuestos')
    roles_permitidos = ['ADMIN']

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        contexto['titulo'] = 'Editar Repuesto'
        return contexto

    def form_valid(self, form):
        respuesta = super().form_valid(form)
        registrar_historial(self.request.user, 'Edición', f'Editó el repuesto {self.object.nombre}.')
        messages.success(self.request, 'Repuesto actualizado con éxito.')
        return respuesta

class RepuestoEliminarView(RolRequeridoMixin, DeleteView):
    model = Repuesto
    template_name = 'gestion/confirmar_eliminar.html'
    success_url = reverse_lazy('lista_repuestos')
    roles_permitidos = ['ADMIN']

    def delete(self, request, *args, **kwargs):
        repuesto = self.get_object()
        registrar_historial(request.user, 'Eliminación', f'Eliminó el repuesto {repuesto.nombre}.')
        messages.success(request, 'Repuesto eliminado correctamente.')
        return super().delete(request, *args, **kwargs)

class ReporteOrdenesView(RolRequeridoMixin, ListView):
    model = OrdenTrabajo
    template_name = 'gestion/reportes.html'
    context_object_name = 'ordenes'
    roles_permitidos = ['ADMIN', 'RECEPCIONISTA']

    def get_queryset(self):
        queryset = OrdenTrabajo.objects.select_related('vehiculo', 'vehiculo__cliente', 'mecanico').all()
        estado = self.request.GET.get('estado', '').strip()
        fecha_inicio = self.request.GET.get('fecha_inicio', '').strip()
        fecha_fin = self.request.GET.get('fecha_fin', '').strip()

        if estado:
            queryset = queryset.filter(estado=estado)
        if fecha_inicio:
            queryset = queryset.filter(fecha_ingreso__date__gte=fecha_inicio)
        if fecha_fin:
            queryset = queryset.filter(fecha_ingreso__date__lte=fecha_fin)
        return queryset

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        contexto['estados'] = OrdenTrabajo.ESTADOS
        contexto['estado_seleccionado'] = self.request.GET.get('estado', '')
        contexto['fecha_inicio'] = self.request.GET.get('fecha_inicio', '')
        contexto['fecha_fin'] = self.request.GET.get('fecha_fin', '')
        return contexto

    def get(self, request, *args, **kwargs):
        if request.GET.get('exportar') == 'csv':
            ordenes = self.get_queryset()
            response = HttpResponse(content_type='text/csv; charset=utf-8')
            response['Content-Disposition'] = 'attachment; filename="reporte_ordenes_taller.csv"'
            response.write('\ufeff')  # BOM para que Excel abra bien las tildes

            escritor = csv.writer(response, delimiter=';')
            escritor.writerow([
                'N° Orden',
                'Fecha Ingreso',
                'Patente',
                'Cliente',
                'Mecánico',
                'Estado',
                'Mano de Obra ($)',
                'Repuestos ($)',
                'Total General ($)',
            ])
            for orden in ordenes:
                escritor.writerow([
                    orden.id,
                    orden.fecha_ingreso.strftime('%d/%m/%Y %H:%M'),
                    orden.vehiculo.patente,
                    orden.vehiculo.cliente.nombre,
                    orden.mecanico.get_full_name() if orden.mecanico else 'Sin asignar',
                    orden.get_estado_display(),
                    orden.costo_mano_obra,
                    orden.total_repuestos,
                    orden.total_general,
                ])
            return response
        return super().get(request, *args, **kwargs)

class HistorialListaView(RolRequeridoMixin, ListView):
    model = HistorialOperacion
    template_name = 'gestion/historial_lista.html'
    context_object_name = 'registros'
    paginate_by = 15
    roles_permitidos = ['ADMIN']