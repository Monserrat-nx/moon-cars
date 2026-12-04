import os
import base64
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_mysqldb import MySQL
import MySQLdb
import MySQLdb.cursors
from config_server import Config
from seguridad import (
    login_requerido,
    rol_requerido,
    ROL_ADMINISTRADOR,
    ROL_EMPLEADO,
    ROL_CLIENTE
)
from werkzeug.security import generate_password_hash, check_password_hash
import re

base_dir = os.path.dirname(os.path.abspath(__file__))
template_dir = os.path.join(base_dir, 'templates')



app = Flask(__name__, template_folder=template_dir)
app.config.from_object(Config)
database=MySQL(app)

# =========================
# INICIO
# =========================

# Cuántos productos se muestran por categoría en el inicio
PRODUCTOS_POR_SECCION = 5


@app.route("/")
def inicio():

    # La página abre directamente en el inicio (con o sin sesión).
    # Para entrar a su cuenta, el usuario usa el botón "Iniciar sesión" del menú.

    # Productos destacados por categoría, sacados de la BD
    secciones = []

    try:
        cursor = database.connection.cursor(MySQLdb.cursors.DictCursor)

        cursor.execute(
            """
            SELECT p.id, p.nombre, p.marca, p.precio, p.stock,
                   p.imagen, p.imagen_tipo,
                   c.id AS categoria_id, c.nombre AS categoria
            FROM productos p
            INNER JOIN categorias c ON c.id = p.categoria_id
            WHERE p.stock > 0
            ORDER BY c.nombre, p.id DESC
            """
        )

        productos = cursor.fetchall()

        cursor.close()

    except MySQLdb.Error as error:
        print("Error al cargar el inicio:", error)

        flash("No se pudieron cargar los productos destacados.", "error")

        productos = []

    # Agrupar por categoría (máximo PRODUCTOS_POR_SECCION en cada una)
    for producto in productos:

        if not secciones or secciones[-1]["id"] != producto["categoria_id"]:
            secciones.append({
                "id": producto["categoria_id"],
                "nombre": producto["categoria"],
                "productos": []
            })

        if len(secciones[-1]["productos"]) < PRODUCTOS_POR_SECCION:

            producto["imagen_base64"] = imagen_a_base64(
                producto["imagen"],
                producto["imagen_tipo"]
            )

            secciones[-1]["productos"].append(producto)

    return render_template(
        "Proyecto.html",
        secciones=secciones
    )



# =========================
# ENTRAR SIN CUENTA (INVITADO)
# =========================

@app.route("/invitado")
def invitado():

    session["invitado"] = True

    return redirect(url_for("inicio"))


# =========================
# LOGIN
# =========================

# Cookie donde se guarda el correo si el usuario marcó "Recordarme"
COOKIE_CORREO = "correo_recordado"


@app.route("/login", methods=["GET", "POST"])
def login():

    # Si ya inició sesión, no tiene caso volver a entrar
    if "usuario_id" in session:
        return redirect(url_for("inicio"))

    mensaje = ""

    # Correo que se recordó la última vez (si marcó "Recordarme")
    correo = request.cookies.get(COOKIE_CORREO, "")
    recordar = bool(correo)

    if request.method == "POST":

        correo = request.form.get("correo", "").strip()
        password = request.form.get("password", "")
        recordar = request.form.get("recordar") == "on"

        try:
            cursor = database.connection.cursor()

            cursor.execute(
                """
                SELECT u.id, u.nombre, u.correo, u.contraseña, r.nombre
                FROM usuarios u
                INNER JOIN roles r ON r.id = u.rol_id
                WHERE u.correo = %s
                """,
                (correo,)
            )

            usuario = cursor.fetchone()

            cursor.close()

        except MySQLdb.Error as error:
            print("Error al iniciar sesión:", error)

            return render_template(
                "acceso.html",
                mensaje="No se pudo conectar con la base de datos. Intenta más tarde.",
                correo=correo,
                recordar=recordar
            )

        if usuario and check_password_hash(usuario[3], password):

            # Guardar los datos del usuario en la sesión
            session["usuario_id"] = usuario[0]
            session["nombre"] = usuario[1]
            session["rol"] = usuario[4]
            session.pop("invitado", None)

            # Recordarme: la sesión dura 30 días aunque se cierre el navegador.
            # Si no lo marca, la sesión se borra al cerrar el navegador.
            session.permanent = recordar

            flash(f"Bienvenido(a), {usuario[1]}.", "exito")

            respuesta = redirect(url_for("inicio"))

            if recordar:
                respuesta.set_cookie(
                    COOKIE_CORREO,
                    correo,
                    max_age=60 * 60 * 24 * 30,
                    httponly=True,
                    samesite="Lax"
                )

            else:
                respuesta.delete_cookie(COOKIE_CORREO)

            return respuesta

        mensaje = "Correo o contraseña incorrectos"

    return render_template(
        "acceso.html",
        mensaje=mensaje,
        correo=correo,
        recordar=recordar
    )


# =========================
# CERRAR SESIÓN
# =========================

@app.route("/logout")
def logout():

    # Se borran solo los datos del usuario; el carrito se conserva
    session.pop("usuario_id", None)
    session.pop("nombre", None)
    session.pop("rol", None)

    # La sesión deja de ser "recordada"
    session.permanent = False

    flash("Cerraste sesión correctamente.", "exito")

    return redirect(url_for("login"))

# =========================
# REGISTRO
# =========================

@app.route("/formulario", methods=["GET", "POST"])
def formulario():

    mensaje = ""

    if request.method == "POST":

        nombre = request.form["nombre"].strip()
        correo = request.form["correo"].strip()
        password = request.form["password"]

        # Validar nombre
        if not re.match(r"^[A-Za-zÁÉÍÓÚáéíóúÑñÜü\s]+$", nombre):
            mensaje = "El nombre solo puede contener letras y espacios."

            return render_template(
                "formulario.html",
                mensaje=mensaje
            )

        # Validar correo
        if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", correo):
            mensaje = "Ingresa un correo electrónico válido."

            return render_template(
                "formulario.html",
                mensaje=mensaje
            )

        # Validar contraseña
        if (
            len(password) < 8
            or not re.search(r"[A-Z]", password)
            or not re.search(r"[a-z]", password)
            or not re.search(r"[0-9]", password)
            or not re.search(r"[^A-Za-z0-9]", password)
        ):
            mensaje = "La contraseña debe tener mínimo 8 caracteres, una mayúscula, una minúscula, un número y un carácter especial."

            return render_template(
                "formulario.html",
                mensaje=mensaje
            )

        try:
            # Buscar si el correo ya existe
            cursor = database.connection.cursor()

            cursor.execute(
                "SELECT id FROM usuarios WHERE correo = %s",
                (correo,)
            )

            usuario_existente = cursor.fetchone()

            if usuario_existente:
                cursor.close()

                mensaje = "Este correo ya está registrado"

                return render_template(
                    "formulario.html",
                    mensaje=mensaje
                )

            # Encriptar la contraseña
            password_hash = generate_password_hash(password)

            # Guardar usuario en MariaDB (todos los registros nuevos son Clientes)
            cursor.execute(
                """
                INSERT INTO usuarios (nombre, correo, contraseña, rol_id)
                VALUES (%s, %s, %s, (SELECT id FROM roles WHERE nombre = %s))
                """,
                (nombre, correo, password_hash, ROL_CLIENTE)
            )

            database.connection.commit()

            cursor.close()

        except MySQLdb.Error as error:
            database.connection.rollback()

            print("Error al registrar usuario:", error)

            return render_template(
                "formulario.html",
                mensaje="No se pudo crear la cuenta. Intenta más tarde."
            )

        flash("Cuenta creada correctamente. Ya puedes iniciar sesión.", "exito")

        return redirect(url_for("login"))

    return render_template(
        "formulario.html",
        mensaje=mensaje
    )

# =========================
# PERFIL
# =========================

@app.route("/perfil")
@login_requerido
def perfil():

    try:
        cursor = database.connection.cursor(MySQLdb.cursors.DictCursor)

        cursor.execute(
            """
            SELECT u.nombre, u.correo, u.fecha_registro, r.nombre AS rol
            FROM usuarios u
            INNER JOIN roles r ON r.id = u.rol_id
            WHERE u.id = %s
            """,
            (session["usuario_id"],)
        )

        usuario = cursor.fetchone()

        cursor.close()

    except MySQLdb.Error as error:
        print("Error al cargar el perfil:", error)

        flash("No se pudo cargar tu perfil.", "error")

        return redirect(url_for("inicio"))

    # Si el usuario ya no existe en la BD, se cierra la sesión
    if not usuario:
        return redirect(url_for("logout"))

    # El personal (admin / empleado) solo ve sus datos
    if es_personal():
        return render_template(
            "perfil.html",
            usuario=usuario
        )

    # El cliente además ve su resumen, pedidos anteriores y sugerencias
    pedidos = []
    sugerencias = []

    try:
        pedidos = consultar_ventas(cliente_id=session["usuario_id"])

        sugerencias = obtener_sugerencias(session["usuario_id"])

    except MySQLdb.Error as error:
        print("Error al cargar el panel del cliente:", error)

        flash("No se pudo cargar tu historial de compras.", "error")

    resumen = {
        "compras": len(pedidos),
        "total": sum(pedido["total"] for pedido in pedidos),
        "piezas": sum(pedido["piezas"] for pedido in pedidos)
    }

    return render_template(
        "perfil.html",
        usuario=usuario,
        saludo=saludo_segun_hora(),
        resumen=resumen,
        pedidos=pedidos[:PEDIDOS_EN_PERFIL],
        hay_mas_pedidos=len(pedidos) > PEDIDOS_EN_PERFIL,
        sugerencias=sugerencias
    )


# Cuántos pedidos anteriores y sugerencias se muestran en el perfil
PEDIDOS_EN_PERFIL = 5
SUGERENCIAS_EN_PERFIL = 4


def saludo_segun_hora():
    """Buenos días / Buenas tardes / Buenas noches según la hora del servidor."""

    hora = datetime.now().hour

    if 5 <= hora < 12:
        return "Buenos días"

    if 12 <= hora < 19:
        return "Buenas tardes"

    return "Buenas noches"


def obtener_sugerencias(cliente_id):
    """Productos con stock que el cliente todavía no ha comprado.

    Orden: primero los de las categorías que el cliente ya compra
    ("Para ti"), después los más vendidos ("Popular") y al final
    los más nuevos. Consulta fija y parametrizada."""

    cursor = database.connection.cursor(MySQLdb.cursors.DictCursor)

    cursor.execute(
        """
        SELECT p.id, p.nombre, p.marca, p.precio, p.stock,
               p.imagen, p.imagen_tipo, c.nombre AS categoria,
               COALESCE(vendidos.total, 0) AS vendidos,
               p.categoria_id IN (
                   SELECT pc.categoria_id
                   FROM detalle_venta dc
                   INNER JOIN ventas vc ON vc.id = dc.venta_id
                   INNER JOIN productos pc ON pc.id = dc.producto_id
                   WHERE vc.cliente_id = %s
               ) AS de_su_interes
        FROM productos p
        INNER JOIN categorias c ON c.id = p.categoria_id
        LEFT JOIN (
            SELECT producto_id, SUM(cantidad) AS total
            FROM detalle_venta
            GROUP BY producto_id
        ) vendidos ON vendidos.producto_id = p.id
        WHERE p.stock > 0
          AND p.id NOT IN (
              SELECT d.producto_id
              FROM detalle_venta d
              INNER JOIN ventas v ON v.id = d.venta_id
              WHERE v.cliente_id = %s
          )
        ORDER BY de_su_interes DESC, vendidos DESC, p.id DESC
        LIMIT %s
        """,
        (cliente_id, cliente_id, SUGERENCIAS_EN_PERFIL)
    )

    sugerencias = cursor.fetchall()

    cursor.close()

    for producto in sugerencias:
        producto["imagen_base64"] = imagen_a_base64(
            producto["imagen"],
            producto["imagen_tipo"]
        )

    return sugerencias


# =========================
# CONTACTO
# =========================

@app.route("/contacto")
def contacto():

    return render_template("contacto.html")


# =========================
# ACERCA DE
# =========================

@app.route("/acercade")
def acercade():

    return render_template("acercade.html")


# =========================
# FUNCIONES DE APOYO (CATÁLOGO Y CARRITO)
# =========================

def imagen_a_base64(imagen, tipo):
    """Convierte los bytes de la imagen guardada en la BD
    a un texto data:URI en base64 para usarlo en <img src="...">."""

    if not imagen:
        return None

    texto_base64 = base64.b64encode(imagen).decode("utf-8")

    return f"data:{tipo or 'image/jpeg'};base64,{texto_base64}"


def obtener_carrito():
    """Regresa el carrito guardado en la sesión.
    Formato: { "id_producto": cantidad }

    Programación defensiva: solo se aceptan ids formados por dígitos
    y cantidades enteras mayores a 0. Cualquier otra cosa se descarta
    antes de que llegue a una consulta SQL."""

    carrito = session.get("carrito", {})

    if not isinstance(carrito, dict):
        return {}

    return {
        str(id_producto): cantidad
        for id_producto, cantidad in carrito.items()
        if str(id_producto).isdigit()
        and isinstance(cantidad, int)
        and cantidad > 0
    }


# =========================
# PREVENCIÓN DE SQL INJECTION
# =========================
#
# Regla del proyecto: NUNCA se pega texto del usuario dentro del SQL.
# Todos los valores viajan como parámetros (%s) en cursor.execute(sql, valores)
# y el conector MySQLdb los escapa. Lo único que se arma en Python son
# los marcadores "%s, %s, %s" de un IN (...), y eso lo hacen estas funciones
# a partir de una lista de enteros ya validados.

def ids_enteros(ids):
    """Convierte una lista de ids a enteros positivos.
    Lanza ValueError si alguno no es un número entero válido."""

    resultado = []

    for valor in ids:

        texto = str(valor)

        if not texto.isdigit() or int(texto) <= 0:
            raise ValueError(f"Id no válido: {texto!r}")

        resultado.append(int(texto))

    return resultado


def marcadores_in(cantidad):
    """Regresa "%s, %s, %s" con tantos marcadores como valores lleve el IN."""

    return ", ".join(["%s"] * cantidad)


def guardar_carrito(carrito):

    session["carrito"] = carrito
    session.modified = True


def contar_carrito():

    return sum(obtener_carrito().values())


# Filtro de Jinja2: {{ producto.precio | moneda }} -> $950,000.00
@app.template_filter("moneda")
def moneda(valor):

    return "${:,.2f}".format(valor or 0)


# Hace que la cantidad del carrito esté disponible en todas las plantillas
@app.context_processor
def datos_globales():

    return {
        "cantidad_carrito": contar_carrito(),
        "es_admin": session.get("rol") == ROL_ADMINISTRADOR,
        "es_personal": es_personal()
    }


def es_personal():
    """True si el usuario es Administrador o Empleado (puede vender en mostrador)."""

    return session.get("rol") in (ROL_ADMINISTRADOR, ROL_EMPLEADO)


# =========================
# CATÁLOGO
# =========================

@app.route("/catalogo")
def catalogo():

    categoria_id = request.args.get("categoria", type=int)

    productos = []
    categorias = []

    try:
        cursor = database.connection.cursor(MySQLdb.cursors.DictCursor)

        cursor.execute("SELECT id, nombre FROM categorias ORDER BY nombre")

        categorias = cursor.fetchall()

        # Consulta parametrizada y FIJA (no se concatena texto):
        # si categoria_id es None (NULL) se muestran todas las categorías.
        cursor.execute(
            """
            SELECT p.id, p.nombre, p.marca, p.precio, p.stock,
                   p.imagen, p.imagen_tipo, c.nombre AS categoria
            FROM productos p
            INNER JOIN categorias c ON c.id = p.categoria_id
            WHERE (%s IS NULL OR p.categoria_id = %s)
            ORDER BY c.nombre, p.nombre
            """,
            (categoria_id, categoria_id)
        )

        productos = cursor.fetchall()

        cursor.close()

    except MySQLdb.Error as error:
        print("Error al cargar el catálogo:", error)

        flash("No se pudo cargar el catálogo. Intenta más tarde.", "error")

    # Convertir cada imagen a base64 para la plantilla
    for producto in productos:
        producto["imagen_base64"] = imagen_a_base64(
            producto["imagen"],
            producto["imagen_tipo"]
        )

    return render_template(
        "catalogo.html",
        productos=productos,
        categorias=categorias,
        categoria_actual=categoria_id
    )


# =========================
# DETALLE DE PRODUCTO
# =========================

@app.route("/producto/<int:producto_id>")
def producto(producto_id):

    try:
        cursor = database.connection.cursor(MySQLdb.cursors.DictCursor)

        cursor.execute(
            """
            SELECT p.id, p.nombre, p.marca, p.descripcion, p.precio, p.stock,
                   p.imagen, p.imagen_tipo, c.nombre AS categoria
            FROM productos p
            INNER JOIN categorias c ON c.id = p.categoria_id
            WHERE p.id = %s
            """,
            (producto_id,)
        )

        producto_encontrado = cursor.fetchone()

        cursor.close()

    except MySQLdb.Error as error:
        print("Error al cargar el producto:", error)

        flash("No se pudo cargar el producto.", "error")

        return redirect(url_for("catalogo"))

    if not producto_encontrado:
        flash("El producto que buscas no existe.", "error")

        return redirect(url_for("catalogo"))

    producto_encontrado["imagen_base64"] = imagen_a_base64(
        producto_encontrado["imagen"],
        producto_encontrado["imagen_tipo"]
    )

    # Cuántas piezas de este producto ya están en el carrito
    en_carrito = obtener_carrito().get(str(producto_id), 0)

    return render_template(
        "producto.html",
        producto=producto_encontrado,
        en_carrito=en_carrito
    )


# =========================
# CARRITO
# =========================

@app.route("/carrito")
def carrito():

    carrito_sesion = obtener_carrito()

    articulos = []
    total = 0

    if carrito_sesion:

        try:
            cursor = database.connection.cursor(MySQLdb.cursors.DictCursor)

            # Un %s por cada producto del carrito: los ids viajan como
            # parámetros, en el texto SQL solo se ponen los marcadores
            ids = ids_enteros(carrito_sesion.keys())

            cursor.execute(
                f"""
                SELECT id, nombre, marca, precio, stock, imagen, imagen_tipo
                FROM productos
                WHERE id IN ({marcadores_in(len(ids))})
                """,
                tuple(ids)
            )

            productos = cursor.fetchall()

            cursor.close()

            carga_correcta = True

        except (MySQLdb.Error, ValueError) as error:
            print("Error al cargar el carrito:", error)

            flash("No se pudo cargar el carrito.", "error")

            productos = []
            carga_correcta = False

        for producto_bd in productos:

            cantidad = carrito_sesion[str(producto_bd["id"])]
            subtotal = producto_bd["precio"] * cantidad

            articulos.append({
                "id": producto_bd["id"],
                "nombre": producto_bd["nombre"],
                "marca": producto_bd["marca"],
                "precio": producto_bd["precio"],
                "stock": producto_bd["stock"],
                "cantidad": cantidad,
                "subtotal": subtotal,
                "imagen_base64": imagen_a_base64(
                    producto_bd["imagen"],
                    producto_bd["imagen_tipo"]
                )
            })

            total += subtotal

        # Quitar del carrito productos que ya no existen en la BD
        ids_validos = {str(articulo["id"]) for articulo in articulos}

        if carga_correcta and set(carrito_sesion) != ids_validos:
            guardar_carrito({
                id_producto: cantidad
                for id_producto, cantidad in carrito_sesion.items()
                if id_producto in ids_validos
            })

    # El personal (admin / empleado) elige a qué cliente le vende
    clientes = []

    if articulos and es_personal():

        try:
            cursor = database.connection.cursor(MySQLdb.cursors.DictCursor)

            cursor.execute(
                """
                SELECT u.id, u.nombre, u.correo
                FROM usuarios u
                INNER JOIN roles r ON r.id = u.rol_id
                WHERE r.nombre = %s
                ORDER BY u.nombre
                """,
                (ROL_CLIENTE,)
            )

            clientes = cursor.fetchall()

            cursor.close()

        except MySQLdb.Error as error:
            print("Error al cargar clientes:", error)

    return render_template(
        "carrito.html",
        articulos=articulos,
        total=total,
        clientes=clientes
    )


def leer_cantidad():
    """Lee la cantidad del formulario; regresa None si no es un entero válido."""

    try:
        cantidad = int(request.form.get("cantidad", 1))

    except ValueError:
        return None

    if cantidad < 1:
        return None

    return cantidad


def obtener_stock(producto_id):
    """Regresa (nombre, stock) del producto o None si no existe."""

    cursor = database.connection.cursor()

    cursor.execute(
        "SELECT nombre, stock FROM productos WHERE id = %s",
        (producto_id,)
    )

    resultado = cursor.fetchone()

    cursor.close()

    return resultado


@app.route("/carrito/agregar/<int:producto_id>", methods=["POST"])
def agregar_carrito(producto_id):

    cantidad = leer_cantidad()

    if cantidad is None:
        flash("La cantidad debe ser un número mayor a 0.", "error")

        return redirect(url_for("producto", producto_id=producto_id))

    try:
        datos_producto = obtener_stock(producto_id)

    except MySQLdb.Error as error:
        print("Error al agregar al carrito:", error)

        flash("No se pudo agregar el producto. Intenta más tarde.", "error")

        return redirect(url_for("catalogo"))

    if not datos_producto:
        flash("El producto no existe.", "error")

        return redirect(url_for("catalogo"))

    nombre, stock = datos_producto

    carrito_sesion = obtener_carrito()
    clave = str(producto_id)

    nueva_cantidad = carrito_sesion.get(clave, 0) + cantidad

    # Validar que no se pida más de lo que hay en stock
    if nueva_cantidad > stock:
        flash(f"Solo hay {stock} pieza(s) de {nombre} disponibles.", "error")

        return redirect(url_for("producto", producto_id=producto_id))

    carrito_sesion[clave] = nueva_cantidad

    guardar_carrito(carrito_sesion)

    flash(f"Agregaste {cantidad} × {nombre} al carrito.", "exito")

    return redirect(url_for("carrito"))


@app.route("/carrito/actualizar/<int:producto_id>", methods=["POST"])
def actualizar_carrito(producto_id):

    carrito_sesion = obtener_carrito()
    clave = str(producto_id)

    if clave not in carrito_sesion:
        return redirect(url_for("carrito"))

    cantidad = leer_cantidad()

    if cantidad is None:
        flash("La cantidad debe ser un número mayor a 0.", "error")

        return redirect(url_for("carrito"))

    try:
        datos_producto = obtener_stock(producto_id)

    except MySQLdb.Error as error:
        print("Error al actualizar el carrito:", error)

        flash("No se pudo actualizar el carrito.", "error")

        return redirect(url_for("carrito"))

    if datos_producto and cantidad > datos_producto[1]:
        flash(f"Solo hay {datos_producto[1]} pieza(s) disponibles.", "error")

        return redirect(url_for("carrito"))

    carrito_sesion[clave] = cantidad

    guardar_carrito(carrito_sesion)

    flash("Carrito actualizado.", "exito")

    return redirect(url_for("carrito"))


@app.route("/carrito/eliminar/<int:producto_id>", methods=["POST"])
def eliminar_carrito(producto_id):

    carrito_sesion = obtener_carrito()

    if carrito_sesion.pop(str(producto_id), None) is not None:
        guardar_carrito(carrito_sesion)

        flash("Producto eliminado del carrito.", "exito")

    return redirect(url_for("carrito"))


@app.route("/carrito/vaciar", methods=["POST"])
def vaciar_carrito():

    guardar_carrito({})

    flash("Vaciaste el carrito.", "exito")

    return redirect(url_for("carrito"))


# =========================
# COMPRAR (REGISTRAR VENTA)
# =========================

class ErrorDeVenta(Exception):
    """Error de reglas de negocio (stock, cliente) que cancela la venta."""


@app.route("/carrito/comprar", methods=["POST"])
@login_requerido
def comprar():

    carrito_sesion = obtener_carrito()

    if not carrito_sesion:
        flash("Tu carrito está vacío.", "error")

        return redirect(url_for("carrito"))

    # ¿Quién vende y a quién?
    if es_personal():
        # Venta en mostrador: el empleado / admin es el vendedor
        vendedor_id = session["usuario_id"]
        cliente_texto = request.form.get("cliente_id", "").strip()
        cliente_id = int(cliente_texto) if cliente_texto.isdigit() else None

    else:
        # Compra en línea: el cliente se compra a sí mismo, sin vendedor
        vendedor_id = None
        cliente_id = session["usuario_id"]

    cursor = None

    try:
        cursor = database.connection.cursor(MySQLdb.cursors.DictCursor)

        # ---------- INICIO DE LA TRANSACCIÓN ----------
        # Todo lo de abajo se guarda junto con COMMIT o se deshace
        # completo con ROLLBACK (Atomicidad del modelo ACID).

        # Validar que el cliente elegido exista y sea Cliente
        if es_personal() and cliente_id:

            cursor.execute(
                """
                SELECT u.id
                FROM usuarios u
                INNER JOIN roles r ON r.id = u.rol_id
                WHERE u.id = %s AND r.nombre = %s
                """,
                (cliente_id, ROL_CLIENTE)
            )

            if not cursor.fetchone():
                raise ErrorDeVenta("El cliente seleccionado no es válido.")

        # Bloquear los productos del carrito (FOR UPDATE) para que nadie
        # más cambie su stock mientras se registra esta venta (Aislamiento)
        ids = ids_enteros(carrito_sesion.keys())

        cursor.execute(
            f"""
            SELECT id, nombre, precio, stock
            FROM productos
            WHERE id IN ({marcadores_in(len(ids))})
            FOR UPDATE
            """,
            tuple(ids)
        )

        productos = {str(producto["id"]): producto for producto in cursor.fetchall()}

        # Validar stock de cada producto (Consistencia)
        total = 0

        for id_producto, cantidad in carrito_sesion.items():

            producto_bd = productos.get(id_producto)

            if not producto_bd:
                raise ErrorDeVenta("Un producto de tu carrito ya no existe.")

            if cantidad > producto_bd["stock"]:
                raise ErrorDeVenta(
                    f"Solo hay {producto_bd['stock']} pieza(s) de "
                    f"{producto_bd['nombre']}. Ajusta tu carrito."
                )

            total += producto_bd["precio"] * cantidad

        # Guardar la venta
        cursor.execute(
            """
            INSERT INTO ventas (vendedor_id, cliente_id, total)
            VALUES (%s, %s, %s)
            """,
            (vendedor_id, cliente_id, total)
        )

        venta_id = cursor.lastrowid

        # Guardar el detalle y descontar el stock
        for id_producto, cantidad in carrito_sesion.items():

            producto_bd = productos[id_producto]

            cursor.execute(
                """
                INSERT INTO detalle_venta (venta_id, producto_id, cantidad, precio_unitario)
                VALUES (%s, %s, %s, %s)
                """,
                (venta_id, producto_bd["id"], cantidad, producto_bd["precio"])
            )

            cursor.execute(
                """
                UPDATE productos
                SET stock = stock - %s
                WHERE id = %s AND stock >= %s
                """,
                (cantidad, producto_bd["id"], cantidad)
            )

            if cursor.rowcount != 1:
                raise ErrorDeVenta(f"No hay suficiente stock de {producto_bd['nombre']}.")

        # Todo salió bien: se guarda de forma permanente (Durabilidad)
        database.connection.commit()

        # ---------- FIN DE LA TRANSACCIÓN ----------

    except (ErrorDeVenta, ValueError) as error:
        database.connection.rollback()

        flash(str(error), "error")

        return redirect(url_for("carrito"))

    except MySQLdb.Error as error:
        database.connection.rollback()

        print("Error al registrar la venta:", error)

        flash("No se pudo completar la compra. No se cobró nada, intenta de nuevo.", "error")

        return redirect(url_for("carrito"))

    finally:
        if cursor:
            cursor.close()

    # Vaciar el carrito después de comprar
    guardar_carrito({})

    flash(f"¡Compra realizada! Tu número de venta es #{venta_id}.", "exito")

    return redirect(url_for("ver_venta", venta_id=venta_id))


# =========================
# HISTORIAL DE VENTAS
# =========================

def consultar_ventas(cliente_id=None):
    """Regresa la lista de ventas con su cliente, vendedor y piezas.

    cliente_id = None  -> todas las ventas (historial del personal)
    cliente_id = 5     -> solo las compras del cliente 5 (Mis compras)

    La consulta es FIJA y parametrizada: el filtro viaja como %s."""

    cursor = database.connection.cursor(MySQLdb.cursors.DictCursor)

    cursor.execute(
        """
        SELECT v.id, v.fecha, v.total,
               c.nombre AS cliente,
               e.nombre AS vendedor,
               COALESCE(SUM(d.cantidad), 0) AS piezas
        FROM ventas v
        LEFT JOIN usuarios c ON c.id = v.cliente_id
        LEFT JOIN usuarios e ON e.id = v.vendedor_id
        LEFT JOIN detalle_venta d ON d.venta_id = v.id
        WHERE (%s IS NULL OR v.cliente_id = %s)
        GROUP BY v.id, v.fecha, v.total, c.nombre, e.nombre
        ORDER BY v.fecha DESC, v.id DESC
        """,
        (cliente_id, cliente_id)
    )

    ventas = cursor.fetchall()

    cursor.close()

    return ventas


@app.route("/ventas")
@rol_requerido(ROL_ADMINISTRADOR, ROL_EMPLEADO)
def ventas():

    try:
        lista_ventas = consultar_ventas()

    except MySQLdb.Error as error:
        print("Error al cargar las ventas:", error)

        flash("No se pudieron cargar las ventas.", "error")

        lista_ventas = []

    return render_template(
        "ventas.html",
        titulo="Historial de ventas",
        ventas=lista_ventas,
        total_vendido=sum(venta["total"] for venta in lista_ventas),
        es_historial=True
    )


@app.route("/mis-compras")
@login_requerido
def mis_compras():

    try:
        lista_ventas = consultar_ventas(cliente_id=session["usuario_id"])

    except MySQLdb.Error as error:
        print("Error al cargar las compras:", error)

        flash("No se pudieron cargar tus compras.", "error")

        lista_ventas = []

    return render_template(
        "ventas.html",
        titulo="Mis compras",
        ventas=lista_ventas,
        total_vendido=sum(venta["total"] for venta in lista_ventas),
        es_historial=False
    )


# =========================
# TICKET DE UNA VENTA
# =========================

@app.route("/ventas/<int:venta_id>")
@login_requerido
def ver_venta(venta_id):

    try:
        cursor = database.connection.cursor(MySQLdb.cursors.DictCursor)

        cursor.execute(
            """
            SELECT v.id, v.fecha, v.total, v.cliente_id,
                   c.nombre AS cliente, c.correo AS cliente_correo,
                   e.nombre AS vendedor
            FROM ventas v
            LEFT JOIN usuarios c ON c.id = v.cliente_id
            LEFT JOIN usuarios e ON e.id = v.vendedor_id
            WHERE v.id = %s
            """,
            (venta_id,)
        )

        venta = cursor.fetchone()

        detalle = []

        if venta:
            cursor.execute(
                """
                SELECT p.nombre, p.marca, d.cantidad, d.precio_unitario, d.subtotal
                FROM detalle_venta d
                INNER JOIN productos p ON p.id = d.producto_id
                WHERE d.venta_id = %s
                ORDER BY d.id
                """,
                (venta_id,)
            )

            detalle = cursor.fetchall()

        cursor.close()

    except MySQLdb.Error as error:
        print("Error al cargar la venta:", error)

        flash("No se pudo cargar la venta.", "error")

        return redirect(url_for("inicio"))

    # Un cliente solo puede ver sus propias compras
    if not venta or (not es_personal() and venta["cliente_id"] != session["usuario_id"]):
        flash("Esa venta no existe o no tienes permiso para verla.", "error")

        return redirect(url_for("inicio"))

    return render_template(
        "venta.html",
        venta=venta,
        detalle=detalle
    )


# =========================
# AGREGAR PRODUCTO
# =========================

# Firmas (primeros bytes) de los formatos de imagen permitidos.
# Así se revisa el contenido real del archivo y no solo su extensión.
FIRMAS_IMAGEN = [
    (b"\xff\xd8\xff", "image/jpeg"),
    (b"\x89PNG\r\n\x1a\n", "image/png"),
    (b"GIF87a", "image/gif"),
    (b"GIF89a", "image/gif"),
]


def detectar_tipo_imagen(datos):
    """Regresa el tipo MIME de la imagen o None si no es una imagen permitida."""

    for firma, tipo in FIRMAS_IMAGEN:
        if datos.startswith(firma):
            return tipo

    # WEBP: empieza con RIFF y en el byte 8 dice WEBP
    if datos[:4] == b"RIFF" and datos[8:12] == b"WEBP":
        return "image/webp"

    return None


def obtener_categorias():

    cursor = database.connection.cursor(MySQLdb.cursors.DictCursor)

    cursor.execute("SELECT id, nombre FROM categorias ORDER BY nombre")

    categorias = cursor.fetchall()

    cursor.close()

    return categorias


def validar_producto(categorias):
    """Lee y valida los datos del formulario de producto (agregar y editar).
    Regresa (datos, errores): datos trae los valores ya limpios
    y errores es la lista de mensajes para el usuario."""

    nombre = request.form.get("nombre", "").strip()
    marca = request.form.get("marca", "").strip()
    descripcion = request.form.get("descripcion", "").strip()
    precio_texto = request.form.get("precio", "").strip()
    stock_texto = request.form.get("stock", "").strip()
    categoria_texto = request.form.get("categoria_id", "").strip()
    archivo = request.files.get("imagen")

    errores = []

    precio = None
    stock = None

    # Validar textos
    if not nombre or len(nombre) > 100:
        errores.append("El nombre es obligatorio (máximo 100 caracteres).")

    if not marca or len(marca) > 60:
        errores.append("La marca es obligatoria (máximo 60 caracteres).")

    # Validar precio
    try:
        precio = round(float(precio_texto), 2)

        if precio < 0 or precio > 99999999.99:
            raise ValueError

    except ValueError:
        errores.append("El precio debe ser un número mayor o igual a 0.")

    # Validar stock
    try:
        stock = int(stock_texto)

        if stock < 0:
            raise ValueError

    except ValueError:
        errores.append("El stock debe ser un número entero mayor o igual a 0.")

    # Validar categoría (que exista en la BD)
    ids_categorias = {str(categoria["id"]) for categoria in categorias}

    if categoria_texto not in ids_categorias:
        errores.append("Selecciona una categoría válida.")

    # Validar imagen (opcional)
    imagen = None
    imagen_tipo = None

    if archivo and archivo.filename:

        imagen = archivo.read()
        imagen_tipo = detectar_tipo_imagen(imagen)

        if not imagen_tipo:
            errores.append("La imagen debe ser JPG, PNG, GIF o WEBP.")

    datos = {
        "nombre": nombre,
        "marca": marca,
        "descripcion": descripcion or None,
        "precio": precio,
        "stock": stock,
        "imagen": imagen,
        "imagen_tipo": imagen_tipo,
        "categoria_id": int(categoria_texto) if categoria_texto.isdigit() else None
    }

    return datos, errores


@app.route("/productos/agregar", methods=["GET", "POST"])
@rol_requerido(ROL_ADMINISTRADOR)
def agregar_producto():

    try:
        categorias = obtener_categorias()

    except MySQLdb.Error as error:
        print("Error al cargar categorías:", error)

        flash("No se pudo conectar con la base de datos.", "error")

        return redirect(url_for("catalogo"))

    if request.method == "POST":

        datos, errores = validar_producto(categorias)

        if errores:

            for error in errores:
                flash(error, "error")

            return render_template(
                "agregar_producto.html",
                categorias=categorias,
                datos=request.form,
                producto=None
            )

        # Guardar producto en MariaDB
        try:
            cursor = database.connection.cursor()

            cursor.execute(
                """
                INSERT INTO productos
                    (nombre, marca, descripcion, precio, stock,
                     imagen, imagen_tipo, categoria_id)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    datos["nombre"],
                    datos["marca"],
                    datos["descripcion"],
                    datos["precio"],
                    datos["stock"],
                    datos["imagen"],
                    datos["imagen_tipo"],
                    datos["categoria_id"]
                )
            )

            nuevo_id = cursor.lastrowid

            database.connection.commit()

            cursor.close()

        except MySQLdb.Error as error:
            database.connection.rollback()

            print("Error al guardar el producto:", error)

            flash("No se pudo guardar el producto. Intenta de nuevo.", "error")

            return render_template(
                "agregar_producto.html",
                categorias=categorias,
                datos=request.form,
                producto=None
            )

        flash(f"Producto \"{datos['nombre']}\" agregado correctamente.", "exito")

        return redirect(url_for("producto", producto_id=nuevo_id))

    return render_template(
        "agregar_producto.html",
        categorias=categorias,
        datos={},
        producto=None
    )


# =========================
# EDITAR PRODUCTO
# =========================

@app.route("/productos/<int:producto_id>/editar", methods=["GET", "POST"])
@rol_requerido(ROL_ADMINISTRADOR)
def editar_producto(producto_id):

    # Cargar categorías y el producto actual
    try:
        categorias = obtener_categorias()

        cursor = database.connection.cursor(MySQLdb.cursors.DictCursor)

        cursor.execute(
            """
            SELECT id, nombre, marca, descripcion, precio, stock,
                   imagen, imagen_tipo, categoria_id
            FROM productos
            WHERE id = %s
            """,
            (producto_id,)
        )

        producto_actual = cursor.fetchone()

        cursor.close()

    except MySQLdb.Error as error:
        print("Error al cargar el producto a editar:", error)

        flash("No se pudo conectar con la base de datos.", "error")

        return redirect(url_for("catalogo"))

    if not producto_actual:
        flash("El producto que quieres editar no existe.", "error")

        return redirect(url_for("catalogo"))

    producto_actual["imagen_base64"] = imagen_a_base64(
        producto_actual["imagen"],
        producto_actual["imagen_tipo"]
    )

    if request.method == "POST":

        datos, errores = validar_producto(categorias)

        if errores:

            for error in errores:
                flash(error, "error")

            return render_template(
                "agregar_producto.html",
                categorias=categorias,
                datos=request.form,
                producto=producto_actual
            )

        # Actualizar en MariaDB.
        # Si no se subió imagen nueva, COALESCE deja la que ya tenía.
        try:
            cursor = database.connection.cursor()

            cursor.execute(
                """
                UPDATE productos
                SET nombre = %s,
                    marca = %s,
                    descripcion = %s,
                    precio = %s,
                    stock = %s,
                    imagen = COALESCE(%s, imagen),
                    imagen_tipo = COALESCE(%s, imagen_tipo),
                    categoria_id = %s
                WHERE id = %s
                """,
                (
                    datos["nombre"],
                    datos["marca"],
                    datos["descripcion"],
                    datos["precio"],
                    datos["stock"],
                    datos["imagen"],
                    datos["imagen_tipo"],
                    datos["categoria_id"],
                    producto_id
                )
            )

            database.connection.commit()

            cursor.close()

        except MySQLdb.Error as error:
            database.connection.rollback()

            print("Error al actualizar el producto:", error)

            flash("No se pudo actualizar el producto. Intenta de nuevo.", "error")

            return render_template(
                "agregar_producto.html",
                categorias=categorias,
                datos=request.form,
                producto=producto_actual
            )

        flash(f"Producto \"{datos['nombre']}\" actualizado correctamente.", "exito")

        return redirect(url_for("producto", producto_id=producto_id))

    # GET: el formulario aparece lleno con los datos actuales
    datos_iniciales = {
        "nombre": producto_actual["nombre"],
        "marca": producto_actual["marca"],
        "descripcion": producto_actual["descripcion"] or "",
        "precio": str(producto_actual["precio"]),
        "stock": str(producto_actual["stock"]),
        "categoria_id": str(producto_actual["categoria_id"])
    }

    return render_template(
        "agregar_producto.html",
        categorias=categorias,
        datos=datos_iniciales,
        producto=producto_actual
    )


# =========================
# ELIMINAR PRODUCTO
# =========================

# Código de MariaDB cuando una llave foránea impide borrar (ON DELETE RESTRICT)
ERROR_LLAVE_FORANEA = 1451


@app.route("/productos/<int:producto_id>/eliminar", methods=["POST"])
@rol_requerido(ROL_ADMINISTRADOR)
def eliminar_producto(producto_id):

    try:
        cursor = database.connection.cursor()

        cursor.execute(
            "SELECT nombre FROM productos WHERE id = %s",
            (producto_id,)
        )

        fila = cursor.fetchone()

        if not fila:
            cursor.close()

            flash("El producto que quieres eliminar no existe.", "error")

            return redirect(url_for("catalogo"))

        nombre = fila[0]

        cursor.execute(
            "DELETE FROM productos WHERE id = %s",
            (producto_id,)
        )

        database.connection.commit()

        cursor.close()

    except MySQLdb.IntegrityError as error:
        database.connection.rollback()

        print("No se pudo eliminar el producto:", error)

        # El producto aparece en tickets de venta: la BD no deja borrarlo
        if error.args and error.args[0] == ERROR_LLAVE_FORANEA:
            flash(
                "No se puede eliminar porque ya aparece en ventas registradas. "
                "Si ya no se vende, edítalo y pon su stock en 0.",
                "error"
            )

        else:
            flash("No se pudo eliminar el producto.", "error")

        return redirect(url_for("producto", producto_id=producto_id))

    except MySQLdb.Error as error:
        database.connection.rollback()

        print("Error al eliminar el producto:", error)

        flash("No se pudo eliminar el producto. Intenta de nuevo.", "error")

        return redirect(url_for("producto", producto_id=producto_id))

    # Quitarlo también del carrito de esta sesión
    carrito_sesion = obtener_carrito()

    if carrito_sesion.pop(str(producto_id), None) is not None:
        guardar_carrito(carrito_sesion)

    flash(f"Producto \"{nombre}\" eliminado correctamente.", "exito")

    return redirect(url_for("catalogo"))


# Si suben un archivo más grande que MAX_CONTENT_LENGTH
@app.errorhandler(413)
def archivo_muy_grande(error):

    flash("La imagen es muy grande. El máximo es 2 MB.", "error")

    # Regresar al mismo formulario (agregar o editar)
    return redirect(request.path)


# =========================
# PÁGINAS DE ERROR
# =========================

@app.errorhandler(404)
def pagina_no_encontrada(error):

    return render_template(
        "error.html",
        codigo=404,
        icono="fa-car-burst",
        titulo_error="Página no encontrada",
        mensaje="La página que buscas no existe o se movió de lugar."
    ), 404


@app.errorhandler(500)
def error_del_servidor(error):

    print("Error interno del servidor:", error)

    return render_template(
        "error.html",
        codigo=500,
        icono="fa-screwdriver-wrench",
        titulo_error="Error del servidor",
        mensaje="Algo salió mal de nuestro lado. Intenta de nuevo en unos minutos."
    ), 500


# =========================
# SERVIDOR
# =========================

if __name__ == "__main__":
    # debug=False: con debug=True Flask enseña su depurador en lugar de la página 500
    app.run(host="0.0.0.0", port=8080, debug=False)