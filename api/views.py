from django.shortcuts import render
from rest_framework import generics
from gestion.models import Repuesto, OrdenTrabajo
from .serializers import RepuestoSerializer, OrdenTrabajoSerializer

# Create your views here.
class RepuestoListCreateAPIView(generics.ListCreateAPIView):
    queryset = Repuesto.objects.all()
    serializer_class = RepuestoSerializer


class OrdenTrabajoListCreateAPIView(generics.ListCreateAPIView):
    queryset = OrdenTrabajo.objects.all()
    serializer_class = OrdenTrabajoSerializer