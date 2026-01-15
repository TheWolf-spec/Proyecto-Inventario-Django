from django.shortcuts import render, redirect
from django.contrib import messages
from .models import Producto
from .forms import MovimientoForm, ProductoForm
from django.core.exceptions import ValidationError
from django.contrib.auth.decorators import login_required

@login_required
def dashboard(request):
    # Traemos todos los productos
    productos = Producto.objects.all()
    
    # BONUS DEL PDF: Filtro de alertas
    # Vamos a marcar cuáles tienen stock bajo para pintarlos de rojo en el HTML
    for p in productos:
        p.alerta = p.stock_actual <= p.stock_minimo

    return render(request, 'core/dashboard.html', {'productos': productos})

@login_required
def nuevo_movimiento(request):
    if request.method == 'POST':
        form = MovimientoForm(request.POST)
        if form.is_valid():
            try:
                movimiento = form.save(commit=False)
                movimiento.usuario_registro = request.user # Asignamos el usuario logueado
                movimiento.save() # Aquí salta la lógica automática del models.py
                messages.success(request, f"Movimiento registrado: {movimiento.tipo} de {movimiento.cantidad}")
                return redirect('dashboard')
            except ValidationError as e:
                # Si falla la validación del modelo (ej: stock negativo), mostramos el error
                messages.error(request, e.message)
    else:
        form = MovimientoForm()
    
    return render(request, 'core/form_generico.html', {'form': form, 'titulo': 'Registrar Movimiento'})

@login_required
def nuevo_producto(request):
    if request.method == 'POST':
        form = ProductoForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Producto creado exitosamente")
            return redirect('dashboard')
    else:
        form = ProductoForm()
    
    return render(request, 'core/form_generico.html', {'form': form, 'titulo': 'Nuevo Producto'})