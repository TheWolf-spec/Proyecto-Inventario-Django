from django.db import models
from django.core.exceptions import ValidationError
from django.contrib.auth.models import User

# 1. CATEGORÍA
class Categoria(models.Model):
    nombre = models.CharField(max_length=100, unique=True, verbose_name="Nombre Categoría")
    descripcion = models.CharField(max_length=255, blank=True, null=True, verbose_name="Descripción")

    def __str__(self):
        return self.nombre

# 2. PROVEEDOR
class Proveedor(models.Model):
    razon_social = models.CharField(max_length=150, verbose_name="Razón Social")
    nit = models.CharField(max_length=20, unique=True, verbose_name="NIT")
    telefono = models.CharField(max_length=20, verbose_name="Teléfono")
    email = models.EmailField(blank=True, null=True, verbose_name="Email")
    direccion = models.CharField(max_length=255, blank=True, null=True, verbose_name="Dirección")
    activo = models.BooleanField(default=True, verbose_name="¿Activo?")

    def clean(self):
        # Validar NIT
        if self.nit:
            # Quitamos espacios por si acaso copian y pegan mal
            self.nit = self.nit.strip()
            if not self.nit.isdigit():
                raise ValidationError({'nit': "El NIT debe contener solo números."})
            if len(self.nit) <= 6:
                raise ValidationError({'nit': "El NIT es muy corto (mínimo 7 dígitos)."})

        # Validar Teléfono
        if self.telefono:
            self.telefono = self.telefono.strip()
            if not self.telefono.isdigit():
                raise ValidationError({'telefono': "El teléfono debe contener solo números."})
            if len(self.telefono) <= 6:
                raise ValidationError({'telefono': "El teléfono es muy corto (mínimo 7 dígitos)."})
    def __str__(self):
        return f"{self.razon_social} ({self.nit})"

    class Meta:
        verbose_name_plural = "Proveedores"

# 3. PRODUCTO
class Producto(models.Model):
    codigo = models.CharField(max_length=20, unique=True, verbose_name="Código (Ej: REP-123)")
    nombre = models.CharField(max_length=150, verbose_name="Nombre Producto")
    categoria = models.ForeignKey(Categoria, on_delete=models.PROTECT, verbose_name="Categoría")
    proveedor_principal = models.ForeignKey(Proveedor, on_delete=models.PROTECT, verbose_name="Proveedor")
    
    # Precios y Stock
    precio_compra = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Precio Compra")
    precio_venta = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Precio Venta")
    stock_actual = models.IntegerField(default=0, verbose_name="Stock Actual")
    stock_minimo = models.IntegerField(default=5, verbose_name="Stock Mínimo Alerta")
    activo = models.BooleanField(default=True, verbose_name="¿Activo?")

    def clean(self):
        # VALIDACIÓN 1: Precios no negativos
        if self.precio_compra < 0:
            raise ValidationError({'precio_compra': "El precio de compra no puede ser negativo."})
        
        if self.precio_venta < 0:
            raise ValidationError({'precio_venta': "El precio de venta no puede ser negativo."})

        # Validación existente: No vender a pérdida
        if self.precio_venta < self.precio_compra:
            raise ValidationError({'precio_venta': "No puedes vender a pérdida. Precio venta debe ser >= Precio compra."})

        # VALIDACIÓN 3: Formato del Código (REP- + Números)
        if self.codigo:
            # Forzamos mayúsculas por si acaso
            codigo_upper = self.codigo.upper()
            
            if not codigo_upper.startswith("REP-"):
                raise ValidationError({'codigo': "El código debe empezar con 'REP-' (Ejemplo: REP-100)."})
            
            # Verificamos qué hay después del guion
            resto_codigo = codigo_upper.replace("REP-", "")
            
            if not resto_codigo.isdigit(): # ¿Son solo números?
                raise ValidationError({'codigo': "Después de 'REP-' solo se permiten números."})
            
            if len(resto_codigo) == 0:
                raise ValidationError({'codigo': "Falta el número después de 'REP-'."})

    def save(self, *args, **kwargs):
        # Aseguramos que se guarde en mayúsculas para mantener orden
        self.codigo = self.codigo.upper()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.nombre} ({self.codigo})"

# 4. KARDEX (MOVIMIENTOS)
class MovimientoStock(models.Model):
    TIPOS = [
        ('ENTRADA', 'ENTRADA'),
        ('SALIDA', 'SALIDA'),
        ('AJUSTE', 'AJUSTE'),
    ]
    
    producto = models.ForeignKey(Producto, on_delete=models.CASCADE)
    tipo = models.CharField(max_length=10, choices=TIPOS)
    cantidad = models.PositiveIntegerField() 
    motivo = models.CharField(max_length=255, verbose_name="Motivo (mín 8 car.)")
    fecha = models.DateTimeField(auto_now_add=True)
    usuario_registro = models.ForeignKey(User, on_delete=models.PROTECT)

    def clean(self):
        # Limpieza de espacios
        if self.motivo:
            self.motivo = self.motivo.strip()

        # 1. Validar que no esté vacío
        if not self.motivo:
            raise ValidationError({'motivo': "El motivo no puede estar vacío ni contener solo espacios."})

        # 2. Validación: Longitud del motivo
        if len(self.motivo) < 8:
            raise ValidationError({'motivo': "El motivo es muy corto (mínimo 8 caracteres reales)."})
        
        # --- NUEVAS VALIDACIONES ---
        
        # 3. Validación: Producto Inactivo (PDF: activo=False: no permitir nuevos movimientos)
        if not self.producto.activo:
            raise ValidationError({'producto': f"El producto '{self.producto.nombre}' está INACTIVO. No se pueden registrar movimientos."})

        # 4. Validación: AJUSTE con palabra clave (PDF: requiere 'inventario' o 'conteo')
        if self.tipo == 'AJUSTE':
            motivo_lower = self.motivo.lower() # Convertir a minúsculas para comparar
            if "inventario" not in motivo_lower and "conteo" not in motivo_lower:
                raise ValidationError({'motivo': "Para un AJUSTE, el motivo debe mencionar 'inventario' o 'conteo'."})

        # ---------------------------

        # 5. Validación: ENTRADA solo si proveedor activo
        if self.tipo == 'ENTRADA' and not self.producto.proveedor_principal.activo:
            raise ValidationError("No se pueden registrar entradas de un proveedor inactivo.")

        # 6. Validación: SALIDA no puede dejar stock negativo
        # Nota: Usamos self.pk is None para validar solo al crear, no al editar (aunque editar kardex es raro)
        if self.tipo == 'SALIDA':
            if (self.producto.stock_actual - self.cantidad) < 0:
                raise ValidationError(f"Stock insuficiente. Tienes {self.producto.stock_actual} y quieres sacar {self.cantidad}.")
    def save(self, *args, **kwargs):
        # 1. Ejecutar validaciones antes de guardar
        self.clean() 
        
        # 2. Actualizar el stock del producto según el tipo
        if self.tipo == 'ENTRADA':
            self.producto.stock_actual += self.cantidad
            
        elif self.tipo == 'SALIDA':
            self.producto.stock_actual -= self.cantidad
            
        elif self.tipo == 'AJUSTE':
            # AQUI ESTA EL CAMBIO:
            # Ahora "Ajuste" significa "Corrección Física":
            # El stock se vuelve exactamente el número que pusiste en cantidad.
            self.producto.stock_actual = self.cantidad
        
        # 3. Guardar los cambios
        self.producto.save() # Guardar el nuevo stock en el producto
        super().save(*args, **kwargs) # Guardar el historial del movimiento

    def __str__(self):
        return f"{self.tipo} - {self.producto.codigo}"