from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView, LogoutView, PasswordChangeView
from django.shortcuts import render, redirect
from django.urls import reverse_lazy
from .forms import PerfilUsuarioForm

# Create your views here.

class CustomLoginView(LoginView):
    template_name = 'cuentas/login.html'
    redirect_authenticated_user = True

class CustomLogoutView(LogoutView):
    next_page = 'login'

@login_required
def perfil_usuario(request):
    if request.method == 'POST':
        form = PerfilUsuarioForm(request.POST, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Datos de perfil actualizados correctamente.')
            return redirect('perfil')
    else:
        form = PerfilUsuarioForm(instance=request.user)
    return render(request, 'cuentas/perfil.html', {'form': form})

class CambiarPasswordView(PasswordChangeView):
    template_name = 'cuentas/cambiar_password.html'
    success_url = reverse_lazy('perfil')

    def form_valid(self, form):
        messages.success(self.request, 'Contraseña actualizada con éxito.')
        return super().form_valid(form)