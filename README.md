# Moon-cars 🚗

Sistema web de venta de **automóviles y refacciones** con punto de venta para la pyme **Moon-cars** (Querétaro, México).

Proyecto final de la materia **Lenguajes de Programación (ISC0423)**.

---

## Funcionalidades

- **Catálogo** de carros y refacciones con imágenes guardadas en la base de datos, filtro por categoría y detalle de cada producto.
- **Carrito de compras** guardado en la sesión: agregar, cambiar cantidad, quitar y vaciar.
- **Compra** con transacción ACID (`commit` / `rollback`): se descuenta el stock y se genera un **ticket**.
- **Inicio de sesión y registro** con contraseñas cifradas (hash) y opción "Recordarme".
- **Roles (RBAC)**: Administrador, Empleado y Cliente; también se puede entrar como invitado.
- **CRUD de productos** (solo Administrador): agregar, editar y eliminar, con subida de imagen.
- **Historial de ventas** (Administrador y Empleado) y **Mis compras** (Cliente).
- Páginas de error **404** y **500** con el diseño del sitio.
- Diseño **responsivo** (320 px a 1920 px) con validación visual de formularios.
- Protección contra **SQL Injection** con consultas parametrizadas y pruebas automáticas.

---

## Tecnologías

| Parte | Tecnología |
|---|---|
| Backend | Python 3 + **Flask** |
| Plantillas | **Jinja2** (herencia con `extends`, `for`, `if`) |
| Base de datos | **MariaDB / MySQL** (XAMPP) con `Flask-MySQLdb` |
| Interfaz | **Bootstrap 5.3**, **FontAwesome 6.5**, CSS3 (Flexbox y Grid) |
| Seguridad | `werkzeug.security` (hash de contraseñas), sesiones firmadas |

---

## Estructura del proyecto

```
moon-cars/
├── python.py                  # Aplicación Flask (todas las rutas)
├── seguridad.py               # Decoradores de acceso: login_requerido, rol_requerido
├── config_server.py           # Configuración de la BD y de la sesión
├── requirements.txt           # Librerías de Python
├── database/carros.sql        # Estructura de la BD + datos de prueba
├── pruebas/
│   └── prueba_sql_injection.py  # Pruebas de ataques de SQL Injection
├── static/
│   ├── style.css              # Estilos de la marca (sobre Bootstrap)
│   └── img/                   # Imágenes del sitio
└── templates/                 # Páginas HTML (Jinja2)
```

### Base de datos (6 tablas)

| Tabla | Para qué sirve |
|---|---|
| `roles` | Administrador, Empleado, Cliente |
| `usuarios` | Cuentas (con rol) |
| `categorias` | Carros, Refacciones |
| `productos` | Productos con precio, stock e imagen |
| `ventas` | Encabezado de cada venta (cliente, vendedor, total, fecha) |
| `detalle_venta` | Productos de cada venta |

---

## Instalación en Windows (XAMPP)

### 1. Requisitos

- [Python 3](https://www.python.org/downloads/) (marcar *Add Python to PATH* al instalar)
- [XAMPP](https://www.apachefriends.org/) (MariaDB / MySQL)
- [Git](https://git-scm.com/)

### 2. Descargar el proyecto

```powershell
git clone https://github.com/Monserrat-nx/moon-cars.git
cd moon-cars
```

### 3. Crear el entorno virtual e instalar librerías

```powershell
python -m venv .carros
.carros\Scripts\activate
pip install -r requirements.txt
```

### 4. Crear la base de datos

1. Abrir el **Panel de control de XAMPP** e iniciar **MySQL**.
2. Importar el script (crea la BD `carros` con sus tablas y datos de prueba):

```powershell
C:\xampp\mysql\bin\mysql.exe -u root --default-character-set=utf8mb4 < database\carros.sql
```

> También se puede importar desde **phpMyAdmin** (http://localhost/phpmyadmin) → *Importar* → `database/carros.sql`.

Si tu MySQL tiene contraseña o usa otro puerto, cámbialo en `config_server.py`.

### 5. Correr la aplicación

```powershell
python python.py
```

Abrir en el navegador: **http://localhost:8080**

> La app escucha en `0.0.0.0:8080`, así que también se puede abrir desde otro equipo de la misma red con la IP de la computadora.

---

## Usuarios de prueba

| Rol | Correo | Contraseña |
|---|---|---|
| Administrador | admin@mooncars.com | Admin123! |
| Empleado | empleado@mooncars.com | Empleado123! |
| Cliente | cliente@mooncars.com | Cliente123! |

### Qué puede hacer cada rol

| Acción | Invitado | Cliente | Empleado | Administrador |
|---|:-:|:-:|:-:|:-:|
| Ver catálogo y carrito | ✅ | ✅ | ✅ | ✅ |
| Comprar | — | ✅ | ✅ | ✅ |
| Ver sus compras | — | ✅ | ✅ | ✅ |
| Ver historial de ventas | — | — | ✅ | ✅ |
| Agregar, editar y eliminar productos | — | — | — | ✅ |

---

## Pruebas de SQL Injection

Con el servidor de MySQL encendido:

```powershell
python pruebas\prueba_sql_injection.py
```

Lanza 73 ataques contra las rutas de la aplicación; todos deben salir como **PASA**.

---

## Integrante

| Nombre | GitHub |
|---|---|
| Neylan Monserrat Márquez Urzúa | [@Monserrat-nx](https://github.com/Monserrat-nx) |

---

## Créditos de imágenes

Las fotos de los productos de prueba están guardadas dentro de `database/carros.sql`.

| Producto | Foto | Autor | Licencia |
|---|---|---|---|
| Llanta Michelin | [Ford Wheel with Michelin Primacy AS Tire](https://commons.wikimedia.org/wiki/File:Ford_Wheel_with_Michelin_Primacy_AS_Tire.jpg) | TaurusEmerald | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0) |
| Batería LTH | [Photo-CarBattery](https://commons.wikimedia.org/wiki/File:Photo-CarBattery.jpg) | Shaddack | Dominio público |
| Versa | [2020 Nissan Versa S 1.6l.jpg](https://commons.wikimedia.org/wiki/File:2020_Nissan_Versa_S_1.6l.jpg) | Ghostofakina | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0) |
| Aveo LT | [Chevrolet Aveo LT Sedan - Denpasar, 4 Mei 2018 - depan.jpg](https://commons.wikimedia.org/wiki/File:Chevrolet_Aveo_LT_Sedan_-_Denpasar,_4_Mei_2018_-_depan.jpg) | Sabung.hamster | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0) |
| Corolla LE | [2020 Toyota Corolla LE sedan.jpg](https://commons.wikimedia.org/wiki/File:2020_Toyota_Corolla_LE_sedan.jpg) | Ee2mba | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0) |
| Civic LX | [2022 Honda Civic LX Sedan, front right, 11-02-2022.jpg](https://commons.wikimedia.org/wiki/File:2022_Honda_Civic_LX_Sedan,_front_right,_11-02-2022.jpg) | MercurySable99 | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0) |
| Mazda3 Sedán | [Osaka Auto Messe 2019 (382) - Mazda3 SEDAN (BP).jpg](https://commons.wikimedia.org/wiki/File:Osaka_Auto_Messe_2019_(382)_-_Mazda3_SEDAN_(BP).jpg) | Tokumeigakarinoaoshima | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0) |
| Golf GTI | [VOLKSWAGEN GOLF GTI (Mk7, Typ 5G) MACAU.jpg](https://commons.wikimedia.org/wiki/File:VOLKSWAGEN_GOLF_GTI_(Mk7,_Typ_5G)_MACAU.jpg) | Dinkun Chen | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0) |
| Rio Sedán | [Kia Rio Sedan YB.jpg](https://commons.wikimedia.org/wiki/File:Kia_Rio_Sedan_YB.jpg) | Bull-Doser | Public domain |
| Tucson Híbrida | [Hyundai Tucson (NX4) PHEV IMG 4375.jpg](https://commons.wikimedia.org/wiki/File:Hyundai_Tucson_(NX4)_PHEV_IMG_4375.jpg) | Alexander Migl | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0) |
| Camaro SS | [2019 Chevrolet Camaro SS (44586).jpg](https://commons.wikimedia.org/wiki/File:2019_Chevrolet_Camaro_SS_(44586).jpg) | Calreyn88 | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0) |
| Hilux GR Sport | [Toyota HiLux GR Sport 1X7A7281.jpg](https://commons.wikimedia.org/wiki/File:Toyota_HiLux_GR_Sport_1X7A7281.jpg) | Alexander-93 | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0) |
| Balatas de Freno (juego) | [Brake pad.jpg](https://commons.wikimedia.org/wiki/File:Brake_pad.jpg) | A7N8X | [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0) |
| Disco de Freno (par) | [Discos de freno de Renault Clio - (3).jpg](https://commons.wikimedia.org/wiki/File:Discos_de_freno_de_Renault_Clio_-_(3).jpg) | Just a Man | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0) |
| Filtro de Aceite | [Bosch Oil Filter.JPG](https://commons.wikimedia.org/wiki/File:Bosch_Oil_Filter.JPG) | Schumi4ever | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0) |
| Filtro de Aire | [Air filter for Toyota 1KR-FE.jpg](https://commons.wikimedia.org/wiki/File:Air_filter_for_Toyota_1KR-FE.jpg) | Ilya Plekhanov | [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0) |
| Bujía | [Bujía Bosch Yttrium Super Plus.JPG](https://commons.wikimedia.org/wiki/File:Buj%C3%ADa_Bosch_Yttrium_Super_Plus.JPG) | Schumi4ever | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0) |
| Amortiguador Delantero | [Amortiguador Corven Renault Clio - (4).jpg](https://commons.wikimedia.org/wiki/File:Amortiguador_Corven_Renault_Clio_-_(4).jpg) | Just a Man | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0) |
| Alternador | [Alternator.jpg](https://commons.wikimedia.org/wiki/File:Alternator.jpg) | Angelsharum | [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0) |
| Radiador | [Radiateur r4.JPG](https://commons.wikimedia.org/wiki/File:Radiateur_r4.JPG) | Snoopy1974 | Public domain |
| Faro Delantero | [1a Alfa Romeo 159 (gruppo ottico anteriore).JPG](https://commons.wikimedia.org/wiki/File:1a_Alfa_Romeo_159_(gruppo_ottico_anteriore).JPG) | Pava | [CC0](http://creativecommons.org/publicdomain/zero/1.0/deed.en) |
| Limpiaparabrisas (par) | [Car windshield wiper displayed.jpg](https://commons.wikimedia.org/wiki/File:Car_windshield_wiper_displayed.jpg) | Shixart1985 | [CC BY 2.0](https://creativecommons.org/licenses/by/2.0) |

Fuente: [Wikimedia Commons](https://commons.wikimedia.org). Las imágenes se redujeron a 960 px de ancho. Todas tienen licencia libre (dominio público o Creative Commons).
