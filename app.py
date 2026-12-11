
import base64
import datetime
from datetime import datetime, timedelta
import os
import random
import re
import json
import shutil
import io
import secrets
import hmac
from kova_assistant import obtener_respuesta
from kova_pdf import generar_expediente_pdf
from flask import send_file

from flask import (
    Flask,
    jsonify,
    request,
    render_template,
    send_from_directory,
    session,
    redirect
)

from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)

from werkzeug.utils import secure_filename
from werkzeug.middleware.proxy_fix import ProxyFix

from datetime import timedelta as session_timedelta

from flask_cors import CORS
from flask_mail import Mail, Message

from google.auth.transport import requests as google_requests
from google.oauth2 import id_token

import mysql.connector
import requests

from twilio.rest import Client

from pathlib import Path
from uuid import uuid4
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from PIL import Image, UnidentifiedImageError
from rembg import remove

from functools import wraps
from hmac import compare_digest

from datetime import timedelta as session_timedelta
from flask_cors import CORS
from flask_mail import Mail, Message
from google.auth.transport import requests as google_requests
from google.oauth2 import id_token
import mysql.connector
import requests
from twilio.rest import Client
import json
from werkzeug.utils import secure_filename

import shutil
from pathlib import Path
from uuid import uuid4
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from PIL import Image, UnidentifiedImageError
import io
from rembg import remove
from werkzeug.middleware.proxy_fix import ProxyFix
from functools import wraps
from hmac import compare_digest

import secrets
import hmac

from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)

def ejecutar_ia_propia(input_path, output_path, efecto):
    """
    Composición local avanzada con IA (rembg + PIL):
    Elimina el fondo de la mascota y la integra con los accesorios/escenarios 
    según el efecto seleccionado (Verano Caribeño, Bambí Zen, Festival Nocturno, Orgullo Tricolor).
    """
    try:
        print(f"Iniciando composición local para el efecto: {efecto}...")
        
        # 1. Remover fondo con rembg
        with open(input_path, 'rb') as i:
            input_data = i.read()
        
        output_data = remove(input_data)
        mascota_sin_fondo = Image.open(io.BytesIO(output_data)).convert("RGBA")

        base_dir = os.path.dirname(os.path.abspath(__file__))
        fondos_dir = os.path.join(base_dir, 'static', 'fondos')

        efecto_lower = efecto.lower()

        # 2. Selección de fondo según la clave del efecto
        if "verano" in efecto_lower or "playa" in efecto_lower:
            fondo_filename = "fondo_verano.jpg"
        elif "bambi" in efecto_lower or "kimono" in efecto_lower or "zen" in efecto_lower:
            fondo_filename = "fondo_zen.jpg"
        elif "festival" in efecto_lower or "cerezo" in efecto_lower:
            fondo_filename = "fondo_festival.jpg"
        elif "mexico" in efecto_lower or "camiseta" in efecto_lower or "tricolor" in efecto_lower:
            fondo_filename = "fondo_tricolor.jpg"
        else:
            fondo_filename = "fondo_verano.jpg"

        fondo_path = os.path.join(fondos_dir, fondo_filename)

        # Si no se encuentra el archivo de fondo, se genera un lienzo blanco sólido para evitar fondo negro
        if not os.path.exists(fondo_path):
            print(f"⚠️ Fondo no encontrado en {fondo_path}. Usando lienzo blanco por defecto.")
            lienzo = Image.new("RGBA", (800, 800), (255, 255, 255, 255))
        else:
            lienzo = Image.open(fondo_path).convert("RGBA")
            lienzo = lienzo.resize((800, 800), Image.Resampling.LANCZOS)

        # 3. Escalar a la mascota proporcionalmente para que encaje bien en el escenario
        max_size = 500
        ratio = float(max_size) / max(mascota_sin_fondo.width, mascota_sin_fondo.height)
        new_size = (int(mascota_sin_fondo.width * ratio), int(mascota_sin_fondo.height * ratio))
        mascota_resaltada = mascota_sin_fondo.resize(new_size, Image.Resampling.LANCZOS)

        # 4. Ajuste de posición (centrado horizontalmente en la parte inferior sobre el flotador o vestuario)
        pos_x = (lienzo.width - mascota_resaltada.width) // 2
        pos_y = lienzo.height - mascota_resaltada.height - 50

        # 5. Fusionar la mascota sobre el lienzo usando la capa Alpha como máscara
        lienzo.paste(mascota_resaltada, (pos_x, pos_y), mascota_resaltada)

        # 6. Convertir a RGB y guardar como JPEG limpio
        final_img = lienzo.convert("RGB")
        final_img.save(output_path, "JPEG", quality=95)
        return True

    except Exception as e:
        print(f"--- ERROR EN COMPOSICIÓN DE EFECTO: {str(e)} ---")
        # En caso de falla grave, crear una copia limpia convertida a RGB
        try:
            img_backup = Image.open(input_path).convert("RGB")
            img_backup.save(output_path, "JPEG", quality=90)
        except Exception:
            shutil.copyfile(input_path, output_path)
        return False

        

# 1. Instancia de Flask y soporte CORS
app = Flask(__name__)

if os.getenv("KOVA_TRUST_PROXY", "false").lower() == "true":
    app.wsgi_app = ProxyFix(
        app.wsgi_app,
        x_for=1,
        x_proto=1,
        x_host=1
    )

app.config.update(
        SECRET_KEY=os.environ["KOVA_SECRET_KEY"],
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=os.getenv("KOVA_HTTPS", "false").lower() == "true",
    PERMANENT_SESSION_LIFETIME=session_timedelta(hours=12),
)


# ============================================================
# KOVA - CONFIGURACION DE ORIGENES AUTORIZADOS
# ============================================================

KOVA_PRODUCCION = (
    os.getenv("KOVA_HTTPS", "false").lower() == "true"
)

KOVA_ORIGEN_PUBLICO = os.getenv(
    "KOVA_ALLOWED_ORIGIN", ""
).strip().rstrip("/")

if KOVA_PRODUCCION:

    ORIGENES_PERMITIDOS = {
        KOVA_ORIGEN_PUBLICO
    } if KOVA_ORIGEN_PUBLICO else set()

else:

    ORIGENES_PERMITIDOS = {
        "http://localhost:5000",
        "http://127.0.0.1:5000"
    }


# Configuracion CORS
CORS(
    app,
    resources={
        r"/*": {
            "origins": sorted(ORIGENES_PERMITIDOS)
        }
    },
    supports_credentials=True
)


# Validar el origen de las solicitudes
def origen_autorizado_kova():

    origin = request.headers.get("Origin", "")
    origin = origin.strip().rstrip("/")

    return bool(
        origin and origin in ORIGENES_PERMITIDOS
    )


# KOVA - Inyectar efectos de temporada en las páginas HTML
@app.after_request
def agregar_temporadas_kova(response):
    if response.status_code != 200:
        return response

    if response.mimetype != "text/html":
        return response

    html = response.get_data(as_text=True)

    # Evitar cargar dos veces el sistema nuevo
    if 'id="kova-temporadas-global"' in html:
        return response

    # Eliminar referencias anteriores a los mismos archivos
    import re

    html = re.sub(
        r'<link\b[^>]*href=["\'][^"\']*/static/css/temporadas\.css[^"\']*["\'][^>]*>',
        '',
        html,
        flags=re.IGNORECASE
    )

    html = re.sub(
        r'<script\b[^>]*src=["\'][^"\']*/static/js/temporadas\.js[^"\']*["\'][^>]*>\s*</script>',
        '',
        html,
        flags=re.IGNORECASE
    )

    css = (
        '<link id="kova-temporadas-global" rel="stylesheet" '
        'href="/static/css/temporadas.css?v=20261116-5">'
    )

    js = (
        '<script src="/static/js/temporadas.js?v=20261116-5" '
        'defer></script>'
    )

    if "</head>" in html:
        html = html.replace("</head>", css + "\n</head>", 1)

    if "</body>" in html:
        html = html.replace("</body>", js + "\n</body>", 1)

    response.set_data(html)
    return response


GOOGLE_CLIENT_ID = "144324961012-sv6ggpbi9gn0sc3f6jap6n9ckkfhcc5q.apps.googleusercontent.com"

# -------------------------------------------------------------------
# CONFIGURACIÓN DE BASE DE DATOS (LOCAL XAMPP)
# -------------------------------------------------------------------

DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": int(os.getenv("DB_PORT", "3306")),
    "user": os.getenv("DB_USER", "root"),
    "password": os.getenv("DB_PASSWORD", ""),
    "database": os.getenv("DB_NAME", "kova_db"),
    "charset": "utf8mb4",
    "connection_timeout": 10
}

def get_db_connection():
    return mysql.connector.connect(**DB_CONFIG)


# ============================================================
# KOVA - CONFIGURACION DE PAYPAL
# ============================================================

PAYPAL_CLIENT_ID = os.getenv(
    "PAYPAL_CLIENT_ID", ""
).strip()

PAYPAL_CLIENT_SECRET = os.getenv(
    "PAYPAL_CLIENT_SECRET", ""
).strip()

PAYPAL_WEBHOOK_ID = os.getenv(
    "PAYPAL_WEBHOOK_ID", ""
).strip()

PAYPAL_MODE = os.getenv(
    "PAYPAL_MODE", "sandbox"
).strip().lower()

PAYPAL_API_URL = {
    "live": "https://api-m.paypal.com",
    "sandbox": "https://api-m.sandbox.paypal.com"
}.get(PAYPAL_MODE)

PAYPAL_CONFIGURADO = bool(
    PAYPAL_CLIENT_ID
    and PAYPAL_CLIENT_SECRET
    and PAYPAL_WEBHOOK_ID
    and PAYPAL_API_URL
)

PAYPAL_MONEDA = "MXN"
PAYPAL_TIMEOUT = 30

app.logger.info(
    "PayPal: modo=%s, configurado=%s",
    PAYPAL_MODE,
    PAYPAL_CONFIGURADO
)



# ============================================================
# KOVA - AUTENTICACION CON PAYPAL
# ============================================================

def obtener_token_paypal():

    if not PAYPAL_CONFIGURADO:
        raise RuntimeError(
            "PayPal no está configurado correctamente."
        )

    try:

        respuesta = requests.post(
            f"{PAYPAL_API_URL}/v1/oauth2/token",
            auth=(
                PAYPAL_CLIENT_ID,
                PAYPAL_CLIENT_SECRET
            ),
            headers={
                "Accept": "application/json",
                "Content-Type":
                    "application/x-www-form-urlencoded"
            },
            data={
                "grant_type": "client_credentials"
            },
            timeout=PAYPAL_TIMEOUT
        )

        respuesta.raise_for_status()

        datos = respuesta.json()

        token = datos.get("access_token")

        if not token:
            raise RuntimeError(
                "PayPal no proporcionó un token."
            )

        return token

    except (requests.RequestException, ValueError):

        app.logger.error(
            "No fue posible autenticar KOVA con PayPal."
        )

        raise RuntimeError(
            "No fue posible establecer conexión con PayPal."
        ) from None


# ============================================================
# KOVA - COMUNICACION CON LA API DE PAYPAL
# ============================================================

def solicitud_paypal(
    metodo,
    ruta,
    datos=None,
    referencia=None
):

    token = obtener_token_paypal()

    encabezados = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
        "Accept": "application/json"
    }

    if referencia:
        encabezados["PayPal-Request-Id"] = referencia

    try:

        respuesta = requests.request(
            method=metodo,
            url=f"{PAYPAL_API_URL}{ruta}",
            headers=encabezados,
            json=datos,
            timeout=PAYPAL_TIMEOUT
        )

        respuesta.raise_for_status()

        return respuesta.json()

    except (requests.RequestException, ValueError):

        app.logger.exception(
            "Error de comunicación con PayPal: %s",
            ruta
        )

        raise RuntimeError(
            "No fue posible completar la operación con PayPal."
        ) from None

print("=== CONEXIÓN MYSQL KOVA ===")
print("HOST:", DB_CONFIG["host"])
print("PUERTO:", DB_CONFIG["port"])
print("BASE DE DATOS:", DB_CONFIG["database"])
print("USUARIO:", DB_CONFIG["user"])
print("==========================")



# --- Configuración de Flask-Mail (Gmail) ---
app.config["MAIL_SERVER"] = "smtp.gmail.com"
app.config["MAIL_PORT"] = 465
app.config["MAIL_USE_SSL"] = True
app.config["MAIL_USE_TLS"] = False
app.config["MAIL_USERNAME"] = "kevinurielremigioelizalde@gmail.com"
app.config['MAIL_PASSWORD'] = os.getenv('MAIL_PASSWORD')
app.config["MAIL_DEFAULT_SENDER"] = ("KOVA", "kevinurielremigioelizalde@gmail.com")
app.config["MAIL_ASCII_ATTACHMENTS"] = False
app.config["MAIL_CHARSET"] = "utf-8"

mail = Mail(app)

# --- Configuración de Carpetas de Carga ---
UPLOAD_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'static', 'uploads')
GENERADOS_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'static', 'generados')

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(GENERADOS_FOLDER, exist_ok=True)

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['GENERADOS_FOLDER'] = GENERADOS_FOLDER


# -------------------------------------------------------------------
# RUTAS DE VISTAS DE PÁGINAS (HTML)
# -------------------------------------------------------------------

@app.route('/')
def home():
    return render_template('pagina_central.html')

@app.route('/login')
def login_view():

    if 'admin_csrf' not in session:
        session['admin_csrf'] = secrets.token_hex(32)

    return render_template(
        'index.html',
        csrf_token=session['admin_csrf']
    )

@app.route('/usuarios')
def usuarios():
    return render_template('kova_usuarios.html')

@app.route('/prestador')
def prestador():
    return render_template('prestador_servicios.html')

@app.route('/vendedor')
def vendedor():
    return render_template('vendedor_productos.html')

@app.route('/catalogo')
def catalogo():
    return render_template('catalogo.html')

@app.route('/galeria')
def galeria():
    return render_template('galeria.html')

@app.route('/mapa')
def mapa():
    return render_template('mapa.html')

@app.route('/suscripciones')
def suscripciones():
    return render_template('suscripciones.html')


# -------------------------------------------------------------------
# ENDPOINTS DE AUTENTICACIÓN Y USUARIOS
# -------------------------------------------------------------------


@app.route('/api/login', methods=['POST', 'OPTIONS'])
def api_login():

    if request.method == 'OPTIONS':
        return "", 200

    conn = None
    cursor = None

    try:

        data = request.get_json(silent=True) or {}

        correo = data.get('correo_electronico', '')
        contrasena = data.get('contrasena', '')

        if not isinstance(correo, str) or not isinstance(contrasena, str):
            return jsonify({
                "success": False,
                "message": "Credenciales no válidas."
            }), 400

        correo = correo.strip().lower()

        if not correo or not contrasena:
            return jsonify({
                "success": False,
                "message": "Ingresa correo y contraseña."
            }), 400

        if len(contrasena) > 256:
            return jsonify({
                "success": False,
                "message": "Contraseña no válida."
            }), 400

        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

                # ==================================================
        # KOVA - IDENTIFICACION DE CUENTAS ADMINISTRATIVAS
        # ==================================================

        cursor.execute("""
            SELECT id_administrador
            FROM administradores
            WHERE correo_electronico = %s
            LIMIT 1
        """, (correo.lower(),))

        cuenta_administrativa = cursor.fetchone()
        print(
            "[KOVA ADMIN] Cuenta encontrada:",
            cuenta_administrativa is not None,
            flush=True
        )

        print(
            "[KOVA LOGIN] Cuenta administrativa detectada:",
            cuenta_administrativa is not None
        )

        if cuenta_administrativa:

            cursor.close()
            cursor = None

            conn.close()
            conn = None

            return autenticar_administrador(
                correo.lower(),
                data.get('contrasena', ''),
                data.get('csrf_token', '')
            )

        cursor.execute("""
            SELECT
                id_usuario,
                nombre_completo,
                correo_electronico,
                telefono,
                tipo_usuario,
                contrasena,
                estado_cuenta
            FROM usuarios
            WHERE correo_electronico = %s
        """, (correo,))

        usuario = cursor.fetchone()

        credenciales_validas = False

        if usuario:

            almacenada = usuario.get('contrasena')

            if almacenada:

                if almacenada.startswith(
                    ('scrypt:', 'pbkdf2:')
                ):

                    credenciales_validas = check_password_hash(
                        almacenada,
                        contrasena
                    )

                else:

                    # Compatibilidad temporal con cuentas antiguas.
                    credenciales_validas = hmac.compare_digest(
                        almacenada.encode('utf-8'),
                        contrasena.encode('utf-8')
                    )

                    if credenciales_validas:

                        nuevo_hash = generate_password_hash(
                            contrasena
                        )

                        cursor.execute("""
                            UPDATE usuarios
                            SET contrasena = %s
                            WHERE id_usuario = %s
                            AND BINARY contrasena = BINARY %s
                        """, (
                            nuevo_hash,
                            usuario['id_usuario'],
                            almacenada
                        ))

                        if cursor.rowcount != 1:
                            conn.rollback()
                            credenciales_validas = False
                        else:
                            conn.commit()

        if not credenciales_validas:

            return jsonify({
                "success": False,
                "message": "Correo o contraseña incorrectos."
            }), 401

        # ==================================================
        # KOVA - VALIDACION DEL ESTADO DE LA CUENTA
        # ==================================================

        estado_cuenta = str(
            usuario.get('estado_cuenta') or ''
        ).strip().lower()

        if estado_cuenta == 'bloqueado':

            return jsonify({
                'success': False,
                'codigo': 'CUENTA_BLOQUEADA',
                'estado_cuenta': 'bloqueado',
                'message': (
                    'Tu cuenta ha sido bloqueada por la '
                    'administración de KOVA. Comunícate '
                    'con nuestro equipo de soporte.'
                )
            }), 403

        if estado_cuenta == 'eliminado':

            return jsonify({
                'success': False,
                'codigo': 'CUENTA_ELIMINADA',
                'message': 'Esta cuenta ya no está disponible.'
            }), 403

        if estado_cuenta not in ('activo', 'suspendido'):

            return jsonify({
                'success': False,
                'codigo': 'CUENTA_NO_DISPONIBLE',
                'message': 'Tu cuenta no se encuentra habilitada.'
            }), 403

        usuario.pop('contrasena', None)
        usuario['estado_cuenta'] = estado_cuenta

        session.clear()
        session['id_usuario'] = usuario['id_usuario']
        session['estado_cuenta'] = estado_cuenta
        session.permanent = True

        tipo_usuario = str(
            usuario.get(
                'tipo_usuario',
                'Titular de mascota'
            )
        ).strip()

        return jsonify({
            "success": True,
            "status": "success",
            "message": (
                f"¡Bienvenido de nuevo, "
                f"{usuario['nombre_completo']}!"
            ),
            "user": usuario,
            "tipo_usuario": tipo_usuario
        }), 200

    except Exception:

        if conn:
            conn.rollback()

        app.logger.exception('Error de inicio de sesión.')

        return jsonify({
            "success": False,
            "message": "Error en el servidor."
        }), 500

    finally:

        if cursor:
            cursor.close()

        if conn:
            conn.close()

@app.route('/api/register', methods=['POST', 'OPTIONS'])
def register():
    if request.method == 'OPTIONS':
        return "", 200

    try:
        data = request.get_json() or {}
        nombre = data.get('nombre_completo', '').strip()
        correo = data.get('correo_electronico', '').strip()
        telefono = data.get('telefono', '').strip()
        contrasena = data.get('contrasena', '').strip()
        tipo_usuario = data.get(
            'tipo_usuario',
            'Titular de mascota'
        ).strip()

        # Roles permitidos para el registro público de KOVA
        roles_permitidos = {
            'Titular de mascota',
            'Vendedor de Productos',
            'Prestador de servicios'
        }

        if tipo_usuario not in roles_permitidos:
            return jsonify({
                "success": False,
                "message": "El tipo de usuario seleccionado no está permitido."
            }), 403

        if not nombre or not correo or not contrasena:
            return jsonify({"success": False, "message": "Por favor completa todos los campos obligatorios."}), 400

        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
                # Impedir el registro público de correos administrativos.
        cursor.execute("""
            SELECT id_administrador
            FROM administradores
            WHERE correo_electronico = %s
            LIMIT 1
        """, (correo.lower(),))

        if cursor.fetchone():

            cursor.close()
            conn.close()

            return jsonify({
                "success": False,
                "message": "Este correo no está disponible."
            }), 400
        cursor.execute("SELECT id_usuario FROM usuarios WHERE correo_electronico = %s", (correo,))
        if cursor.fetchone():
            cursor.close()
            conn.close()
            return jsonify({"success": False, "message": "El correo electrónico ya está registrado."}), 400

        query = """
            INSERT INTO usuarios (nombre_completo, correo_electronico, telefono, contrasena, tipo_usuario)
            VALUES (%s, %s, %s, %s, %s)
        """
        contrasena_segura = generate_password_hash(contrasena)

        cursor.execute(query, (
            nombre,
            correo,
            telefono,
            contrasena_segura,
            tipo_usuario
        ))
        conn.commit()
        
        nuevo_id = cursor.lastrowid
        cursor.execute("SELECT id_usuario, nombre_completo, correo_electronico, telefono, tipo_usuario FROM usuarios WHERE id_usuario = %s", (nuevo_id,))
        usuario = cursor.fetchone()

        cursor.close()
        conn.close()

        return jsonify({
            "success": True,
            "status": "success",
            "message": "¡Cuenta creada con éxito!",
            "user": usuario,
            "tipo_usuario": tipo_usuario
        }), 200

    except Exception as e:
        print("Error en /api/register:", str(e))
        return jsonify({"success": False, "message": f"Error en el servidor: {str(e)}"}), 500


# -------------------------------------------------------------------
# ENDPOINTS DE RECUPERACIÓN DE CONTRASEÑA
# -------------------------------------------------------------------

@app.route('/api/request-reset-code', methods=['POST', 'OPTIONS'])
def request_reset_code():
    if request.method == 'OPTIONS':
        return '', 200

    try:
        data = request.get_json() or {}
        correo = data.get('correo_electronico', '').strip()

        if not correo:
            return jsonify({"success": False, "message": "Por favor ingresa tu correo electrónico."}), 400

        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        cursor.execute("SELECT id_usuario FROM usuarios WHERE correo_electronico = %s", (correo,))
        usuario = cursor.fetchone()

        if not usuario:
            cursor.close()
            conn.close()
            return jsonify({"success": False, "message": "El correo electrónico no está registrado."}), 404

        # Generar código numérico de 6 dígitos
        codigo = str(secrets.randbelow(900000) + 100000)

        codigo_seguro = generate_password_hash(codigo)
        expiracion = datetime.now() + timedelta(minutes=15)

        cursor.execute("""
            UPDATE usuarios
            SET reset_code = %s,
                reset_code_expires = %s,
                reset_intentos = 0
            WHERE correo_electronico = %s
        """, (
            codigo_seguro,
            expiracion,
            correo
        ))
        conn.commit()
        cursor.close()
        conn.close()

        # Enviar correo electrónico vía Flask-Mail
        msg = Message()
        msg.subject = "Código de Verificación - KOVA"
        msg.recipients = [correo]
        msg.body = f"Hola,\n\nTu código de verificación para restablecer tu contraseña en KOVA es: {codigo}\n\nEste código expira en 15 minutos."
        mail.send(msg)

        return jsonify({"success": True, "message": "Código de verificación enviado a tu correo."}), 200

    except Exception as e:
        print("Error en /api/request-reset-code:", str(e))
        return jsonify({"success": False, "message": f"Error al enviar el correo: {str(e)}"}), 500



@app.route(
    '/api/verify-reset-code',
    methods=['POST', 'OPTIONS']
)
def verify_reset_code():

    if request.method == 'OPTIONS':
        return '', 200

    conn = None
    cursor = None

    try:

        data = request.get_json(silent=True) or {}

        correo = data.get(
            'correo_electronico', ''
        ).strip()

        codigo = data.get('codigo', '').strip()

        nueva_contrasena = data.get(
            'nueva_contrasena', ''
        ).strip()

        if not correo or not codigo:
            return jsonify({
                "success": False,
                "message": "Completa todos los campos."
            }), 400

        if len(codigo) != 6 or not codigo.isdigit():
            return jsonify({
                "success": False,
                "message": "Código no válido."
            }), 400

        if not 8 <= len(nueva_contrasena) <= 256:
            return jsonify({
                "success": False,
                "message": (
                    "La contraseña debe contener "
                    "entre 8 y 256 caracteres."
                )
            }), 400

        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        conn.start_transaction()

        cursor.execute("""
            SELECT
                id_usuario,
                reset_code,
                reset_code_expires,
                reset_intentos
            FROM usuarios
            WHERE correo_electronico = %s
            FOR UPDATE
        """, (correo,))

        usuario = cursor.fetchone()

        if (
            not usuario
            or not usuario['reset_code']
            or not usuario['reset_code_expires']
            or datetime.now() > usuario['reset_code_expires']
            or usuario['reset_intentos'] >= 5
        ):

            conn.rollback()

            return jsonify({
                "success": False,
                "message": (
                    "Código no disponible. "
                    "Solicita uno nuevo."
                )
            }), 400

        if not check_password_hash(
            usuario['reset_code'],
            codigo
        ):

            cursor.execute("""
                UPDATE usuarios
                SET reset_intentos = reset_intentos + 1
                WHERE id_usuario = %s
            """, (usuario['id_usuario'],))

            conn.commit()

            return jsonify({
                "success": False,
                "message": "Código incorrecto."
            }), 400

        cursor.execute("""
            UPDATE usuarios
            SET contrasena = %s,
                reset_code = NULL,
                reset_code_expires = NULL,
                reset_intentos = 0
            WHERE id_usuario = %s
        """, (
            generate_password_hash(nueva_contrasena),
            usuario['id_usuario']
        ))

        conn.commit()

        return jsonify({
            "success": True,
            "message": "¡Contraseña actualizada exitosamente!"
        }), 200

    except Exception:

        if conn:
            conn.rollback()

        app.logger.exception(
            'Error de recuperación de contraseña.'
        )

        return jsonify({
            "success": False,
            "message": "No fue posible actualizar la contraseña."
        }), 500

    finally:

        if cursor:
            cursor.close()

        if conn:
            conn.close()

# -------------------------------------------------------------------
# ENDPOINTS DE REGISTRO Y GESTIÓN DE MASCOTAS
# -------------------------------------------------------------------

@app.route('/api/mascotas/<int:id_usuario>', methods=['GET'])
def listar_mascotas(id_usuario):
    """Devuelve las mascotas del usuario desde la misma BD que registra y edita."""
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            """
            SELECT *
            FROM registro_mascota
            WHERE id_usuario = %s
            AND estado_registro IN ('activo', 'suspendido')
            ORDER BY id_mascota DESC
            """,(id_usuario,)
        )
        mascotas = cursor.fetchall()
        return jsonify({"status": "success", "mascotas": mascotas}), 200
    except Exception:
        app.logger.exception("Error al consultar mascotas")
        return jsonify({"status": "error", "message": "No fue posible consultar las mascotas."}), 500
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None and conn.is_connected():
            conn.close()


@app.route('/api/registrar_mascota', methods=['POST', 'OPTIONS'])
def registrar_mascota():
    if request.method == 'OPTIONS':
        return '', 200
    try:
        data = request.get_json() or {}
        
        conn = get_db_connection()
        cursor = conn.cursor()

        query = """
            INSERT INTO registro_mascota 
            (id_usuario, nombre_mascota, raza, sexo, esterilizado, fecha_nacimiento, color, peso_kg, imagen, token_nfc, nom_tutor, 
             tel_cont_1, tel_cont_2, tel_cont_3, tel_cont_4, tel_cont_5, descripcion)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """
        values = (
            data.get('usuario_id'), 
            data.get('nombre_mascota'), 
            data.get('raza', ''), 
            data.get('sexo', 'Macho'), 
            data.get('esterilizado', 'No'), 
            data.get('fecha_nacimiento') or None,
            data.get('color', ''), 
            data.get('peso_kg') or None,
            data.get('imagen', ''), 
            data.get('token_nfc', ''), 
            data.get('nom_tutor', ''),
            data.get('tel_cont_1', ''), 
            data.get('tel_cont_2', ''), 
            data.get('tel_cont_3', ''),
            data.get('tel_cont_4', ''), 
            data.get('tel_cont_5', ''), 
            data.get('descripcion', '')
        )
        cursor.execute(query, values)
        conn.commit()
        cursor.close()
        conn.close()
        return jsonify({"status": "success", "message": "Mascota registrada exitosamente."}), 200
    except Exception as e:
        print("Error en /api/registrar_mascota:", str(e))
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route('/api/editar_mascota/<int:id_mascota>', methods=['PUT', 'OPTIONS'])
def editar_mascota(id_mascota):
    if request.method == 'OPTIONS':
        return '', 200

    try:
        data = request.get_json() or {}
        conn = get_db_connection()
        cursor = conn.cursor()

        imagen_nueva = data.get('imagen', '')
        if imagen_nueva:
            query = """
                UPDATE registro_mascota 
                SET nombre_mascota = %s, raza = %s, sexo = %s, esterilizado = %s, fecha_nacimiento = %s, color = %s, peso_kg = %s, 
                    imagen = %s, token_nfc = %s, nom_tutor = %s, tel_cont_1 = %s, 
                    tel_cont_2 = %s, tel_cont_3 = %s, tel_cont_4 = %s, tel_cont_5 = %s, descripcion = %s
                WHERE id_mascota = %s
            """
            values = (
                data.get('nombre_mascota'), data.get('raza', ''), data.get('sexo', 'Macho'), data.get('esterilizado', 'No'),
                data.get('fecha_nacimiento') or None, data.get('color', ''), data.get('peso_kg') or None,
                imagen_nueva, data.get('token_nfc', ''), data.get('nom_tutor', ''),
                data.get('tel_cont_1', ''), data.get('tel_cont_2', ''), data.get('tel_cont_3', ''),
                data.get('tel_cont_4', ''), data.get('tel_cont_5', ''), data.get('descripcion', ''),
                id_mascota
            )
        else:
            query = """
                UPDATE registro_mascota 
                SET nombre_mascota = %s, raza = %s, sexo = %s, esterilizado = %s, fecha_nacimiento = %s, color = %s, peso_kg = %s, 
                    token_nfc = %s, nom_tutor = %s, tel_cont_1 = %s, 
                    tel_cont_2 = %s, tel_cont_3 = %s, tel_cont_4 = %s, tel_cont_5 = %s, descripcion = %s
                WHERE id_mascota = %s
            """
            values = (
                data.get('nombre_mascota'), data.get('raza', ''), data.get('sexo', 'Macho'), data.get('esterilizado', 'No'),
                data.get('fecha_nacimiento') or None, data.get('color', ''), data.get('peso_kg') or None,
                data.get('token_nfc', ''), data.get('nom_tutor', ''),
                data.get('tel_cont_1', ''), data.get('tel_cont_2', ''), data.get('tel_cont_3', ''),
                data.get('tel_cont_4', ''), data.get('tel_cont_5', ''), data.get('descripcion', ''),
                id_mascota
            )

        cursor.execute(query, values)
        conn.commit()
        cursor.close()
        conn.close()

        return jsonify({"status": "success", "message": "Datos de la mascota actualizados exitosamente."}), 200

    except Exception as e:
        print("Error en /api/editar_mascota:", str(e))
        return jsonify({"status": "error", "message": str(e)}), 500



# ============================================================
# KOVA - CONFIGURACION FISCAL DE PRODUCTOS
# ============================================================

def kova_validar_iva(valor):

    tratamientos = {
        '16': (
            Decimal('0.1600'),
            'gravado'
        ),

        '0': (
            Decimal('0.0000'),
            'tasa_cero'
        ),

        'exento': (
            Decimal('0.0000'),
            'exento'
        )
    }

    if valor not in tratamientos:

        raise ValueError(
            'Selecciona un tratamiento de IVA válido.'
        )

    return tratamientos[valor]

# -------------------------------------------------------------------
# ENDPOINTS DE PRODUCTOS (VENDEDOR Y CATÁLOGO)
# -------------------------------------------------------------------

@app.route('/api/registrar_producto', methods=['POST'])
def registrar_producto():

    id_vendedor = session.get('id_usuario')

    if not id_vendedor:
        return jsonify({
            "status": "error",
            "message": "Debes iniciar sesión."
        }), 401

    if not origen_autorizado_kova():
        return jsonify({
            "status": "error",
            "message": "Origen no autorizado."
        }), 403

    try:
        nombre = request.form.get('nombre_producto')
        descripcion = request.form.get('descripcion')
        precio = request.form.get('precio')
        cantidad = request.form.get('cantidad')
        nombre_proveedor = request.form.get('nombre_proveedor')
        contacto_proveedor = request.form.get('contacto_proveedor')


        try:

            tasa_iva, tratamiento_iva = kova_validar_iva(
                request.form.get('tratamiento_iva')
            )

        except ValueError as error:

            return jsonify({
                "status": "error",
                "message": str(error)
            }), 400


        imgs = []
        for i in range(1, 6):
            file = request.files.get(f'imagen_{i}')
            if file and file.filename != '':
                filename = f"{int(datetime.now().timestamp())}_{secure_filename(file.filename)}"
                filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                file.save(filepath)
                imgs.append(filename)
            else:
                imgs.append(None)

        conn = get_db_connection()
        cursor = conn.cursor()
        
        query = """
            INSERT INTO productos_vendedor (
                id_vendedor,
                nombre_producto,
                descripcion,
                precio,
                cantidad,
                imagen_1,
                imagen_2,
                imagen_3,
                imagen_4,
                imagen_5,
                nombre_proveedor,
                contacto_proveedor,
                tasa_iva,
                tratamiento_iva
            )
            VALUES (
                %s, %s, %s, %s,
                %s, %s, %s, %s,
                %s, %s, %s, %s,
                %s, %s
            )
        """

        cursor.execute(query, (
            id_vendedor,
            nombre,
            descripcion,
            precio,
            cantidad,
            imgs[0],
            imgs[1],
            imgs[2],
            imgs[3],
            imgs[4],
            nombre_proveedor,
            contacto_proveedor,
            tasa_iva,
            tratamiento_iva
        ))

        conn.commit()
        cursor.close()
        conn.close()

        return jsonify({"status": "success", "message": "Producto registrado correctamente"}), 200
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route('/api/productos', methods=['GET'])
def obtener_productos():
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT p.* FROM productos_vendedor p INNER JOIN usuarios u ON p.id_vendedor = u.id_usuario WHERE p.estado_publicacion = 'activo' AND u.estado_cuenta = 'activo' ORDER BY p.fecha_registro DESC")
        productos = cursor.fetchall()
        cursor.close()
        conn.close()
        return jsonify({"status": "success", "productos": productos, "data": productos}), 200
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route('/api/productos_vendedor/<int:id_vendedor>', methods=['GET'])
def obtener_productos_vendedor(id_vendedor):
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM productos_vendedor WHERE id_vendedor = %s AND estado_publicacion <> 'eliminado' ORDER BY fecha_registro DESC", (id_vendedor,))
        productos = cursor.fetchall()
        cursor.close()
        conn.close()
        return jsonify({"status": "success", "data": productos, "productos": productos}), 200
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


def kova_validar_propietario_producto(cursor, id_producto):

    id_usuario = session.get('id_usuario')

    if not id_usuario:
        return False

    cursor.execute("""
        SELECT id_producto
        FROM productos_vendedor
        WHERE id_producto = %s
        AND id_vendedor = %s
        FOR UPDATE
    """, (id_producto, id_usuario))

    return cursor.fetchone() is not None


@app.route('/api/actualizar_producto/<int:id_producto>', methods=['POST'])
def actualizar_producto(id_producto):
    try:
        nombre = request.form.get('nombre_producto')
        descripcion = request.form.get('descripcion')
        precio = request.form.get('precio')
        cantidad = request.form.get('cantidad')
        nombre_proveedor = request.form.get('nombre_proveedor')
        contacto_proveedor = request.form.get('contacto_proveedor')


        try:

            tasa_iva, tratamiento_iva = kova_validar_iva(
                request.form.get('tratamiento_iva')
            )

        except ValueError as error:

            return jsonify({
                "status": "error",
                "message": str(error)
            }), 400


        conn = get_db_connection()
        cursor = conn.cursor()

        if not session.get('id_usuario'):

            cursor.close()
            conn.close()

            return jsonify({
                "status": "error",
                "message": "Debes iniciar sesión."
            }), 401

        if not origen_autorizado_kova():

            cursor.close()
            conn.close()

            return jsonify({
                "status": "error",
                "message": "Origen no autorizado."
            }), 403

        if not kova_validar_propietario_producto(
            cursor, id_producto
        ):

            conn.rollback()
            cursor.close()
            conn.close()

            return jsonify({
                "status": "error",
                "message": "No tienes permiso sobre este producto."
            }), 403


        
        query = """
            UPDATE productos_vendedor
            SET
                nombre_producto = %s,
                descripcion = %s,
                precio = %s,
                cantidad = %s,
                nombre_proveedor = %s,
                contacto_proveedor = %s,
                tasa_iva = %s,
                tratamiento_iva = %s
            WHERE id_producto = %s
            AND id_vendedor = %s
        """

        cursor.execute(query, (
            nombre,
            descripcion,
            precio,
            cantidad,
            nombre_proveedor,
            contacto_proveedor,
            tasa_iva,
            tratamiento_iva,
            id_producto,
            session['id_usuario']
        ))


        for i in range(1, 6):
            file = request.files.get(f'imagen_{i}')
            if file and file.filename != '':
                filename = f"{int(datetime.now().timestamp())}_{secure_filename(file.filename)}"
                filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                file.save(filepath)
                cursor.execute(f"UPDATE productos_vendedor SET imagen_{i} = %s WHERE id_producto = %s", (filename, id_producto))

        conn.commit()
        cursor.close()
        conn.close()

        return jsonify({"status": "success", "message": "Producto actualizado correctamente"}), 200
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route('/api/eliminar_producto/<int:id_producto>', methods=['DELETE', 'OPTIONS'])
def eliminar_producto(id_producto):
    if request.method == 'OPTIONS':
        return '', 200
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
                
        if not session.get('id_usuario'):

            cursor.close()
            conn.close()

            return jsonify({
                "status": "error",
                "message": "Debes iniciar sesión."
            }), 401

        if not origen_autorizado_kova():

            cursor.close()
            conn.close()

            return jsonify({
                "status": "error",
                "message": "Origen no autorizado."
            }), 403

        if not kova_validar_propietario_producto(
            cursor, id_producto
        ):

            conn.rollback()
            cursor.close()
            conn.close()

            return jsonify({
                "status": "error",
                "message": "No tienes permiso sobre este producto."
            }), 403

        cursor.execute("DELETE FROM productos_vendedor WHERE id_producto = %s", (id_producto,))
        conn.commit()
        cursor.close()
        conn.close()
        return jsonify({"status": "success", "message": "Producto eliminado correctamente"}), 200
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


# ============================================================
# KOVA - ESTADO DE CONFIGURACION DE PAYPAL
# ============================================================

@app.route('/api/paypal/configuracion', methods=['GET'])
def configuracion_paypal():

    if not session.get('id_usuario'):
        return jsonify({
            'success': False,
            'message': 'Debes iniciar sesión.'
        }), 401

    if not PAYPAL_CONFIGURADO:
        return jsonify({
            'success': False,
            'configurado': False,
            'message': 'PayPal no está configurado.'
        }), 503

    return jsonify({
        'success': True,
        'configurado': True,
        'client_id': PAYPAL_CLIENT_ID,
        'modo': PAYPAL_MODE,
        'moneda': PAYPAL_MONEDA
    }), 200


# ============================================================
# KOVA - PAYPAL: COTIZACION Y CREACION DE ORDENES
# ============================================================

def paypal_importe(valor):
    return Decimal(str(valor)).quantize(
        Decimal('0.01'),
        rounding=ROUND_HALF_UP
    )


def paypal_validar_carrito(datos):

    productos = datos.get('productos')

    if not isinstance(productos, list) or not productos:
        raise ValueError('El carrito está vacío.')

    if len(productos) > 100:
        raise ValueError('Demasiados productos.')

    cantidades = {}

    for producto in productos:

        if not isinstance(producto, dict):
            raise ValueError('Producto no válido.')

        id_producto = producto.get('id_producto')
        cantidad = producto.get('cantidad')

        if (
            type(id_producto) is not int
            or type(cantidad) is not int
            or id_producto <= 0
            or cantidad <= 0
            or cantidad > 1000
        ):
            raise ValueError('Producto o cantidad no válidos.')

        cantidades[id_producto] = (
            cantidades.get(id_producto, 0) + cantidad
        )

        if cantidades[id_producto] > 1000:
            raise ValueError('Cantidad máxima superada.')

    return cantidades


def paypal_calcular_carrito(cursor, cantidades):

    detalles = []
    subtotal_general = Decimal('0.00')
    iva_general = Decimal('0.00')

    for id_producto in sorted(cantidades):

        cantidad = cantidades[id_producto]

        
        cursor.execute("""
            SELECT
                id_producto,
                id_vendedor,
                nombre_producto,
                precio,
                cantidad,
                imagen_1,
                tasa_iva,
                tratamiento_iva
            FROM productos_vendedor
            WHERE id_producto = %s
        """, (id_producto,))


        producto = cursor.fetchone()

        if not producto:
            raise ValueError('Producto no disponible.')

        if producto['cantidad'] < cantidad:
            raise ValueError(
                'Existencias insuficientes para ' +
                producto['nombre_producto']
            )

        
        if (
            producto['tasa_iva'] is None
            or producto['tratamiento_iva'] is None
        ):

            raise ValueError(
                'Impuesto pendiente de configurar para ' +
                producto['nombre_producto']
            )

        tasa = Decimal(str(producto['tasa_iva']))

        tratamiento = producto['tratamiento_iva']

        combinaciones_validas = {
            (
                'gravado',
                Decimal('0.16')
            ),
            (
                'tasa_cero',
                Decimal('0.00')
            ),
            (
                'exento',
                Decimal('0.00')
            )
        }

        if (
            tratamiento,
            tasa
        ) not in combinaciones_validas:

            raise ValueError(
                'Configuración fiscal no válida para ' +
                producto['nombre_producto']
            )


        precio = paypal_importe(producto['precio'])

        if precio <= 0:
            raise ValueError('Precio no válido.')

        subtotal = paypal_importe(precio * cantidad)
        iva = paypal_importe(subtotal * tasa)
        total = subtotal + iva

        detalles.append({
            'id_producto': id_producto,
            'id_vendedor': producto['id_vendedor'],
            'nombre_producto': producto['nombre_producto'],
            'imagen_producto': producto['imagen_1'],
            'cantidad': cantidad,
            'precio_unitario': str(precio),
            'tasa_iva': str(tasa),
            'tratamiento_iva': tratamiento,
            'subtotal': str(subtotal),
            'iva': str(iva),
            'total': str(total)
        })

        subtotal_general += subtotal
        iva_general += iva

    total_general = subtotal_general + iva_general

    if (
        total_general <= 0
        or total_general > Decimal('9999999999.99')
    ):
        raise ValueError('Importe no válido.')

    return {
        'productos': detalles,
        'subtotal': str(subtotal_general),
        'iva': str(iva_general),
        'total': str(total_general),
        'moneda': 'MXN'
    }


@app.route('/api/paypal/cotizar', methods=['POST'])
def paypal_cotizar():

    id_usuario = session.get('id_usuario')

    if not id_usuario:
        return jsonify({
            'success': False,
            'message': 'Debes iniciar sesión.'
        }), 401

    if not origen_autorizado_kova():
        return jsonify({
            'success': False,
            'message': 'Origen no autorizado.'
        }), 403

    conexion = None
    cursor = None

    try:

        datos = request.get_json(silent=True) or {}

        if not isinstance(datos, dict):
            raise ValueError('Solicitud no válida.')

        cantidades = paypal_validar_carrito(datos)

        conexion = get_db_connection()
        cursor = conexion.cursor(dictionary=True)

        cotizacion = paypal_calcular_carrito(
            cursor,
            cantidades
        )

        return jsonify({
            'success': True,
            **cotizacion
        }), 200

    except (ValueError, InvalidOperation) as error:

        return jsonify({
            'success': False,
            'message': str(error)
        }), 400

    except Exception:

        app.logger.exception('Error al cotizar carrito.')

        return jsonify({
            'success': False,
            'message': 'No fue posible calcular la compra.'
        }), 500

    finally:

        if cursor:
            cursor.close()

        if conexion:
            conexion.close()


@app.route('/api/paypal/crear-orden', methods=['POST'])
def paypal_crear_orden():

    id_usuario = session.get('id_usuario')

    if not id_usuario:
        return jsonify({
            'success': False,
            'message': 'Debes iniciar sesión.'
        }), 401

    if not origen_autorizado_kova():
        return jsonify({
            'success': False,
            'message': 'Origen no autorizado.'
        }), 403

    # Interruptor de seguridad.
    # No habilitar hasta completar captura y conciliacion.
    if (
        not PAYPAL_CONFIGURADO
        or os.getenv(
            'KOVA_PAGOS_HABILITADOS', 'false'
        ).lower() != 'true'
    ):
        return jsonify({
            'success': False,
            'message': 'Los pagos aún no están habilitados.'
        }), 503

    conexion = None
    cursor = None

    try:

        datos = request.get_json(silent=True) or {}

        if not isinstance(datos, dict):
            raise ValueError('Solicitud no válida.')

        cantidades = paypal_validar_carrito(datos)

        conexion = get_db_connection()
        cursor = conexion.cursor(dictionary=True)

        cursor.execute("""
            SELECT id_usuario, estado_cuenta
            FROM usuarios
            WHERE id_usuario = %s
        """, (id_usuario,))

        usuario = cursor.fetchone()

        if not usuario or usuario['estado_cuenta'] != 'activo':
            raise ValueError('La cuenta no está disponible.')

        compra = paypal_calcular_carrito(
            cursor,
            cantidades
        )

        if paypal_importe(datos.get('total', '-1')) != (
            paypal_importe(compra['total'])
        ):
            raise ValueError(
                'El importe cambió. Actualiza tu carrito.'
            )

        referencia = uuid4().hex

        datos_paypal = {
            'intent': 'CAPTURE',
            'purchase_units': [{
                'reference_id': referencia,
                'description': 'Compra de productos KOVA',
                'amount': {
                    'currency_code': 'MXN',
                    'value': compra['total'],
                    'breakdown': {
                        'item_total': {
                            'currency_code': 'MXN',
                            'value': compra['subtotal']
                        },
                        'tax_total': {
                            'currency_code': 'MXN',
                            'value': compra['iva']
                        }
                    }
                }
            }]
        }

        orden = solicitud_paypal(
            'POST',
            '/v2/checkout/orders',
            datos_paypal,
            referencia
        )

        paypal_order_id = orden.get('id')

        if not paypal_order_id:
            raise RuntimeError(
                'PayPal no devolvió una orden válida.'
            )

        cursor.execute("""
            INSERT INTO paypal_ordenes (
                id_usuario,
                paypal_order_id,
                tipo_compra,
                subtotal,
                iva,
                total,
                moneda,
                estado,
                datos_compra,
                respuesta_paypal
            )
            VALUES (
                %s, %s, 'producto',
                %s, %s, %s, 'MXN',
                'CREATED', %s, %s
            )
        """, (
            id_usuario,
            paypal_order_id,
            compra['subtotal'],
            compra['iva'],
            compra['total'],
            json.dumps(compra, ensure_ascii=False),
            json.dumps(orden, ensure_ascii=False)
        ))

        conexion.commit()

        return jsonify({
            'success': True,
            'order_id': paypal_order_id,
            'subtotal': compra['subtotal'],
            'iva': compra['iva'],
            'total': compra['total']
        }), 201

    except (ValueError, InvalidOperation) as error:

        if conexion:
            conexion.rollback()

        return jsonify({
            'success': False,
            'message': str(error)
        }), 400

    except Exception:

        if conexion:
            conexion.rollback()

        app.logger.exception('Error al crear orden PayPal.')

        return jsonify({
            'success': False,
            'message': 'No fue posible crear la orden.'
        }), 500

    finally:

        if cursor:
            cursor.close()

        if conexion:
            conexion.close()


# ============================================================
# FIN - COTIZACION Y CREACION DE ORDENES PAYPAL
# ============================================================


# ============================================================
# KOVA - CAPTURA Y REGISTRO DE PAGOS PAYPAL
# ============================================================

def paypal_registrar_captura(order_id, orden):

    conexion = get_db_connection()
    cursor = conexion.cursor(dictionary=True)

    try:

        conexion.start_transaction()

        cursor.execute("""
            SELECT *
            FROM paypal_ordenes
            WHERE paypal_order_id = %s
            FOR UPDATE
        """, (order_id,))

        registro = cursor.fetchone()

        if not registro:
            raise ValueError('Orden no registrada.')

        if registro['id_pedido']:
            conexion.commit()
            return registro['id_pedido']

        if registro['estado'] not in (
            'CAPTURING', 'PENDING'
        ):
            raise ValueError('Orden sin reserva válida.')

        if (
            orden.get('id') != order_id
            or orden.get('status') != 'COMPLETED'
        ):
            raise ValueError('Pago todavía no completado.')

        unidades = orden.get('purchase_units', [])

        if len(unidades) != 1:
            raise ValueError('Orden PayPal no válida.')

        capturas = unidades[0].get(
            'payments', {}
        ).get('captures', [])

        if len(capturas) != 1:
            raise ValueError('Captura no válida.')

        captura = capturas[0]

        if captura.get('status') != 'COMPLETED':
            raise ValueError('Captura no completada.')

        capture_id = captura.get('id')

        if not capture_id:
            raise ValueError('Captura sin identificador.')

        importe = captura.get('amount', {})

        if (
            importe.get('currency_code') != registro['moneda']
            or Decimal(str(importe.get('value')))
            != registro['total']
        ):
            raise ValueError('El importe recibido no coincide.')

        compra = registro['datos_compra']

        if isinstance(compra, str):
            compra = json.loads(compra)

        cursor.execute("""
            INSERT INTO pedidos (
                id_usuario,
                subtotal,
                iva,
                total,
                moneda,
                metodo_pago,
                referencia_pago,
                estado_pago,
                estado_pedido,
                fecha_pago
            )
            VALUES (
                %s, %s, %s, %s, %s,
                'paypal', %s,
                'pagado', 'confirmado', NOW()
            )
        """, (
            registro['id_usuario'],
            registro['subtotal'],
            registro['iva'],
            registro['total'],
            registro['moneda'],
            capture_id
        ))

        id_pedido = cursor.lastrowid

        for producto in compra['productos']:

            cursor.execute("""
                INSERT INTO detalle_pedido (
                    id_pedido,
                    id_producto,
                    id_vendedor,
                    nombre_producto,
                    imagen_producto,
                    cantidad,
                    precio_unitario,
                    subtotal,
                    iva,
                    total
                )
                VALUES (
                    %s, %s, %s, %s, %s,
                    %s, %s, %s, %s, %s
                )
            """, (
                id_pedido,
                producto['id_producto'],
                producto['id_vendedor'],
                producto['nombre_producto'],
                producto['imagen_producto'],
                producto['cantidad'],
                producto['precio_unitario'],
                producto['subtotal'],
                producto['iva'],
                producto['total']
            ))

        cursor.execute("""
            UPDATE paypal_ordenes
            SET
                id_pedido = %s,
                paypal_capture_id = %s,
                estado = 'COMPLETED',
                respuesta_paypal = %s,
                fecha_captura = NOW()
            WHERE paypal_order_id = %s
        """, (
            id_pedido,
            capture_id,
            json.dumps(orden, ensure_ascii=False),
            order_id
        ))

        conexion.commit()

        return id_pedido

    except Exception:

        conexion.rollback()
        raise

    finally:

        cursor.close()
        conexion.close()


@app.route('/api/paypal/capturar-orden', methods=['POST'])
def paypal_capturar_orden():

    id_usuario = session.get('id_usuario')

    if not id_usuario:
        return jsonify({
            'success': False,
            'message': 'Debes iniciar sesión.'
        }), 401

    if not origen_autorizado_kova():
        return jsonify({
            'success': False,
            'message': 'Origen no autorizado.'
        }), 403

    datos = request.get_json(silent=True)

    if not isinstance(datos, dict):
        return jsonify({'success': False}), 400

    order_id = datos.get('order_id')

    if (
        not isinstance(order_id, str)
        or not order_id.isalnum()
        or len(order_id) > 100
    ):
        return jsonify({
            'success': False,
            'message': 'Identificador no válido.'
        }), 400

    conexion = None
    cursor = None

    try:

        conexion = get_db_connection()
        conexion.start_transaction()

        cursor = conexion.cursor(dictionary=True)

        cursor.execute("""
            SELECT *
            FROM paypal_ordenes
            WHERE paypal_order_id = %s
            AND id_usuario = %s
            FOR UPDATE
        """, (order_id, id_usuario))

        registro = cursor.fetchone()

        if not registro:
            raise ValueError('Orden no encontrada.')

        if registro['id_pedido']:

            conexion.commit()

            return jsonify({
                'success': True,
                'id_pedido': registro['id_pedido']
            })

        if registro['estado'] == 'CREATED':

            if (
                not PAYPAL_CONFIGURADO
                or PAYPAL_MODE != 'live'
                or os.getenv(
                    'KOVA_PAGOS_HABILITADOS', 'false'
                ).lower() != 'true'
            ):
                raise ValueError('Pagos deshabilitados.')

            orden_remota = solicitud_paypal(
                'GET',
                f'/v2/checkout/orders/{order_id}'
            )

            if orden_remota.get('status') != 'APPROVED':
                raise ValueError('Orden no autorizada.')

            compra = registro['datos_compra']

            if isinstance(compra, str):
                compra = json.loads(compra)

            for producto in sorted(
                compra['productos'],
                key=lambda p: p['id_producto']
            ):

                cursor.execute("""
                    UPDATE productos_vendedor
                    SET cantidad = cantidad - %s
                    WHERE id_producto = %s
                    AND id_vendedor = %s
                    AND cantidad >= %s
                """, (
                    producto['cantidad'],
                    producto['id_producto'],
                    producto['id_vendedor'],
                    producto['cantidad']
                ))

                if cursor.rowcount != 1:
                    raise ValueError(
                        'Existencias insuficientes.'
                    )

            cursor.execute("""
                UPDATE paypal_ordenes
                SET estado = 'CAPTURING'
                WHERE paypal_order_id = %s
            """, (order_id,))

        elif registro['estado'] not in (
            'CAPTURING', 'PENDING'
        ):
            raise ValueError('Estado de orden no válido.')

        conexion.commit()

        orden = solicitud_paypal(
            'GET',
            f'/v2/checkout/orders/{order_id}'
        )

        if orden.get('status') == 'APPROVED':

            orden = solicitud_paypal(
                'POST',
                f'/v2/checkout/orders/{order_id}/capture',
                {},
                f'capture-{registro["id"]}'
            )

        if orden.get('status') != 'COMPLETED':

            return jsonify({
                'success': False,
                'message': 'Pago pendiente de confirmación.'
            }), 202

        id_pedido = paypal_registrar_captura(
            order_id,
            orden
        )

        return jsonify({
            'success': True,
            'id_pedido': id_pedido,
            'message': 'Pago realizado correctamente.'
        })

    except ValueError as error:

        if conexion:
            conexion.rollback()

        return jsonify({
            'success': False,
            'message': str(error)
        }), 400

    except Exception:

        if conexion:
            conexion.rollback()

        app.logger.exception('Error de captura PayPal.')

        return jsonify({
            'success': False,
            'message': (
                'No fue posible confirmar el pago. '
                'No realices otra compra hasta verificarlo.'
            )
        }), 503

    finally:

        if cursor:
            cursor.close()

        if conexion:
            conexion.close()



# ============================================================
# KOVA - RECUPERACION DE EXISTENCIAS PAYPAL
# ============================================================

def paypal_liberar_reserva(order_id, orden):

    if orden.get('id') != order_id:
        raise ValueError('Orden no válida.')

    unidades = orden.get('purchase_units', [])

    if len(unidades) != 1:
        return False

    capturas = unidades[0].get(
        'payments', {}
    ).get('captures', [])

    # Solo liberar ante una captura definitivamente fallida.
    # No liberar por timeout, desconexión o pago pendiente.

    if len(capturas) != 1:
        return False

    if capturas[0].get('status') not in (
        'DECLINED', 'FAILED'
    ):
        return False

    conexion = get_db_connection()
    cursor = conexion.cursor(dictionary=True)

    try:

        conexion.start_transaction()

        cursor.execute("""
            SELECT *
            FROM paypal_ordenes
            WHERE paypal_order_id = %s
            FOR UPDATE
        """, (order_id,))

        registro = cursor.fetchone()

        if not registro:
            return False

        if registro['estado'] == 'RELEASED':
            conexion.commit()
            return True

        if registro['id_pedido']:
            return False

        if registro['estado'] not in (
            'CAPTURING', 'PENDING'
        ):
            return False

        compra = registro['datos_compra']

        if isinstance(compra, str):
            compra = json.loads(compra)

        for producto in sorted(
            compra['productos'],
            key=lambda p: p['id_producto']
        ):

            cursor.execute("""
                UPDATE productos_vendedor
                SET cantidad = cantidad + %s
                WHERE id_producto = %s
                AND id_vendedor = %s
            """, (
                producto['cantidad'],
                producto['id_producto'],
                producto['id_vendedor']
            ))

            if cursor.rowcount != 1:
                raise RuntimeError(
                    'No se pudo recuperar el inventario.'
                )

        cursor.execute("""
            UPDATE paypal_ordenes
            SET estado = 'RELEASED',
                respuesta_paypal = %s
            WHERE paypal_order_id = %s
        """, (
            json.dumps(orden, ensure_ascii=False),
            order_id
        ))

        conexion.commit()

        return True

    except Exception:

        conexion.rollback()
        raise

    finally:

        cursor.close()
        conexion.close()



# ============================================================
# KOVA - CONCILIACION PAYPAL
# ============================================================

def paypal_conciliar_orden(order_id):

    orden = solicitud_paypal(
        'GET',
        f'/v2/checkout/orders/{order_id}'
    )

    if orden.get('id') != order_id:
        raise ValueError('Orden no válida.')

    unidades = orden.get('purchase_units', [])

    if len(unidades) != 1:
        return {'estado': 'REVISION'}

    capturas = unidades[0].get(
        'payments', {}
    ).get('captures', [])

    if len(capturas) != 1:
        return {'estado': 'REVISION'}

    captura = capturas[0]
    estado = captura.get('status')

    if estado == 'COMPLETED':

        id_pedido = paypal_registrar_captura(
            order_id, orden
        )

        return {
            'estado': 'COMPLETED',
            'id_pedido': id_pedido
        }

    if estado in ('DECLINED', 'FAILED'):

        liberado = paypal_liberar_reserva(
            order_id, orden
        )

        return {
            'estado': (
                'RELEASED' if liberado else 'REVISION'
            )
        }

    conexion = get_db_connection()
    cursor = conexion.cursor(dictionary=True)

    try:

        conexion.start_transaction()

        cursor.execute("""
            SELECT *
            FROM paypal_ordenes
            WHERE paypal_order_id = %s
            FOR UPDATE
        """, (order_id,))

        registro = cursor.fetchone()

        if not registro:
            raise ValueError('Orden no registrada.')

        if estado == 'PENDING':

            if registro['estado'] in (
                'CAPTURING', 'PENDING'
            ):

                cursor.execute("""
                    UPDATE paypal_ordenes
                    SET estado = 'PENDING',
                        respuesta_paypal = %s
                    WHERE paypal_order_id = %s
                """, (
                    json.dumps(orden, ensure_ascii=False),
                    order_id
                ))

        elif estado == 'REFUNDED':

            if (
                registro['id_pedido']
                and registro['paypal_capture_id']
                == captura.get('id')
            ):

                cursor.execute("""
                    UPDATE pedidos
                    SET estado_pago = 'reembolsado'
                    WHERE id_pedido = %s
                """, (registro['id_pedido'],))

                cursor.execute("""
                    UPDATE paypal_ordenes
                    SET estado = 'REFUNDED',
                        respuesta_paypal = %s
                    WHERE paypal_order_id = %s
                """, (
                    json.dumps(orden, ensure_ascii=False),
                    order_id
                ))

        elif estado == 'PARTIALLY_REFUNDED':

            app.logger.warning(
                'Reembolso parcial requiere revisión: %s',
                order_id
            )

        conexion.commit()

        return {'estado': estado or 'REVISION'}

    except Exception:

        conexion.rollback()
        raise

    finally:

        cursor.close()
        conexion.close()


# ============================================================
# KOVA - WEBHOOK DE PAYPAL
# ============================================================

@app.route('/api/paypal/webhook', methods=['POST'])
def paypal_webhook():

    if not PAYPAL_CONFIGURADO:
        return jsonify({'success': False}), 503

    evento = request.get_json(silent=True)

    if not isinstance(evento, dict):
        return jsonify({'success': False}), 400

    encabezados = {
        'auth_algo': request.headers.get(
            'PAYPAL-AUTH-ALGO'
        ),
        'cert_url': request.headers.get(
            'PAYPAL-CERT-URL'
        ),
        'transmission_id': request.headers.get(
            'PAYPAL-TRANSMISSION-ID'
        ),
        'transmission_sig': request.headers.get(
            'PAYPAL-TRANSMISSION-SIG'
        ),
        'transmission_time': request.headers.get(
            'PAYPAL-TRANSMISSION-TIME'
        )
    }

    if not all(encabezados.values()):
        return jsonify({'success': False}), 400

    try:

        verificacion = solicitud_paypal(
            'POST',
            '/v1/notifications/verify-webhook-signature',
            {
                **encabezados,
                'webhook_id': PAYPAL_WEBHOOK_ID,
                'webhook_event': evento
            }
        )

        if verificacion.get(
            'verification_status'
        ) != 'SUCCESS':

            return jsonify({
                'success': False
            }), 403

        
        tipo = evento.get('event_type')
        recurso = evento.get('resource', {})

        eventos_pago = (
            'PAYMENT.CAPTURE.COMPLETED',
            'PAYMENT.CAPTURE.PENDING',
            'PAYMENT.CAPTURE.DENIED',
            'PAYMENT.CAPTURE.DECLINED',
            'PAYMENT.CAPTURE.REFUNDED',
            'PAYMENT.CAPTURE.REVERSED'
        )

        if tipo in eventos_pago:

            order_id = recurso.get(
                'supplementary_data', {}
            ).get(
                'related_ids', {}
            ).get('order_id')

            if not order_id:

                app.logger.warning(
                    'Evento requiere identificar orden: %s',
                    evento.get('id')
                )

                return jsonify({
                    'success': False
                }), 503

            if (
                not isinstance(order_id, str)
                or not order_id.isalnum()
                or len(order_id) > 100
            ):

                return jsonify({
                    'success': False
                }), 400

            registro_suscripcion = buscar_suscripcion_paypal(
                order_id
            )

            if registro_suscripcion:

                resultado = conciliar_orden_suscripcion(
                    order_id
                )

                if resultado['estado'] in (
                    'COMPLETED',
                    'PENDING',
                    'DECLINED',
                    'FAILED',
                    'DENIED',
                    'REFUNDED',
                    'REVERSED',
                    'PARTIALLY_REFUNDED'
                ):

                    return jsonify({
                        'success': True
                    }), 200

                return jsonify({
                    'success': False
                }), 503

            resultado = paypal_conciliar_orden(
                order_id
            )

            if resultado['estado'] not in (
                'COMPLETED',
                'PENDING',
                'RELEASED',
                'REFUNDED'
            ):

                return jsonify({
                    'success': False
                }), 503

        return jsonify({
            'success': True
        }), 200


    except Exception:

        app.logger.exception(
            'Error al procesar webhook PayPal.'
        )

        return jsonify({
            'success': False
        }), 503



# ============================================================
# KOVA - CANCELACION SEGURA DE ORDENES PAYPAL
# ============================================================

@app.route('/api/paypal/cancelar-orden', methods=['POST'])
def paypal_cancelar_orden():

    id_usuario = session.get('id_usuario')

    if not id_usuario:
        return jsonify({
            'success': False,
            'message': 'Debes iniciar sesión.'
        }), 401

    if not origen_autorizado_kova():
        return jsonify({
            'success': False,
            'message': 'Origen no autorizado.'
        }), 403

    datos = request.get_json(silent=True)

    if not isinstance(datos, dict):
        return jsonify({'success': False}), 400

    order_id = datos.get('order_id')

    if (
        not isinstance(order_id, str)
        or not order_id.isalnum()
        or len(order_id) > 100
    ):
        return jsonify({
            'success': False,
            'message': 'Orden no válida.'
        }), 400

    conexion = None
    cursor = None

    try:

        conexion = get_db_connection()
        conexion.start_transaction()

        cursor = conexion.cursor(dictionary=True)

        cursor.execute("""
            SELECT id, estado, id_pedido
            FROM paypal_ordenes
            WHERE paypal_order_id = %s
            AND id_usuario = %s
            FOR UPDATE
        """, (
            order_id,
            id_usuario
        ))

        registro = cursor.fetchone()

        if not registro:
            conexion.rollback()
            return jsonify({
                'success': False,
                'message': 'Orden no encontrada.'
            }), 404

        if registro['estado'] == 'CANCELLED':

            conexion.commit()

            return jsonify({
                'success': True,
                'estado': 'CANCELLED'
            })

        if (
            registro['estado'] != 'CREATED'
            or registro['id_pedido']
        ):

            conexion.rollback()

            return jsonify({
                'success': False,
                'message': (
                    'La orden requiere conciliación. '
                    'No puede cancelarse automáticamente.'
                )
            }), 409

        orden = solicitud_paypal(
            'GET',
            f'/v2/checkout/orders/{order_id}'
        )

        if orden.get('id') != order_id:
            raise ValueError('Orden no válida.')

        if orden.get('status') not in (
            'CREATED',
            'SAVED',
            'PAYER_ACTION_REQUIRED',
            'VOIDED'
        ):

            conexion.rollback()

            return jsonify({
                'success': False,
                'message': (
                    'La orden ya fue autorizada '
                    'o requiere revisión.'
                )
            }), 409

        cursor.execute("""
            UPDATE paypal_ordenes
            SET estado = 'CANCELLED',
                fecha_cancelacion = NOW()
            WHERE id = %s
        """, (registro['id'],))

        conexion.commit()

        return jsonify({
            'success': True,
            'estado': 'CANCELLED',
            'message': 'Orden cancelada correctamente.'
        })

    except Exception:

        if conexion:
            conexion.rollback()

        app.logger.exception(
            'Error cancelando orden PayPal.'
        )

        return jsonify({
            'success': False,
            'message': 'No fue posible cancelar la orden.'
        }), 503

    finally:

        if cursor:
            cursor.close()

        if conexion:
            conexion.close()


# ============================================================
# FIN - WEBHOOK DE PAYPAL
# ============================================================


@app.route('/api/paypal/estado/<order_id>', methods=['GET'])
def paypal_estado_orden(order_id):

    id_usuario = session.get('id_usuario')

    if not id_usuario:
        return jsonify({
            'success': False,
            'message': 'Debes iniciar sesión.'
        }), 401

    if (
        not order_id.isalnum()
        or len(order_id) > 100
    ):
        return jsonify({'success': False}), 400

    conexion = None
    cursor = None

    try:

        conexion = get_db_connection()
        cursor = conexion.cursor(dictionary=True)

        cursor.execute("""
            SELECT
                paypal_order_id,
                estado,
                id_pedido,
                total,
                moneda
            FROM paypal_ordenes
            WHERE paypal_order_id = %s
            AND id_usuario = %s
        """, (order_id, id_usuario))

        registro = cursor.fetchone()

        if not registro:

            return jsonify({
                'success': False,
                'message': 'Orden no encontrada.'
            }), 404

        return jsonify({
            'success': True,
            'estado': registro['estado'],
            'id_pedido': registro['id_pedido'],
            'total': str(registro['total']),
            'moneda': registro['moneda']
        })

    except Exception:

        app.logger.exception(
            'Error consultando estado PayPal.'
        )

        return jsonify({
            'success': False
        }), 500

    finally:

        if cursor:
            cursor.close()

        if conexion:
            conexion.close()


# ============================================================
# KOVA - REGISTRO DE COMPRAS DE PRUEBA
# ============================================================

@app.route('/api/compras/prueba', methods=['POST'])
def registrar_compra_prueba():

    # Impedir compras simuladas en producción
    if KOVA_PRODUCCION or os.getenv(
        'KOVA_COMPRAS_PRUEBA', 'false'
    ).lower() != 'true':

        return jsonify({
            'success': False,
            'message': 'Las compras de prueba están deshabilitadas.'
        }), 403

    # Verificar sesión del comprador
    id_usuario = session.get('id_usuario')

    if not id_usuario:
        return jsonify({
            'success': False,
            'message': 'Debes iniciar sesión para realizar una compra.'
        }), 401

    # Verificar origen de la solicitud
    if not origen_autorizado_kova():
        return jsonify({
            'success': False,
            'message': 'Origen no autorizado.'
        }), 403

    datos = request.get_json(silent=True)

    if not isinstance(datos, dict):
        return jsonify({
            'success': False,
            'message': 'Solicitud no válida.'
        }), 400

    productos = datos.get('productos')

    if not isinstance(productos, list) or not productos:
        return jsonify({
            'success': False,
            'message': 'El carrito está vacío.'
        }), 400

    if len(productos) > 100:
        return jsonify({
            'success': False,
            'message': 'Demasiados productos en el carrito.'
        }), 400

    # Validar y agrupar productos repetidos
    cantidades = {}

    for producto in productos:

        if not isinstance(producto, dict):
            return jsonify({
                'success': False,
                'message': 'Producto no válido.'
            }), 400

        id_producto = producto.get('id_producto')
        cantidad = producto.get('cantidad')

        if (
            type(id_producto) is not int
            or type(cantidad) is not int
            or id_producto <= 0
            or id_producto > 2147483647
            or cantidad <= 0
            or cantidad > 1000
        ):
            return jsonify({
                'success': False,
                'message': 'Producto o cantidad no válidos.'
            }), 400

        cantidades[id_producto] = (
            cantidades.get(id_producto, 0) + cantidad
        )

        if cantidades[id_producto] > 1000:
            return jsonify({
                'success': False,
                'message': 'Cantidad máxima superada.'
            }), 400

    conexion = None
    cursor = None

    try:

        conexion = get_db_connection()
        conexion.start_transaction()

        cursor = conexion.cursor(dictionary=True)

        # Verificar que la cuenta exista y esté activa
        cursor.execute("""
            SELECT id_usuario, estado_cuenta
            FROM usuarios
            WHERE id_usuario = %s
            FOR UPDATE
        """, (id_usuario,))

        usuario = cursor.fetchone()

        if not usuario or usuario['estado_cuenta'] != 'activo':
            raise ValueError('La cuenta no está disponible.')

        detalles = []

        subtotal_general = Decimal('0.00')
        iva_general = Decimal('0.00')
        total_general = Decimal('0.00')

        # Tasa provisional para compras simuladas
        tasa_iva = Decimal('0.16')

        # Consultar productos y bloquear existencias
        for id_producto in sorted(cantidades):

            cantidad = cantidades[id_producto]

            cursor.execute("""
                SELECT
                    id_producto,
                    id_vendedor,
                    nombre_producto,
                    precio,
                    cantidad,
                    imagen_1
                FROM productos_vendedor
                WHERE id_producto = %s
                FOR UPDATE
            """, (id_producto,))

            producto = cursor.fetchone()

            if not producto:
                raise ValueError(
                    'Uno de los productos ya no está disponible.'
                )

            if producto['cantidad'] < cantidad:
                raise ValueError(
                    f"Existencias insuficientes para "
                    f"{producto['nombre_producto']}."
                )

            precio_unitario = Decimal(
                str(producto['precio'])
            ).quantize(
                Decimal('0.01'),
                rounding=ROUND_HALF_UP
            )

            if precio_unitario < 0:
                raise ValueError(
                    'Se encontró un precio no válido.'
                )

            subtotal = (
                precio_unitario * cantidad
            ).quantize(
                Decimal('0.01'),
                rounding=ROUND_HALF_UP
            )

            iva = (
                subtotal * tasa_iva
            ).quantize(
                Decimal('0.01'),
                rounding=ROUND_HALF_UP
            )

            total = subtotal + iva

            detalles.append({
                'id_producto': id_producto,
                'id_vendedor': producto['id_vendedor'],
                'nombre_producto': producto['nombre_producto'],
                'imagen_producto': producto['imagen_1'],
                'cantidad': cantidad,
                'precio_unitario': precio_unitario,
                'subtotal': subtotal,
                'iva': iva,
                'total': total
            })

            subtotal_general += subtotal
            iva_general += iva
            total_general += total

        if total_general > Decimal('9999999999.99'):
            raise ValueError('El importe supera el límite permitido.')

        # Referencia exclusiva para la compra simulada
        referencia_pago = f'PRUEBA-{uuid4().hex}'

        # Registrar encabezado del pedido
        cursor.execute("""
            INSERT INTO pedidos (
                id_usuario,
                subtotal,
                iva,
                total,
                moneda,
                metodo_pago,
                referencia_pago,
                estado_pago,
                estado_pedido,
                fecha_pago
            )
            VALUES (
                %s, %s, %s, %s,
                'MXN',
                'prueba',
                %s,
                'pagado',
                'confirmado',
                NOW()
            )
        """, (
            id_usuario,
            subtotal_general,
            iva_general,
            total_general,
            referencia_pago
        ))

        id_pedido = cursor.lastrowid

        # Registrar cada producto comprado
        for detalle in detalles:

            cursor.execute("""
                INSERT INTO detalle_pedido (
                    id_pedido,
                    id_producto,
                    id_vendedor,
                    nombre_producto,
                    imagen_producto,
                    cantidad,
                    precio_unitario,
                    subtotal,
                    iva,
                    total,
                    estado_entrega
                )
                VALUES (
                    %s, %s, %s, %s, %s,
                    %s, %s, %s, %s, %s,
                    'pendiente'
                )
            """, (
                id_pedido,
                detalle['id_producto'],
                detalle['id_vendedor'],
                detalle['nombre_producto'],
                detalle['imagen_producto'],
                detalle['cantidad'],
                detalle['precio_unitario'],
                detalle['subtotal'],
                detalle['iva'],
                detalle['total']
            ))

            # Descontar existencias
            cursor.execute("""
                UPDATE productos_vendedor
                SET cantidad = cantidad - %s
                WHERE id_producto = %s
                AND cantidad >= %s
            """, (
                detalle['cantidad'],
                detalle['id_producto'],
                detalle['cantidad']
            ))

            if cursor.rowcount != 1:
                raise ValueError(
                    'No fue posible actualizar las existencias.'
                )

        # Confirmar todas las operaciones
        conexion.commit()

        return jsonify({
            'success': True,
            'status': 'success',
            'message': 'Compra de prueba registrada correctamente.',
            'id_pedido': id_pedido,
            'referencia_pago': referencia_pago,
            'subtotal': str(subtotal_general),
            'iva': str(iva_general),
            'total': str(total_general),
            'moneda': 'MXN',
            'modo_prueba': True
        }), 201

    except (ValueError, InvalidOperation) as error:

        if conexion:
            conexion.rollback()

        return jsonify({
            'success': False,
            'message': str(error)
        }), 400

    except Exception:

        if conexion:
            conexion.rollback()

        app.logger.exception(
            'Error al registrar compra de prueba en KOVA'
        )

        return jsonify({
            'success': False,
            'message': 'No fue posible registrar la compra.'
        }), 500

    finally:

        if cursor:
            cursor.close()

        if conexion:
            conexion.close()




# -------------------------------------------------------------------
# ENDPOINTS DE SERVICIOS (PRESTADOR Y CATÁLOGO)
# -------------------------------------------------------------------

@app.route('/api/crear_servicio', methods=['POST'])
def crear_servicio():
    try:
        id_usuario = request.form.get('id_usuario')
        tipo_servicio = request.form.get('tipo_servicio')
        nombre_prestador = request.form.get('nombre_prestador')
        edad = request.form.get('edad')
        descripcion = request.form.get('descripcion')
        dias_servicio = request.form.get('dias_servicio')
        precio = request.form.get('precio')
        lugar_servicio = request.form.get('lugar_servicio')
        ubicacion = request.form.get('ubicacion', '')
        contacto = request.form.get('contacto')

        rutas_imagenes = []
        for img_key in ['imagen1', 'imagen2']:
            if img_key in request.files:
                file = request.files[img_key]
                if file and file.filename != '':
                    filename = secure_filename(f"{int(datetime.now().timestamp())}_{file.filename}")
                    filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                    file.save(filepath)
                    rutas_imagenes.append(filename)
                else:
                    rutas_imagenes.append(None)
            else:
                rutas_imagenes.append(None)

        conn = get_db_connection()
        cursor = conn.cursor()
        query = """INSERT INTO servicios (id_usuario, tipo_servicio, nombre_prestador, edad, descripcion, dias_servicio, precio, lugar_servicio, ubicacion, contacto, imagen1, imagen2) 
                   VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)"""
        valores = (id_usuario, tipo_servicio, nombre_prestador, edad, descripcion, dias_servicio, precio, lugar_servicio, ubicacion, contacto, rutas_imagenes[0], rutas_imagenes[1])
        
        cursor.execute(query, valores)
        conn.commit()
        cursor.close()
        conn.close()
        return jsonify({"success": True, "status": "success", "message": "Servicio registrado correctamente"}), 200
    except Exception as e:
        return jsonify({"success": False, "status": "error", "message": str(e)}), 500


@app.route('/api/mis_servicios/<int:id_usuario>', methods=['GET'])
def mis_servicios(id_usuario):

    conn = None
    cursor = None

    try:

        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        cursor.execute("""
            SELECT *
            FROM servicios
            WHERE id_usuario = %s
            AND estado_publicacion <> 'eliminado'
            ORDER BY id_servicio DESC
        """, (id_usuario,))

        servicios = cursor.fetchall()

        return jsonify({
            "status": "success",
            "data": servicios,
            "servicios": servicios
        }), 200

    except Exception:

        app.logger.exception(
            "Error al consultar los servicios del prestador."
        )

        return jsonify({
            "status": "error",
            "message": "No fue posible consultar tus servicios."
        }), 500

    finally:

        if cursor is not None:
            cursor.close()

        if conn is not None:
            conn.close()

@app.route('/api/editar_servicio/<int:id_servicio>', methods=['POST', 'OPTIONS'])
def editar_servicio(id_servicio):
    if request.method == 'OPTIONS':
        return '', 200
    try:
        tipo_servicio = request.form.get('tipo_servicio')
        nombre_prestador = request.form.get('nombre_prestador')
        edad = request.form.get('edad')
        descripcion = request.form.get('descripcion')
        dias_servicio = request.form.get('dias_servicio')
        precio = request.form.get('precio')
        lugar_servicio = request.form.get('lugar_servicio')
        ubicacion = request.form.get('ubicacion', '')
        contacto = request.form.get('contacto')

        conn = get_db_connection()
        cursor = conn.cursor()

        query = """UPDATE servicios 
                   SET tipo_servicio=%s, nombre_prestador=%s, edad=%s, descripcion=%s, 
                       dias_servicio=%s, precio=%s, lugar_servicio=%s, ubicacion=%s, contacto=%s 
                   WHERE id_servicio=%s"""
        cursor.execute(query, (tipo_servicio, nombre_prestador, edad, descripcion, dias_servicio, precio, lugar_servicio, ubicacion, contacto, id_servicio))

        # Procesar actualización opcional de imágenes
        for i, col in [(1, 'imagen1'), (2, 'imagen2')]:
            file = request.files.get(f'imagen{i}')
            if file and file.filename != '':
                filename = secure_filename(f"{int(datetime.now().timestamp())}_{file.filename}")
                filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                file.save(filepath)
                cursor.execute(f"UPDATE servicios SET {col} = %s WHERE id_servicio = %s", (filename, id_servicio))

        conn.commit()
        cursor.close()
        conn.close()
        return jsonify({"success": True, "status": "success", "message": "Servicio actualizado correctamente"}), 200
    except Exception as e:
        return jsonify({"success": False, "status": "error", "message": str(e)}), 500


@app.route('/api/catalogo_servicios', methods=['GET'])
def catalogo_servicios():

    conn = None
    cursor = None

    try:

        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        cursor.execute("""
            SELECT s.*
            FROM servicios AS s

            INNER JOIN usuarios AS u
                ON s.id_usuario = u.id_usuario

            WHERE s.estado_publicacion = 'activo'
            AND u.estado_cuenta = 'activo'

            ORDER BY s.id_servicio DESC
        """)

        servicios = cursor.fetchall()

        return jsonify({
            "status": "success",
            "data": servicios,
            "servicios": servicios
        }), 200

    except Exception:

        app.logger.exception(
            "Error al consultar el catálogo de servicios."
        )

        return jsonify({
            "status": "error",
            "message": "No fue posible consultar el catálogo."
        }), 500

    finally:

        if cursor is not None:
            cursor.close()

        if conn is not None:
            conn.close()

@app.route('/api/eliminar_servicio/<int:id_servicio>', methods=['DELETE', 'OPTIONS'])
def eliminar_servicio(id_servicio):
    if request.method == 'OPTIONS':
        return '', 200
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM servicios WHERE id_servicio = %s", (id_servicio,))
        conn.commit()
        cursor.close()
        conn.close()
        return jsonify({"status": "success", "message": "Servicio eliminado correctamente"}), 200
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500



# -------------------------------------------------------------------
# ENDPOINTS DE GALERÍA Y PROCESAMIENTO DE EFECTOS CON IA
# -------------------------------------------------------------------

@app.route('/api/subir_y_procesar_ia', methods=['POST', 'OPTIONS'])
def subir_y_procesar_ia():
    if request.method == 'OPTIONS':
        return '', 200

    try:
        id_mascota = request.form.get('id_mascota')
        efecto = request.form.get('efecto', 'playa_verano')
        descripcion = request.form.get('descripcion', '')

        if 'imagen' not in request.files:
            return jsonify({"status": "error", "message": "No se adjuntó ningún archivo de imagen o video."}), 400

        file = request.files['imagen']
        if file.filename == '':
            return jsonify({"status": "error", "message": "Nombre de archivo no válido."}), 400

        filename_original = secure_filename(f"orig_{int(datetime.now().timestamp())}_{file.filename}")
        input_path = os.path.join(app.config['UPLOAD_FOLDER'], filename_original)
        file.save(input_path)

        ext = os.path.splitext(file.filename)[1].lower()
        tipo_archivo = 'video' if ext in ['.mp4', '.avi', '.mov', '.webm'] else 'imagen'

        filename_generado = f"ia_{efecto}_{id_mascota}_{int(datetime.now().timestamp())}_{secure_filename(file.filename)}"
        output_path = os.path.join(app.config['GENERADOS_FOLDER'], filename_generado)

        if tipo_archivo == 'video':
            shutil.copyfile(input_path, output_path)
        else:
            ejecutar_ia_propia(input_path, output_path, efecto)

        # INSERT en la tabla correcta: galeria_ia
        conn = get_db_connection()
        cursor = conn.cursor()
        query = """
            INSERT INTO galeria_ia (id_mascota, tipo_archivo, nombre_archivo, titulo_efecto, descripcion_efecto)
            VALUES (%s, %s, %s, %s, %s)
        """
        cursor.execute(query, (id_mascota, tipo_archivo, filename_generado, efecto, descripcion))
        conn.commit()
        cursor.close()
        conn.close()

        return jsonify({
            "status": "success",
            "message": "Archivo procesado y guardado correctamente.",
            "nombre_archivo": filename_generado
        }), 200

    except Exception as e:
        print("Error en /api/subir_y_procesar_ia:", str(e))
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route('/api/galeria/<int:id_mascota>', methods=['GET'])
def obtener_galeria_mascota(id_mascota):
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        # SELECT desde la tabla correcta: galeria_ia
        cursor.execute("""
            SELECT id_galeria, id_mascota, tipo_archivo, nombre_archivo, titulo_efecto, descripcion_efecto, fecha_creacion 
            FROM galeria_ia 
            WHERE id_mascota = %s 
            ORDER BY fecha_creacion DESC
        """, (id_mascota,))
        galeria = cursor.fetchall()
        cursor.close()
        conn.close()
        return jsonify({"status": "success", "galeria": galeria}), 200
    except Exception as e:
        print("Error en /api/galeria:", str(e))
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route('/api/actualizar_foto_perfil_ia', methods=['POST', 'OPTIONS'])
def actualizar_foto_perfil_ia():
    if request.method == 'OPTIONS':
        return '', 200

    try:
        data = request.get_json() or {}
        id_mascota = data.get('id_mascota')
        nombre_archivo = data.get('nombre_archivo')

        if not id_mascota or not nombre_archivo:
            return jsonify({"status": "error", "message": "Datos incompletos."}), 400

        # Construir la URL estática para la foto de perfil del expediente
        url_foto = f"/static/generados/{nombre_archivo}"

        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("UPDATE registro_mascota SET imagen = %s WHERE id_mascota = %s", (url_foto, id_mascota))
        conn.commit()
        cursor.close()
        conn.close()

        return jsonify({"status": "success", "message": "Foto de perfil actualizada exitosamente."}), 200
    except Exception as e:
        print("Error en /api/actualizar_foto_perfil_ia:", str(e))
        return jsonify({"status": "error", "message": str(e)}), 500


# -------------------------------------------------------------------
# ENDPOINTS DE HISTORIAL CLÍNICO
# -------------------------------------------------------------------

@app.route('/actualizar_historial', methods=['POST', 'OPTIONS'])
def actualizar_historial():
    if request.method == 'OPTIONS':
        return '', 200

    try:
        id_mascota = request.form.get('id_mascota')
        nombre_mascota = request.form.get('nombre_mascota', '')
        sexo = request.form.get('sexo', '')
        fecha_nacimiento = request.form.get('fecha_nacimiento') or None
        peso = request.form.get('peso') or None
        raza = request.form.get('raza', '')
        color = request.form.get('color', '')
        esterilizado = request.form.get('esterilizado', '')
        senas_particulares = request.form.get('senas_particulares', '')
        
        nombre_tutor = request.form.get('nombre_tutor', '')
        telefono_1 = request.form.get('telefono_1', '')
        telefono_2 = request.form.get('telefono_2', '')
        email_tutor = request.form.get('email_tutor', '')
        direccion = request.form.get('direccion', '')

        actividad_medica = request.form.get('actividad_medica', '')
        subopcion_medica = request.form.get('subopcion_medica', '')

        # Guardar los campos dinámicos específicos del formulario en formato JSON
        detalles_dict = {}
        for key in request.form.keys():
            if key not in ['id_mascota', 'nombre_mascota', 'sexo', 'fecha_nacimiento', 'peso', 'raza', 'color', 
                            'esterilizado', 'senas_particulares', 'nombre_tutor', 'telefono_1', 'telefono_2', 
                            'email_tutor', 'direccion', 'actividad_medica', 'subopcion_medica']:
                detalles_dict[key] = request.form.get(key)
        
        detalles_json = json.dumps(detalles_dict, ensure_ascii=False)

        # Procesar archivo adjunto si existe
        filename_adjunto = None
        if 'consulta_imagen' in request.files:
            file = request.files['consulta_imagen']
            if file and file.filename != '':
                filename_adjunto = f"hist_{int(datetime.now().timestamp())}_{secure_filename(file.filename)}"
                filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename_adjunto)
                file.save(filepath)

        conn = get_db_connection()
        cursor = conn.cursor()

        # Insertar registro en la tabla de historial clínico
        query = """
            INSERT INTO historial_clinico 
            (id_mascota, nombre_mascota, sexo, fecha_nacimiento, peso, raza, color, esterilizado, senas_particulares,
             nombre_tutor, telefono_1, telefono_2, email_tutor, direccion, actividad_medica, subopcion_medica, 
             detalles_formulario, consulta_imagen)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """
        cursor.execute(query, (
            id_mascota, nombre_mascota, sexo, fecha_nacimiento, peso, raza, color, esterilizado, senas_particulares,
            nombre_tutor, telefono_1, telefono_2, email_tutor, direccion, actividad_medica, subopcion_medica,
            detalles_json, filename_adjunto
        ))
        conn.commit()
        cursor.close()
        conn.close()

        return jsonify({"status": "success", "message": "Historial clínico actualizado correctamente."}), 200

    except Exception as e:
        print("Error en /actualizar_historial:", str(e))
        return jsonify({"status": "error", "message": str(e)}), 500


# ============================================================
# KOVA - GENERACIÓN DEL PDF DEL EXPEDIENTE 360°
# ============================================================

@app.route(
    '/api/expediente/pdf/<int:id_mascota>',
    methods=['GET']
)
def descargar_expediente_pdf(id_mascota):

    id_usuario = session.get('id_usuario')

    if not id_usuario:

        return jsonify({
            "success": False,
            "message": "Debes iniciar sesión."
        }), 401

    conn = None
    cursor = None

    try:

        conn = get_db_connection()

        cursor = conn.cursor(dictionary=True)

        # ====================================================
        # 1. VALIDAR PROPIEDAD DE LA MASCOTA
        # ====================================================

        cursor.execute("""
            SELECT *
            FROM registro_mascota
            WHERE id_mascota = %s
              AND id_usuario = %s
              AND estado_registro IN ('activo', 'suspendido')
        """, (
            id_mascota,
            id_usuario
        ))

        mascota = cursor.fetchone()

        if not mascota:

            return jsonify({
                "success": False,
                "message": "Mascota no disponible."
            }), 404

        # ====================================================
        # 2. CONSULTAR DATOS DEL TITULAR
        # ====================================================

        cursor.execute("""
            SELECT
                id_usuario,
                nombre_completo,
                correo_electronico,
                telefono
            FROM usuarios
            WHERE id_usuario = %s
              AND estado_cuenta IN ('activo', 'suspendido')
        """, (id_usuario,))

        titular = cursor.fetchone()

        if not titular:

            return jsonify({
                "success": False,
                "message": "No se encontró una cuenta habilitada."
            }), 403

        # ====================================================
        # 3. CONSULTAR HISTORIAL CLÍNICO COMPLETO
        # ====================================================

        cursor.execute("""
            SELECT *
            FROM historial_clinico
            WHERE id_mascota = %s
            ORDER BY consulta_fecha DESC
        """, (id_mascota,))

        historial = cursor.fetchall()

        cursor.close()
        cursor = None

        conn.close()
        conn = None

        # ====================================================
        # 4. GENERAR DOCUMENTO PDF
        # ====================================================

        archivo_pdf = generar_expediente_pdf(
            mascota=mascota,
            titular=titular,
            historial=historial
        )

        nombre_mascota = secure_filename(
            str(mascota.get("nombre_mascota") or "Mascota")
        ) or "Mascota"

        nombre_archivo = (
            f"KOVA_Expediente_360_{nombre_mascota}.pdf"
        )

        # ====================================================
        # 5. ENVIAR PDF AL DISPOSITIVO
        # ====================================================

        respuesta = send_file(
            archivo_pdf,
            mimetype="application/pdf",
            as_attachment=True,
            download_name=nombre_archivo,
            max_age=0
        )

        respuesta.headers["Cache-Control"] = (
            "private, no-store, max-age=0"
        )

        respuesta.headers["X-Content-Type-Options"] = (
            "nosniff"
        )

        return respuesta

    except Exception:

        app.logger.exception(
            "Error al generar el expediente PDF."
        )

        return jsonify({
            "success": False,
            "message": (
                "No fue posible generar el expediente PDF. "
                "Inténtalo nuevamente."
            )
        }), 500

    finally:

        if cursor is not None:
            cursor.close()

        if conn is not None:
            conn.close()


@app.route('/obtener_historial/<int:id_mascota>', methods=['GET'])
def obtener_historial(id_mascota):
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM historial_clinico WHERE id_mascota = %s ORDER BY consulta_fecha DESC", (id_mascota,))
        historial = cursor.fetchall()
        cursor.close()
        conn.close()
        return jsonify({"status": "success", "data": historial}), 200
    except Exception as e:
        print("Error en /obtener_historial:", str(e))
        return jsonify({"status": "error", "message": str(e)}), 500

    

# -------------------------------------------------------------------
# SERVIR ARCHIVOS ESTÁTICOS Y SUBIDOS
# -------------------------------------------------------------------

@app.route('/static/uploads/<filename>')
def servir_uploads(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

# ============================================================
# KOVA - AUTENTICACION CON GOOGLE Y CONTROL DE CUENTAS
# ============================================================

@app.route('/api/google_login', methods=['POST', 'OPTIONS'])
def google_login():

    if request.method == 'OPTIONS':
        return '', 200

    conn = None
    cursor = None

    try:

        data = request.get_json(silent=True)

        if not isinstance(data, dict):

            return jsonify({
                "success": False,
                "message": "Solicitud no válida."
            }), 400

        token = data.get('credential')

        if not isinstance(token, str) or not token:

            return jsonify({
                "success": False,
                "message": "Token de Google no proporcionado."
            }), 400

        # ================================================
        # VERIFICAR IDENTIDAD CON GOOGLE
        # ================================================

        try:

            idinfo = id_token.verify_oauth2_token(
                token,
                google_requests.Request(),
                GOOGLE_CLIENT_ID
            )

        except ValueError:

            return jsonify({
                "success": False,
                "message": "Credencial de Google no válida."
            }), 401

        email = idinfo.get('email')
        nombre = idinfo.get('name', 'Usuario Google')

        if (
            not email
            or idinfo.get('email_verified') is not True
        ):

            return jsonify({
                "success": False,
                "message": (
                    "Google no ha verificado "
                    "tu correo electrónico."
                )
            }), 403

        # ================================================
        # CONSULTAR USUARIO EN MYSQL
        # ================================================

        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        consulta_usuario = """
            SELECT
                id_usuario,
                nombre_completo,
                correo_electronico,
                telefono,
                tipo_usuario,
                estado_cuenta,
                motivo_estado
            FROM usuarios
            WHERE correo_electronico = %s
        """

        cursor.execute(
            consulta_usuario,
            (email,)
        )

        usuario = cursor.fetchone()

        # ================================================
        # REGISTRAR NUEVOS USUARIOS
        # ================================================

        if not usuario:

            cursor.execute("""
                INSERT INTO usuarios (
                    nombre_completo,
                    correo_electronico,
                    tipo_usuario,
                    estado_cuenta
                )
                VALUES (%s, %s, %s, %s)
            """, (
                nombre,
                email,
                'Titular de mascota',
                'activo'
            ))

            conn.commit()

            cursor.execute(
                consulta_usuario,
                (email,)
            )

            usuario = cursor.fetchone()

        if not usuario:

            return jsonify({
                "success": False,
                "message": "No fue posible recuperar la cuenta."
            }), 500

        # ================================================
        # VALIDAR ESTADO ADMINISTRATIVO
        # ================================================

        estado_cuenta = str(
            usuario.get('estado_cuenta') or ''
        ).strip().lower()

        # CUENTA BLOQUEADA

        if estado_cuenta == 'bloqueado':

            return jsonify({
                "success": False,
                "status": "error",
                "codigo": "CUENTA_BLOQUEADA",
                "estado_cuenta": "bloqueado",
                "message": (
                    "Tu cuenta ha sido bloqueada "
                    "por la administración de KOVA. "
                    "Comunícate con nuestro equipo de soporte."
                )
            }), 403

        # CUENTA ELIMINADA

        if estado_cuenta == 'eliminado':

            return jsonify({
                "success": False,
                "status": "error",
                "codigo": "CUENTA_ELIMINADA",
                "message": (
                    "Esta cuenta ya no está disponible."
                )
            }), 403

        # CUENTA NO HABILITADA

        if estado_cuenta not in (
            'activo',
            'suspendido'
        ):

            return jsonify({
                "success": False,
                "status": "error",
                "codigo": "CUENTA_NO_DISPONIBLE",
                "message": (
                    "Tu cuenta no se encuentra habilitada."
                )
            }), 403

        # ================================================
        # CREAR SESION AUTORIZADA
        # ================================================

        session.clear()

        session['id_usuario'] = usuario['id_usuario']

        session['estado_cuenta'] = estado_cuenta

        session.permanent = True

        tipo_usuario = str(
            usuario.get('tipo_usuario')
            or 'Titular de mascota'
        ).strip()

        usuario['estado_cuenta'] = estado_cuenta

        motivo_estado = usuario.pop(
            'motivo_estado',
            None
        )

        # ================================================
        # CUENTA SUSPENDIDA
        # ================================================

        if estado_cuenta == 'suspendido':

            return jsonify({
                "success": True,
                "status": "success",
                "codigo": "CUENTA_SUSPENDIDA",
                "estado_cuenta": "suspendido",
                "operaciones_permitidas": False,
                "motivo": motivo_estado,
                "message": (
                    "Tu cuenta está suspendida. "
                    "Puedes ingresar, pero no podrás "
                    "realizar operaciones hasta que "
                    "sea reactivada."
                ),
                "user": usuario,
                "tipo_usuario": tipo_usuario
            }), 200

        # ================================================
        # CUENTA ACTIVA
        # ================================================

        return jsonify({
            "success": True,
            "status": "success",
            "estado_cuenta": "activo",
            "operaciones_permitidas": True,
            "message": (
                f"¡Bienvenido, {usuario['nombre_completo']}!"
            ),
            "user": usuario,
            "tipo_usuario": tipo_usuario
        }), 200

    except Exception:

        if conn is not None:
            conn.rollback()

        app.logger.exception(
            "Error durante la autenticación con Google."
        )

        return jsonify({
            "success": False,
            "status": "error",
            "message": (
                "No fue posible iniciar sesión con Google. "
                "Intenta nuevamente."
            )
        }), 500

    finally:

        if cursor is not None:
            cursor.close()

        if conn is not None:
            conn.close()

# ============================================================
# KOVA - PERFIL DE USUARIO
# ============================================================

@app.route('/perfil')
def perfil_usuario():
    if not session.get('id_usuario'):
        return redirect('/login')

    return render_template('perfil.html')



# ============================================================
# KOVA - CONSULTAR PRODUCTOS COMPRADOS
# ============================================================

@app.route('/api/perfil/compras', methods=['GET'])
def consultar_compras_perfil():

    id_usuario = session.get('id_usuario')

    if not id_usuario:
        return jsonify({
            'success': False,
            'message': 'Debes iniciar sesión.'
        }), 401

    conexion = None
    cursor = None

    try:

        conexion = get_db_connection()
        cursor = conexion.cursor(dictionary=True)

        # Verificar estado de la cuenta
        cursor.execute("""
            SELECT estado_cuenta
            FROM usuarios
            WHERE id_usuario = %s
        """, (id_usuario,))

        usuario = cursor.fetchone()

        if not usuario or usuario['estado_cuenta'] not in ('activo', 'suspendido'):
            return jsonify({
                'success': False,
                'message': 'Cuenta no disponible.'
            }), 403

        # Consultar únicamente las compras del usuario
        cursor.execute("""
            SELECT
                p.id_pedido,
                p.fecha_compra,
                p.fecha_pago,
                p.moneda,
                p.metodo_pago,
                p.estado_pago,
                p.estado_pedido,
                d.id_detalle,
                d.id_producto,
                d.id_vendedor,
                d.nombre_producto,
                d.imagen_producto,
                d.cantidad,
                d.precio_unitario,
                d.subtotal,
                d.iva,
                d.total,
                d.estado_entrega,
                u.nombre_completo AS nombre_vendedor
            FROM pedidos AS p

            INNER JOIN detalle_pedido AS d
                ON p.id_pedido = d.id_pedido

            INNER JOIN usuarios AS u
                ON d.id_vendedor = u.id_usuario

            WHERE p.id_usuario = %s
                AND p.estado_pago IN (
                    'pagado',
                    'reembolsado'
                )

            ORDER BY
                p.fecha_compra DESC,
                d.id_detalle DESC
        """, (id_usuario,))

        compras = cursor.fetchall()

        for compra in compras:

            for campo in [
                'precio_unitario',
                'subtotal',
                'iva',
                'total'
            ]:

                if compra.get(campo) is not None:
                    compra[campo] = str(compra[campo])

            for campo in [
                'fecha_compra',
                'fecha_pago'
            ]:

                if compra.get(campo):
                    compra[campo] = compra[campo].isoformat()

            compra['modo_prueba'] = (
                compra['metodo_pago'] == 'prueba'
            )

        return jsonify({
            'success': True,
            'compras': compras,
            'total_registros': len(compras)
        }), 200

    except Exception:

        app.logger.exception(
            'Error al consultar compras del perfil'
        )

        return jsonify({
            'success': False,
            'message': 'No fue posible consultar las compras.'
        }), 500

    finally:

        if cursor:
            cursor.close()

        if conexion:
            conexion.close()




# ============================================================
# KOVA - PRODUCTOS Y SERVICIOS DEL PERFIL
# ============================================================

@app.route('/api/perfil/activos', methods=['GET'])
def activos_del_perfil():

    id_usuario = session.get('id_usuario')

    if not id_usuario:
        return jsonify({
            'success': False,
            'message': 'Debes iniciar sesión.'
        }), 401

    conexion = None
    cursor = None

    try:
        conexion = get_db_connection()
        cursor = conexion.cursor(dictionary=True)

        cursor.execute("""
            SELECT tipo_usuario, estado_cuenta
            FROM usuarios
            WHERE id_usuario = %s
        """, (id_usuario,))

        usuario = cursor.fetchone()

        if not usuario or usuario['estado_cuenta'] not in ('activo', 'suspendido'):
            return jsonify({
                'success': False,
                'message': 'Cuenta no disponible.'
            }), 403

        tipo = str(
            usuario['tipo_usuario'] or ''
        ).strip().lower()

        # VENDEDOR DE PRODUCTOS
        if 'vendedor' in tipo:

            cursor.execute("""
                SELECT
                    id_producto,
                    nombre_producto AS nombre,
                    descripcion,
                    precio,
                    cantidad,
                    imagen_1 AS imagen,
                    imagen_2,
                    imagen_3,
                    imagen_4,
                    imagen_5
                FROM productos_vendedor
                WHERE id_vendedor = %s
                ORDER BY fecha_registro DESC
            """, (id_usuario,))

            categoria = 'productos'

        # PRESTADOR DE SERVICIOS
        elif 'prestador' in tipo:

            cursor.execute("""
                SELECT
                    id_servicio,
                    tipo_servicio AS nombre,
                    descripcion,
                    precio,
                    dias_servicio,
                    lugar_servicio,
                    imagen1 AS imagen,
                    imagen2
                FROM servicios
                WHERE id_usuario = %s
                ORDER BY fecha_registro DESC
            """, (id_usuario,))

            categoria = 'servicios'

        else:

            return jsonify({
                'success': False,
                'message': 'Esta cuenta no es comercial.'
            }), 403

        registros = cursor.fetchall()

        for registro in registros:

            if registro.get('precio') is not None:
                registro['precio'] = float(
                    registro['precio']
                )

        return jsonify({
            'success': True,
            'categoria': categoria,
            'activos': registros
        }), 200

    except Exception:

        app.logger.exception(
            'Error al consultar activos del perfil'
        )

        return jsonify({
            'success': False,
            'message': 'No fue posible cargar los registros.'
        }), 500

    finally:

        if cursor:
            cursor.close()

        if conexion:
            conexion.close()


@app.route('/api/perfil', methods=['GET', 'PUT'])
def api_perfil():
    id_usuario = session.get('id_usuario')

    if not id_usuario:
        return jsonify({
            'success': False,
            'message': 'Debes iniciar sesión.'
        }), 401
    
    # Comprobar el origen de las solicitudes de modificación
    if request.method == 'PUT':

        if not origen_autorizado_kova():
            return jsonify({
                'success': False,
                'message': 'Origen no autorizado.'
            }), 403


    conexion = None
    cursor = None

    try:
        conexion = get_db_connection()
        cursor = conexion.cursor(dictionary=True)

        # Primero comprobar que la cuenta exista y esté activa
        cursor.execute("""
            SELECT id_usuario, estado_cuenta
            FROM usuarios
            WHERE id_usuario = %s
        """, (id_usuario,))

        cuenta = cursor.fetchone()

        if not cuenta:
            session.clear()
            return jsonify({
                'success': False,
                'message': 'Usuario no encontrado.'
            }), 404

        estado_cuenta = str(
            cuenta.get('estado_cuenta') or ''
        ).strip().lower()

        # Impedir el acceso a cuentas bloqueadas,
        # eliminadas o no disponibles.

        if estado_cuenta not in ('activo', 'suspendido'):

            session.clear()

            return jsonify({
                'success': False,
                'codigo': 'ACCESO_RESTRINGIDO',
                'message': (
                    'Tu cuenta tiene restringido el acceso. '
                    'Comunícate con soporte de KOVA.'
                )
            }), 403

        # Permitir consultar el perfil, pero impedir
        # modificaciones cuando la cuenta esté suspendida.

        if (
            estado_cuenta == 'suspendido'
            and request.method not in ('GET', 'HEAD')
        ):

            return jsonify({
                'success': False,
                'codigo': 'CUENTA_SUSPENDIDA',
                'estado_cuenta': 'suspendido',
                'message': (
                    'Tu cuenta está suspendida. '
                    'No puedes modificar tu perfil '
                    'hasta que sea reactivada.'
                )
            }), 403

        # Actualizar datos personales
        if request.method == 'PUT':
            datos = request.get_json(silent=True) or {}

            nombre = str(
                datos.get('nombre_completo') or ''
            ).strip()

            telefono = str(
                datos.get('telefono') or ''
            ).strip()

            if not 2 <= len(nombre) <= 150:
                return jsonify({
                    'success': False,
                    'message': 'El nombre debe tener entre 2 y 150 caracteres.'
                }), 400

            if not 1 <= len(telefono) <= 20:
                return jsonify({
                    'success': False,
                    'message': 'Ingresa un teléfono válido.'
                }), 400

            cursor.execute("""
                UPDATE usuarios
                SET nombre_completo = %s,
                    telefono = %s
                WHERE id_usuario = %s
            """, (nombre, telefono, id_usuario))

            conexion.commit()

        # Obtener información actualizada
        cursor.execute("""
            SELECT
                id_usuario,
                nombre_completo,
                correo_electronico,
                telefono,
                tipo_usuario,
                foto_perfil,
                rol_sistema,
                estado_cuenta,
                fecha_registro
            FROM usuarios
            WHERE id_usuario = %s
        """, (id_usuario,))

        usuario = cursor.fetchone()

        if usuario.get('fecha_registro'):
            usuario['fecha_registro'] = (
                usuario['fecha_registro'].isoformat()
            )

        return jsonify({
            'success': True,
            'user': usuario
        }), 200

    except Exception:
        app.logger.exception('Error en perfil de KOVA')

        return jsonify({
            'success': False,
            'message': 'No fue posible procesar el perfil.'
        }), 500

    finally:
        if cursor:
            cursor.close()

        if conexion:
            conexion.close()



@app.route('/api/logout', methods=['POST'])
def cerrar_sesion_kova():
    if not origen_autorizado_kova():
        return jsonify({
            'success': False,
            'message': 'Origen no autorizado.'
        }), 403

    session.clear()

    return jsonify({
        'success': True
    }), 200



# ============================================================
# KOVA - FOTO DE PERFIL Y MASCOTAS DEL USUARIO
# ============================================================

@app.route('/api/perfil/foto', methods=['POST'])
def subir_foto_perfil():
    id_usuario = session.get('id_usuario')

    if not id_usuario:
        return jsonify({
            'success': False,
            'message': 'Debes iniciar sesión.'
        }), 401

    
    if not origen_autorizado_kova():
        return jsonify({
            'success': False,
            'message': 'Origen no autorizado.'
        }), 403


    archivo = request.files.get('foto')

    if not archivo or not archivo.filename:
        return jsonify({
            'success': False,
            'message': 'Selecciona una fotografía.'
        }), 400

    # Máximo 5 MB
    contenido = archivo.read(5 * 1024 * 1024 + 1)

    if len(contenido) > 5 * 1024 * 1024:
        return jsonify({
            'success': False,
            'message': 'La imagen no debe superar 5 MB.'
        }), 413

    import io

    try:
        imagen = Image.open(io.BytesIO(contenido))
        imagen.verify()

        imagen = Image.open(io.BytesIO(contenido))
        imagen = imagen.convert('RGB')
        imagen.thumbnail((600, 600))

    except (UnidentifiedImageError, OSError, ValueError):
        return jsonify({
            'success': False,
            'message': 'Selecciona una imagen válida.'
        }), 400

    carpeta = Path(app.static_folder) / 'uploads' / 'perfiles'
    carpeta.mkdir(parents=True, exist_ok=True)

    nombre_archivo = f'{uuid4().hex}.jpg'
    destino = carpeta / nombre_archivo
    ruta_web = f'/static/uploads/perfiles/{nombre_archivo}'

    conexion = None
    cursor = None

    try:
        conexion = get_db_connection()
        cursor = conexion.cursor(dictionary=True)

        cursor.execute("""
            SELECT estado_cuenta
            FROM usuarios
            WHERE id_usuario = %s
        """, (id_usuario,))

        usuario = cursor.fetchone()

        if not usuario or usuario['estado_cuenta'] != 'activo':
            return jsonify({
                'success': False,
                'message': 'Cuenta no disponible.'
            }), 403

        imagen.save(destino, 'JPEG', quality=85)

        cursor.execute("""
            UPDATE usuarios
            SET foto_perfil = %s
            WHERE id_usuario = %s
        """, (ruta_web, id_usuario))

        conexion.commit()

        return jsonify({
            'success': True,
            'message': 'Foto actualizada correctamente.',
            'foto_perfil': ruta_web
        })

    except Exception:
        app.logger.exception('Error al actualizar foto de perfil')

        if destino.exists():
            destino.unlink()

        return jsonify({
            'success': False,
            'message': 'No fue posible guardar la fotografía.'
        }), 500

    finally:
        if cursor:
            cursor.close()
        if conexion:
            conexion.close()


@app.route('/api/perfil/mascotas', methods=['GET'])
def mascotas_del_perfil():
    id_usuario = session.get('id_usuario')

    if not id_usuario:
        return jsonify({
            'success': False,
            'message': 'Debes iniciar sesión.'
        }), 401

    conexion = None
    cursor = None

    try:
        conexion = get_db_connection()
        cursor = conexion.cursor(dictionary=True)

        cursor.execute("""
            SELECT estado_cuenta
            FROM usuarios
            WHERE id_usuario = %s
        """, (id_usuario,))

        usuario = cursor.fetchone()

        if not usuario or usuario['estado_cuenta'] not in ('activo', 'suspendido'):
            return jsonify({
                'success': False,
                'message': 'Cuenta no disponible.'
            }), 403

        
        cursor.execute("""
            SELECT
                id_mascota,
                nombre_mascota,
                raza,
                sexo,
                color,
                imagen,
                fecha_nacimiento,
                estado_registro
            FROM registro_mascota
            WHERE id_usuario = %s
            AND estado_registro IN ('activo', 'suspendido')
            ORDER BY id_mascota DESC
        """, (id_usuario,))


        mascotas = cursor.fetchall()

        for mascota in mascotas:
            fecha = mascota.get('fecha_nacimiento')
            if fecha:
                mascota['fecha_nacimiento'] = fecha.isoformat()

        return jsonify({
            'success': True,
            'mascotas': mascotas
        })

    except Exception:
        app.logger.exception('Error al cargar mascotas del perfil')

        return jsonify({
            'success': False,
            'message': 'No fue posible cargar las mascotas.'
        }), 500

    finally:
        if cursor:
            cursor.close()
        if conexion:
            conexion.close()



# ============================================================
# KOVA - ELIMINAR MASCOTA DESDE EL PERFIL
# ============================================================

@app.route(
    '/api/perfil/mascotas/<int:id_mascota>',
    methods=['DELETE']
)
def eliminar_mascota_perfil(id_mascota):

    id_usuario = session.get('id_usuario')

    if not id_usuario:
        return jsonify({
            'success': False,
            'message': 'Debes iniciar sesión.'
        }), 401

    
    # Verificar origen de la solicitud
    if not origen_autorizado_kova():
        return jsonify({
            'success': False,
            'message': 'Origen no autorizado.'
        }), 403


    conexion = None
    cursor = None

    try:
        conexion = get_db_connection()
        conexion.start_transaction()

        cursor = conexion.cursor(dictionary=True)

        # Verificar que la cuenta esté activa
        cursor.execute("""
            SELECT estado_cuenta
            FROM usuarios
            WHERE id_usuario = %s
            FOR UPDATE
        """, (id_usuario,))

        usuario = cursor.fetchone()

        if not usuario or usuario['estado_cuenta'] != 'activo':

            conexion.rollback()

            return jsonify({
                'success': False,
                'message': 'La cuenta no está disponible.'
            }), 403

        # Verificar que la mascota pertenezca al usuario
        cursor.execute("""
            SELECT id_mascota, nombre_mascota, estado_registro
            FROM registro_mascota
            WHERE id_mascota = %s
              AND id_usuario = %s
            FOR UPDATE
        """, (id_mascota, id_usuario))

        mascota = cursor.fetchone()

        if mascota and mascota['estado_registro'] != 'activo':

            conexion.rollback()

            return jsonify({
                'success': False,
                'codigo': 'MASCOTA_RESTRINGIDA',
                'message': (
                    'Esta mascota tiene una restricción '
                    'administrativa. Contacta con el '
                    'equipo de soporte de KOVA.'
                )
            }), 403

        if not mascota:

            conexion.rollback()

            return jsonify({
                'success': False,
                'message': 'Mascota no encontrada.'
            }), 404

        # KOVA - ELIMINACION LOGICA DE MASCOTA
        cursor.execute("""
            UPDATE registro_mascota
            SET
                estado_registro = 'eliminado',
                motivo_baja = %s,
                id_admin_baja = NULL
            WHERE id_mascota = %s
              AND id_usuario = %s
              AND estado_registro = 'activo'
        """, (
            'Baja solicitada por el titular de la mascota.',
            id_mascota,
            id_usuario
        ))

        if cursor.rowcount != 1:
            raise RuntimeError(
                'No se pudo eliminar el registro principal.'
            )

        # Confirmar todos los cambios
        conexion.commit()

        return jsonify({
            'success': True,
            'message': (
                f"{mascota['nombre_mascota']} "
                "fue eliminada correctamente."
            )
        }), 200

    except Exception:

        if conexion:
            conexion.rollback()

        app.logger.exception(
            'Error al eliminar mascota del perfil'
        )

        return jsonify({
            'success': False,
            'message': 'No fue posible eliminar la mascota.'
        }), 500

    finally:

        if cursor:
            cursor.close()

        if conexion:
            conexion.close()


# ============================================================
# KOVA - CONCILIACION ADMINISTRATIVA
# ============================================================

@app.cli.command('conciliar-paypal')
def conciliar_paypal_cli():

    conexion = get_db_connection()
    cursor = conexion.cursor(dictionary=True)

    try:

        cursor.execute("""
            SELECT paypal_order_id
            FROM paypal_ordenes
            WHERE estado IN (
                'CAPTURING',
                'PENDING',
                'COMPLETED',
                'PARTIALLY_REFUNDED'
            )
            ORDER BY fecha_actualizacion ASC
        """)

        ordenes = cursor.fetchall()

    finally:

        cursor.close()
        conexion.close()

    procesadas = 0
    errores = 0

    for registro in ordenes:

        order_id = registro['paypal_order_id']

        try:

            resultado = paypal_conciliar_orden(
                order_id
            )

            print(
                order_id,
                resultado.get('estado')
            )

            procesadas += 1

        except Exception:

            errores += 1

            app.logger.exception(
                'Error conciliando orden %s',
                order_id
            )

    print(
        f'Órdenes consultadas: {procesadas}. '
        f'Errores: {errores}.'
    )

# ==========================================================
# CONFIGURACIÓN DE SUSCRIPCIONES KOVA
# ==========================================================

PLANES_SUSCRIPCIONES = {
    "individual": {
        "nombre": "Individual",
        "precio": Decimal("1.00")
    },
    "familiar": {
        "nombre": "Familiar",
        "precio": Decimal("1.50")
    },
    "premier": {
        "nombre": "Premier",
        "precio": Decimal("2.00")
    }
}


# ==========================================================
# KOVA - INTEGRACION DE SUSCRIPCIONES CON PAYPAL
# ==========================================================

PLANES_SUSCRIPCIONES = {
    "individual": {
        "nombre": "Individual",
        "precio": Decimal("1.00")
    },
    "familiar": {
        "nombre": "Familiar",
        "precio": Decimal("1.50")
    },
    "premier": {
        "nombre": "Premier",
        "precio": Decimal("2.00")
    }
}


def suscripciones_pagos_habilitados():

    return (
        PAYPAL_CONFIGURADO
        and os.getenv(
            "KOVA_PAGOS_HABILITADOS", "false"
        ).lower() == "true"
    )


def buscar_suscripcion_paypal(order_id):

    conexion = get_db_connection()
    cursor = conexion.cursor(dictionary=True)

    try:

        cursor.execute("""
            SELECT *
            FROM suscripciones
            WHERE paypal_order_id = %s
        """, (order_id,))

        return cursor.fetchone()

    finally:

        cursor.close()
        conexion.close()


# ==========================================================
# CONFIGURACION PUBLICA DE SUSCRIPCIONES
# ==========================================================

@app.route('/api/suscripciones/configuracion', methods=['GET'])
def configuracion_suscripciones():

    if not session.get('id_usuario'):

        return jsonify({
            'success': False,
            'message': 'Debes iniciar sesión.'
        }), 401

    if not suscripciones_pagos_habilitados():

        return jsonify({
            'success': False,
            'message': 'Los pagos no están habilitados.'
        }), 503

    return jsonify({
        'success': True,
        'client_id': PAYPAL_CLIENT_ID,
        'modo': PAYPAL_MODE,
        'moneda': 'MXN',
        'planes': {
            clave: {
                'nombre': plan['nombre'],
                'precio': str(plan['precio'])
            }
            for clave, plan in PLANES_SUSCRIPCIONES.items()
        }
    })


# ==========================================================
# CONSULTAR SUSCRIPCION ACTIVA
# ==========================================================

@app.route('/api/suscripciones/actual', methods=['GET'])
def consultar_suscripcion_actual():

    id_usuario = session.get('id_usuario')

    if not id_usuario:

        return jsonify({
            'success': False,
            'message': 'Debes iniciar sesión.'
        }), 401

    conexion = get_db_connection()
    cursor = conexion.cursor(dictionary=True)

    try:

        cursor.execute("""
            SELECT
                id_suscripcion,
                plan,
                importe,
                moneda,
                fecha_inicio,
                fecha_vencimiento
            FROM suscripciones
            WHERE id_usuario = %s
              AND estado_pago = 'pagado'
              AND fecha_inicio <= UTC_TIMESTAMP()
              AND fecha_vencimiento > UTC_TIMESTAMP()
            ORDER BY fecha_inicio DESC,
                     id_suscripcion DESC
            LIMIT 1
        """, (id_usuario,))

        registro = cursor.fetchone()

        if not registro:

            return jsonify({
                'success': True,
                'activa': False,
                'suscripcion': None
            })

        return jsonify({
            'success': True,
            'activa': True,
            'suscripcion': {
                'plan': registro['plan'],
                'importe': str(registro['importe']),
                'moneda': registro['moneda'],
                'fecha_inicio':
                    registro['fecha_inicio'].isoformat() + 'Z',
                'fecha_vencimiento':
                    registro['fecha_vencimiento'].isoformat() + 'Z'
            }
        })

    finally:

        cursor.close()
        conexion.close()


# ==========================================================
# CREAR ORDEN DE SUSCRIPCION
# ==========================================================

@app.route('/api/suscripciones/crear-orden', methods=['POST'])
def crear_orden_suscripcion():

    import uuid

    id_usuario = session.get('id_usuario')

    if not id_usuario:

        return jsonify({
            'success': False,
            'message': 'Debes iniciar sesión.'
        }), 401

    if not origen_autorizado_kova():

        return jsonify({
            'success': False,
            'message': 'Origen no autorizado.'
        }), 403

    if not suscripciones_pagos_habilitados():

        return jsonify({
            'success': False,
            'message': 'Los pagos no están habilitados.'
        }), 503

    datos = request.get_json(silent=True)

    if not isinstance(datos, dict):

        return jsonify({
            'success': False,
            'message': 'Solicitud no válida.'
        }), 400

    clave_plan = str(
        datos.get('plan', '')
    ).strip().lower()

    plan = PLANES_SUSCRIPCIONES.get(clave_plan)

    if not plan:

        return jsonify({
            'success': False,
            'message': 'El plan seleccionado no existe.'
        }), 400

    conexion = None
    cursor = None

    try:

        conexion = get_db_connection()
        cursor = conexion.cursor(dictionary=True)

        cursor.execute("""
            SELECT id_usuario, estado_cuenta
            FROM usuarios
            WHERE id_usuario = %s
        """, (id_usuario,))

        usuario = cursor.fetchone()

        if (
            not usuario
            or usuario['estado_cuenta'] != 'activo'
        ):

            return jsonify({
                'success': False,
                'message': 'La cuenta no está disponible.'
            }), 403

        referencia = str(uuid.uuid4())

        orden = solicitud_paypal(
            'POST',
            '/v2/checkout/orders',
            {
                'intent': 'CAPTURE',
                'purchase_units': [{
                    'reference_id': 'KOVA-SUSCRIPCION',
                    'custom_id': (
                        f'SUSCRIPCION:{id_usuario}:{clave_plan}'
                    ),
                    'description': (
                        f"Suscripción KOVA - {plan['nombre']}"
                    ),
                    'amount': {
                        'currency_code': 'MXN',
                        'value': str(plan['precio'])
                    }
                }],
                'payment_source': {
                    'paypal': {
                        'experience_context': {
                            'brand_name': 'KOVA',
                            'shipping_preference': 'NO_SHIPPING',
                            'user_action': 'PAY_NOW'
                        }
                    }
                }
            },
            referencia
        )

        order_id = orden.get('id')

        if not order_id:

            raise RuntimeError(
                'PayPal no devolvió una orden.'
            )

        cursor.execute("""
            INSERT INTO suscripciones (
                id_usuario,
                plan,
                importe,
                moneda,
                paypal_order_id,
                estado_pago
            )
            VALUES (%s, %s, %s, %s, %s, 'pendiente')
        """, (
            id_usuario,
            clave_plan,
            plan['precio'],
            'MXN',
            order_id
        ))

        conexion.commit()

        return jsonify({
            'success': True,
            'order_id': order_id
        }), 201

    except Exception:

        if conexion:
            conexion.rollback()

        app.logger.exception(
            'Error creando orden de suscripción.'
        )

        return jsonify({
            'success': False,
            'message': 'No fue posible crear la orden.'
        }), 503

    finally:

        if cursor:
            cursor.close()

        if conexion:
            conexion.close()


# ==========================================================
# VALIDAR Y CONCILIAR PAGO DE SUSCRIPCION
# ==========================================================

def conciliar_orden_suscripcion(order_id):

    orden = solicitud_paypal(
        'GET',
        f'/v2/checkout/orders/{order_id}'
    )

    if orden.get('id') != order_id:

        raise ValueError('Identificador de orden inválido.')

    unidades = orden.get('purchase_units', [])

    if len(unidades) != 1:

        raise ValueError('Orden de suscripción inválida.')

    unidad = unidades[0]

    capturas = unidad.get(
        'payments', {}
    ).get('captures', [])

    conexion = get_db_connection()
    cursor = conexion.cursor(dictionary=True)

    try:

        conexion.start_transaction()

        cursor.execute("""
            SELECT *
            FROM suscripciones
            WHERE paypal_order_id = %s
            FOR UPDATE
        """, (order_id,))

        registro = cursor.fetchone()

        if not registro:

            raise ValueError('Suscripción no registrada.')

        referencia_esperada = (
            f"SUSCRIPCION:{registro['id_usuario']}:"
            f"{registro['plan']}"
        )

        if (
            unidad.get('reference_id') != 'KOVA-SUSCRIPCION'
            or unidad.get('custom_id') != referencia_esperada
        ):

            raise ValueError('Referencia de pago inválida.')

        importe_orden = unidad.get('amount', {})

        if (
            importe_orden.get('currency_code') != 'MXN'
            or Decimal(str(importe_orden.get('value')))
               != registro['importe']
        ):

            raise ValueError('Importe de orden incorrecto.')

        if not capturas:

            conexion.commit()

            return {
                'estado': orden.get('status', 'PENDING')
            }

        if len(capturas) != 1:

            raise ValueError('Número de capturas inválido.')

        captura = capturas[0]
        capture_id = captura.get('id')
        estado = captura.get('status')
        importe = captura.get('amount', {})

        if not capture_id:

            raise ValueError('Captura sin identificador.')

        if (
            importe.get('currency_code') != 'MXN'
            or Decimal(str(importe.get('value')))
               != registro['importe']
        ):

            raise ValueError('Importe capturado incorrecto.')

        if (
            registro['paypal_capture_id']
            and registro['paypal_capture_id'] != capture_id
        ):

            raise ValueError('La captura no coincide.')

        if estado == 'COMPLETED':

            if registro['estado_pago'] == 'pendiente':

                cursor.execute("""
                    UPDATE suscripciones
                    SET
                        estado_pago = 'pagado',
                        paypal_capture_id = %s,
                        fecha_inicio = UTC_TIMESTAMP(),
                        fecha_vencimiento = DATE_ADD(
                            UTC_TIMESTAMP(),
                            INTERVAL 1 MONTH
                        )
                    WHERE id_suscripcion = %s
                """, (
                    capture_id,
                    registro['id_suscripcion']
                ))

        elif estado in ('REFUNDED', 'REVERSED'):

            cursor.execute("""
                UPDATE suscripciones
                SET estado_pago = 'reembolsado',
                    paypal_capture_id = %s
                WHERE id_suscripcion = %s
            """, (
                capture_id,
                registro['id_suscripcion']
            ))

        elif estado in ('DECLINED', 'FAILED', 'DENIED'):

            cursor.execute("""
                UPDATE suscripciones
                SET estado_pago = 'cancelado'
                WHERE id_suscripcion = %s
                  AND estado_pago = 'pendiente'
            """, (registro['id_suscripcion'],))

        elif estado == 'PARTIALLY_REFUNDED':

            app.logger.warning(
                'Reembolso parcial de suscripción: %s',
                order_id
            )

        conexion.commit()

        return {
            'estado': estado,
            'capture_id': capture_id
        }

    except Exception:

        conexion.rollback()
        raise

    finally:

        cursor.close()
        conexion.close()


# ==========================================================
# CAPTURAR PAGO DE SUSCRIPCION
# ==========================================================

@app.route('/api/suscripciones/capturar-orden', methods=['POST'])
def capturar_orden_suscripcion():

    import hashlib

    id_usuario = session.get('id_usuario')

    if not id_usuario:

        return jsonify({
            'success': False,
            'message': 'Debes iniciar sesión.'
        }), 401

    if not origen_autorizado_kova():

        return jsonify({
            'success': False,
            'message': 'Origen no autorizado.'
        }), 403

    datos = request.get_json(silent=True)

    if not isinstance(datos, dict):

        return jsonify({'success': False}), 400

    order_id = datos.get('order_id')

    if (
        not isinstance(order_id, str)
        or not order_id.isalnum()
        or len(order_id) > 100
    ):

        return jsonify({
            'success': False,
            'message': 'Orden no válida.'
        }), 400

    try:

        registro = buscar_suscripcion_paypal(order_id)

        if (
            not registro
            or int(registro['id_usuario']) != int(id_usuario)
        ):

            return jsonify({
                'success': False,
                'message': 'Orden no encontrada.'
            }), 404

        resultado = conciliar_orden_suscripcion(order_id)

        if resultado['estado'] == 'APPROVED':

            if (
                not suscripciones_pagos_habilitados()
                or registro['estado_pago'] != 'pendiente'
            ):

                return jsonify({
                    'success': False,
                    'message': 'Captura no autorizada.'
                }), 409

            referencia = hashlib.sha256(
                f'KOVA-SUS-{order_id}'.encode()
            ).hexdigest()[:38]

            try:

                solicitud_paypal(
                    'POST',
                    f'/v2/checkout/orders/{order_id}/capture',
                    {},
                    referencia
                )

            except RuntimeError:

                app.logger.warning(
                    'Verificando resultado de captura: %s',
                    order_id
                )

            resultado = conciliar_orden_suscripcion(order_id)

        registro = buscar_suscripcion_paypal(order_id)

        if (
            resultado['estado'] == 'COMPLETED'
            and registro['estado_pago'] == 'pagado'
        ):

            return jsonify({
                'success': True,
                'estado': 'COMPLETED',
                'message': 'Suscripción activada correctamente.'
            })

        return jsonify({
            'success': False,
            'estado': resultado['estado'],
            'message': (
                'El pago aún no está confirmado. '
                'Consulta el estado antes de volver a pagar.'
            )
        }), 202

    except Exception:

        app.logger.exception(
            'Error capturando suscripción.'
        )

        return jsonify({
            'success': False,
            'message': (
                'No fue posible confirmar el pago. '
                'No realices otro cobro todavía.'
            )
        }), 503


# ==========================================================
# CONSULTAR Y RECUPERAR ORDEN DE SUSCRIPCION
# ==========================================================

@app.route(
    '/api/suscripciones/estado/<order_id>',
    methods=['GET']
)
def estado_orden_suscripcion(order_id):

    id_usuario = session.get('id_usuario')

    if not id_usuario:

        return jsonify({'success': False}), 401

    if not order_id.isalnum() or len(order_id) > 100:

        return jsonify({'success': False}), 400

    try:

        registro = buscar_suscripcion_paypal(order_id)

        if (
            not registro
            or int(registro['id_usuario']) != int(id_usuario)
        ):

            return jsonify({'success': False}), 404

        resultado = conciliar_orden_suscripcion(order_id)

        registro = buscar_suscripcion_paypal(order_id)

        return jsonify({
            'success': True,
            'estado': resultado['estado'],
            'estado_pago': registro['estado_pago']
        })

    except Exception:

        app.logger.exception(
            'Error consultando suscripción.'
        )

        return jsonify({'success': False}), 503


# ==========================================================
# CONCILIACION ADMINISTRATIVA DE SUSCRIPCIONES
# ==========================================================

@app.cli.command('conciliar-suscripciones')
def conciliar_suscripciones_cli():

    conexion = get_db_connection()
    cursor = conexion.cursor(dictionary=True)

    try:

        cursor.execute("""
            SELECT paypal_order_id
            FROM suscripciones
            WHERE estado_pago IN ('pendiente', 'pagado')
            ORDER BY fecha_registro ASC
        """)

        registros = cursor.fetchall()

    finally:

        cursor.close()
        conexion.close()

    procesadas = 0
    errores = 0

    for registro in registros:

        order_id = registro['paypal_order_id']

        try:

            resultado = conciliar_orden_suscripcion(order_id)

            print(order_id, resultado['estado'])

            procesadas += 1

        except Exception:

            errores += 1

            app.logger.exception(
                'Error conciliando suscripción: %s',
                order_id
            )

    print(
        f'Suscripciones consultadas: {procesadas}. '
        f'Errores: {errores}.'
    )


# ==========================================================
# KOVA - SEGURIDAD Y AUTENTICACIÓN ADMINISTRATIVA
# ==========================================================

def administrador_requerido(funcion):

    @wraps(funcion)
    def verificar_administrador(*args, **kwargs):

        id_admin = session.get('admin_id')

        if not id_admin:
            return redirect('/login')

        conn = None
        cursor = None

        try:
            conn = get_db_connection()
            cursor = conn.cursor(dictionary=True)

            cursor.execute("""
                SELECT id_administrador,
                       nombre_completo,
                       rol,
                       activo
                FROM administradores
                WHERE id_administrador = %s
            """, (id_admin,))

            administrador = cursor.fetchone()

            if (
                not administrador
                or administrador['activo'] != 1
                or administrador['rol'] not in (
                    'administrador',
                    'superadministrador'
                )
            ):
                session.pop('admin_id', None)
                session.pop('admin_nombre', None)
                session.pop('admin_rol', None)
                session.pop('admin_csrf', None)

                return redirect('/login')

            session['admin_nombre'] = (
                administrador['nombre_completo']
            )

            session['admin_rol'] = administrador['rol']

        except Exception:
            app.logger.exception(
                "Error al verificar sesión administrativa"
            )

            return "Servicio temporalmente no disponible", 503

        finally:
            if cursor is not None:
                cursor.close()

            if conn is not None:
                conn.close()

        return funcion(*args, **kwargs)

    return verificar_administrador


# ==========================================================
# KOVA - INICIO DE SESIÓN ADMINISTRATIVO
# ==========================================================

@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():

    if request.method == 'GET':
        return redirect('/login')

    data = request.get_json(silent=True) or {}

    if not isinstance(data, dict):
        return jsonify({
            'success': False,
            'message': 'Solicitud incorrecta.'
        }), 400

    return autenticar_administrador(
        data.get('correo', ''),
        data.get('contrasena', ''),
        data.get('csrf_token', '')
    )


# ==========================================================
# KOVA - VALIDACION CENTRALIZADA DE ADMINISTRADORES
# ==========================================================

def autenticar_administrador(correo, contrasena, token):

    token_sesion = session.get('admin_csrf', '')

    if (
        not isinstance(token, str)
        or not token_sesion
        or not compare_digest(token, token_sesion)
    ):
        return jsonify({
            'success': False,
            'message': 'Solicitud no autorizada.'
        }), 403

    if (
        not isinstance(correo, str)
        or not isinstance(contrasena, str)
    ):
        return jsonify({
            'success': False,
            'message': 'Credenciales incorrectas.'
        }), 400

    correo = correo.strip().lower()

    if (
        not correo
        or not contrasena
        or len(correo) > 150
        or len(contrasena) > 256
    ):
        return jsonify({
            'success': False,
            'message': 'Ingresa credenciales válidas.'
        }), 400

    conn = None
    cursor = None

    try:

        conn = get_db_connection()
        conn.start_transaction()

        cursor = conn.cursor(dictionary=True)

        cursor.execute("""
            SELECT *,
                   (
                       bloqueado_hasta IS NOT NULL
                       AND bloqueado_hasta > NOW()
                   ) AS bloqueo_vigente
            FROM administradores
            WHERE correo_electronico = %s
            LIMIT 1
            FOR UPDATE
        """, (correo,))

        administrador = cursor.fetchone()
                # DIAGNOSTICO TEMPORAL KOVA
        print("\n========== DIAGNOSTICO ADMIN KOVA ==========")
        print("Host MySQL:", DB_CONFIG["host"])
        print("Puerto MySQL:", DB_CONFIG["port"])
        print("Base de datos:", DB_CONFIG["database"])
        print("Cuenta encontrada:", administrador is not None)

        if administrador:
            print("ID:", administrador["id_administrador"])
            print("Rol:", administrador["rol"])
            print("Activo:", administrador["activo"])
            print("Intentos fallidos:", administrador["intentos_fallidos"])
            print("Bloqueado hasta:", administrador["bloqueado_hasta"])
            print("Bloqueo vigente:", administrador["bloqueo_vigente"])
            print(
                "Contraseña coincide:",
                check_password_hash(
                    administrador["contrasena"],
                    contrasena
                )
            )

        print("============================================\n")

        mensaje_error = (
            'Correo o contraseña incorrectos.'
        )

        if (
            not administrador
            or administrador['activo'] != 1
            or administrador['rol'] not in (
                'administrador',
                'superadministrador'
            )
        ):

            conn.rollback()

            return jsonify({
                'success': False,
                'message': mensaje_error
            }), 401

        if administrador['bloqueo_vigente']:

            conn.rollback()

            return jsonify({
                'success': False,
                'message': mensaje_error
            }), 401

        if not check_password_hash(
            administrador['contrasena'],
            contrasena
        ):

            intentos = administrador['intentos_fallidos']

            if administrador['bloqueado_hasta'] is not None:
                intentos = 0

            intentos += 1

            if intentos >= 5:

                cursor.execute("""
                    UPDATE administradores
                    SET intentos_fallidos = %s,
                        bloqueado_hasta =
                            DATE_ADD(NOW(), INTERVAL 15 MINUTE)
                    WHERE id_administrador = %s
                """, (
                    intentos,
                    administrador['id_administrador']
                ))

            else:

                cursor.execute("""
                    UPDATE administradores
                    SET intentos_fallidos = %s,
                        bloqueado_hasta = NULL
                    WHERE id_administrador = %s
                """, (
                    intentos,
                    administrador['id_administrador']
                ))

            conn.commit()

            return jsonify({
                'success': False,
                'message': mensaje_error
            }), 401

        cursor.execute("""
            UPDATE administradores
            SET intentos_fallidos = 0,
                bloqueado_hasta = NULL,
                ultimo_acceso = NOW()
            WHERE id_administrador = %s
        """, (
            administrador['id_administrador'],
        ))

        conn.commit()

        # Eliminar cualquier sesión anterior.
        session.clear()

        # Crear sesión exclusivamente administrativa.
        session['admin_id'] = (
            administrador['id_administrador']
        )

        session['admin_nombre'] = (
            administrador['nombre_completo']
        )

        session['admin_rol'] = administrador['rol']

        session['admin_csrf'] = secrets.token_hex(32)

        session.permanent = False

        return jsonify({
            'success': True,
            'status': 'success',
            'message': 'Acceso administrativo autorizado.',
            'tipo_usuario': 'administrador',
            'rol': administrador['rol'],
            'redirect': '/admin'
        }), 200

    except Exception:

        if conn is not None:
            conn.rollback()

        app.logger.exception(
            'Error de autenticación administrativa.'
        )

        return jsonify({
            'success': False,
            'message': 'Servicio temporalmente no disponible.'
        }), 503

    finally:

        if cursor is not None:
            cursor.close()

        if conn is not None:
            conn.close()

# ==========================================================
# KOVA - PANEL ADMINISTRATIVO
# ==========================================================

@app.route('/admin')
@administrador_requerido
def admin_dashboard():

    return render_template(
        'admin_dashboard.html',
        administrador={
            'id': session.get('admin_id'),
            'nombre': session.get('admin_nombre'),
            'rol': session.get('admin_rol')
        },
        csrf_token=session.get('admin_csrf')
    )

# ==========================================================
# KOVA - ESTADISTICAS DEL PANEL ADMINISTRATIVO
# ==========================================================

@app.route('/api/admin/estadisticas', methods=['GET'])
@administrador_requerido
def admin_estadisticas():

    conn = None
    cursor = None

    try:

        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        consultas = {

            'usuarios': """
                SELECT COUNT(*) AS cantidad
                FROM usuarios
            """,

            'usuarios_activos': """
                SELECT COUNT(*) AS cantidad
                FROM usuarios
                WHERE estado_cuenta = 'activo'
            """,

            'mascotas': """
                SELECT COUNT(*) AS cantidad
                FROM registro_mascota
            """,

            'vendedores': """
                SELECT COUNT(*) AS cantidad
                FROM usuarios
                WHERE tipo_usuario = 'Vendedor de Productos'
            """,

            'prestadores': """
                SELECT COUNT(*) AS cantidad
                FROM usuarios
                WHERE tipo_usuario = 'Prestador de servicios'
            """,

            'productos': """
                SELECT COUNT(*) AS cantidad
                FROM productos_vendedor
            """,

            'servicios': """
                SELECT COUNT(*) AS cantidad
                FROM servicios
            """,

            'pedidos': """
                SELECT COUNT(*) AS cantidad
                FROM pedidos
            """,

            'pedidos_pagados': """
                SELECT COUNT(*) AS cantidad
                FROM pedidos
                WHERE estado_pago = 'pagado'
                  AND metodo_pago <> 'prueba'
            """,

            'suscripciones': """
                SELECT COUNT(*) AS cantidad
                FROM suscripciones
            """,

            'suscripciones_activas': """
                SELECT COUNT(*) AS cantidad
                FROM suscripciones
                WHERE estado_pago = 'pagado'
                  AND fecha_inicio <= UTC_TIMESTAMP()
                  AND fecha_vencimiento > UTC_TIMESTAMP()
            """,

            'administradores': """
                SELECT COUNT(*) AS cantidad
                FROM administradores
                WHERE activo = 1
            """

        }

        estadisticas = {}

        for indicador, consulta in consultas.items():

            cursor.execute(consulta)

            resultado = cursor.fetchone()

            estadisticas[indicador] = int(
                resultado['cantidad'] or 0
            )

        # INGRESOS POR PRODUCTOS

        cursor.execute("""
            SELECT COALESCE(SUM(total), 0) AS ingresos
            FROM pedidos
            WHERE estado_pago = 'pagado'
              AND metodo_pago <> 'prueba'
              AND moneda = 'MXN'
        """)

        ingresos_productos = (
            cursor.fetchone()['ingresos'] or 0
        )

        # INGRESOS POR SUSCRIPCIONES

        cursor.execute("""
            SELECT COALESCE(SUM(importe), 0) AS ingresos
            FROM suscripciones
            WHERE estado_pago = 'pagado'
              AND moneda = 'MXN'
        """)

        ingresos_suscripciones = (
            cursor.fetchone()['ingresos'] or 0
        )

        estadisticas['ingresos_productos'] = float(
            ingresos_productos
        )

        estadisticas['ingresos_suscripciones'] = float(
            ingresos_suscripciones
        )

        estadisticas['ingresos_totales'] = float(
            ingresos_productos + ingresos_suscripciones
        )

        respuesta = jsonify({
            'success': True,
            'estadisticas': estadisticas,
            'sistema': {
                'base_datos': True
            }
        })

        respuesta.headers['Cache-Control'] = 'no-store'

        return respuesta, 200

    except Exception:

        app.logger.exception(
            'Error al consultar estadísticas administrativas.'
        )

        return jsonify({
            'success': False,
            'message': 'No fue posible consultar las estadísticas.'
        }), 503

    finally:

        if cursor is not None:
            cursor.close()

        if conn is not None:
            conn.close()

# ==========================================================
# KOVA - CIERRE DE SESIÓN ADMINISTRATIVO
# ==========================================================

@app.route('/admin/logout', methods=['POST'])
@administrador_requerido
def admin_logout():

    token = request.form.get('csrf_token', '')
    token_sesion = session.get('admin_csrf', '')

    if (
        not token_sesion
        or not compare_digest(token, token_sesion)
    ):
        return "Solicitud no autorizada", 403

    session.clear()

    return redirect('/login')

# ==========================================================
# KOVA - ADMINISTRACION DE USUARIOS
# ==========================================================

@app.route('/api/admin/usuarios', methods=['GET'])
@administrador_requerido
def admin_listar_usuarios():

    conn = None
    cursor = None

    try:

        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        cursor.execute("""
            SELECT
                id_usuario,
                nombre_completo,
                correo_electronico,
                telefono,
                tipo_usuario,
                rol_sistema,
                estado_cuenta,
                fecha_registro
            FROM usuarios
            ORDER BY id_usuario DESC
        """)

        usuarios = cursor.fetchall()

        for usuario in usuarios:

            if usuario.get('fecha_registro'):
                usuario['fecha_registro'] = (
                    usuario['fecha_registro'].isoformat()
                )

        return jsonify({
            'success': True,
            'total': len(usuarios),
            'usuarios': usuarios
        }), 200

    except Exception:

        app.logger.exception(
            'Error al consultar usuarios desde el administrador.'
        )

        return jsonify({
            'success': False,
            'message': 'No fue posible consultar los usuarios.'
        }), 500

    finally:

        if cursor is not None:
            cursor.close()

        if conn is not None:
            conn.close()



# ============================================================
# KOVA - CONFIGURACIÓN DE MÓDULOS ADMINISTRATIVOS
# ============================================================

ADMIN_MODULOS = {

    # USUARIOS

    'usuarios': (
        'usuarios',
        'id_usuario',
        'nombre_completo correo_electronico telefono tipo_usuario estado_cuenta fecha_registro',
        'nombre_completo telefono'
    ),

    # VENDEDORES

    'vendedores': (
        'usuarios',
        'id_usuario',
        'nombre_completo correo_electronico telefono tipo_usuario estado_cuenta',
        'nombre_completo telefono'
    ),

    # PRESTADORES DE SERVICIOS

    'prestadores': (
        'usuarios',
        'id_usuario',
        'nombre_completo correo_electronico telefono tipo_usuario estado_cuenta',
        'nombre_completo telefono'
    ),

    # MASCOTAS

    'mascotas': (
        'registro_mascota',
        'id_mascota',
        'id_usuario nombre_mascota raza sexo color peso_kg fecha_nacimiento estado_registro imagen',
        'nombre_mascota raza color'
    ),

    # PRODUCTOS

    'productos': (
        'productos_vendedor',
        'id_producto',
        'id_vendedor nombre_producto descripcion precio cantidad fecha_registro estado_publicacion imagen_1',
        'nombre_producto descripcion'
    ),

    # SERVICIOS

    'servicios': (
        'servicios',
        'id_servicio',
        'id_usuario tipo_servicio nombre_prestador descripcion precio dias_servicio estado_publicacion',
        'tipo_servicio descripcion dias_servicio'
    ),

    # PEDIDOS

    'pedidos': (
        'pedidos',
        'id_pedido',
        'id_usuario total moneda estado_pago estado_pedido fecha_compra',
        ''
    ),

    # SUSCRIPCIONES

    'suscripciones': (
        'suscripciones',
        'id_suscripcion',
        'id_usuario plan importe moneda estado_pago fecha_inicio fecha_vencimiento',
        ''
    ),

    # ADMINISTRADORES

    'administradores': (
        'administradores',
        'id_administrador',
        'nombre_completo correo_electronico rol activo ultimo_acceso',
        ''
    ),

    # SEGURIDAD Y ACTIVIDAD

    'seguridad': (
        'administradores',
        'id_administrador',
        'nombre_completo rol activo intentos_fallidos bloqueado_hasta ultimo_acceso',
        ''
    ),

    # CONFIGURACIÓN

    'configuracion': (
        'kova_admin_config',
        'clave',
        'valor',
        'valor'
    ),

    # GALERÍA DE EFECTOS

    'galeria': (
        'galeria_ia',
        'id_galeria',
        'id_mascota tipo_archivo titulo_efecto fecha_creacion',
        ''
    ),

    # TRANSACCIONES PAYPAL

    'paypal': (
        'paypal_ordenes',
        'id_orden',
        'id_usuario paypal_order_id paypal_capture_id total moneda modo estado fecha_creacion',
        ''
    ),

    # AUDITORÍA

    'auditoria': (
        'kova_admin_auditoria',
        'id',
        'id_administrador modulo registro fecha',
        ''
    )

}

@app.after_request
def admin_no_cache(response):
    if request.path.startswith('/api/admin/') or request.path == '/admin':
        response.headers['Cache-Control'] = 'no-store'
    return response

@app.route('/api/admin/modulos/<modulo>', methods=['GET','PATCH'])
@administrador_requerido
def admin_modulos_integrales(modulo):
    if modulo not in ADMIN_MODULOS:
        return jsonify(success=False,message='Módulo desconocido'),404
    if modulo in ('administradores','seguridad','configuracion','auditoria') and session.get('admin_rol') != 'superadministrador':
        return jsonify(success=False,message='Permiso insuficiente'),403
    tabla, pk, campos, editables = ADMIN_MODULOS[modulo]
    columnas = [pk]+campos.split()
    filtro = {'vendedores':'Vendedor de Productos','prestadores':'Prestador de servicios'}.get(modulo)
    where = ' WHERE tipo_usuario = %s' if filtro else ''
    params = [filtro] if filtro else []
    conn = cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        if request.method == 'GET':
            cursor.execute(f'SELECT {", ".join(columnas)} FROM {tabla}{where} ORDER BY {pk} DESC',params)
            return jsonify(success=True, rows=cursor.fetchall(), columns=columnas, pk=pk, editable=editables.split())
        token = request.headers.get('X-CSRF-Token','')
        if not session.get('admin_csrf') or not compare_digest(token,session['admin_csrf']) or not origen_autorizado_kova():
            return jsonify(success=False,message='Solicitud no autorizada'),403
        data = request.get_json(silent=True)
        if not isinstance(data,dict) or not isinstance(data.get('changes'),dict):
            return jsonify(success=False,message='Datos inválidos'),400
        changes = data['changes']
        if not changes or not set(changes)<=set(editables.split()):
            return jsonify(success=False,message='Campos no autorizados'),400
        limits={'nombre_completo':150,'telefono':20,'nombre_mascota':100,'raza':100,'color':50,'nombre_producto':150,'descripcion':10000,'tipo_servicio':100,'dias_servicio':100,'valor':500,'estado_cuenta':20}
        for key,value in changes.items():
            if not isinstance(value,str) or len(value)>limits[key] or (key=='estado_cuenta' and value not in ('activo','suspendido')):
                return jsonify(success=False,message='Valor inválido'),400
        ident=data.get('id')
        if pk!='clave' and (type(ident) is not int or ident<=0):
            return jsonify(success=False,message='Identificador inválido'),400
        if pk=='clave' and ident not in ('nombre_panel','aviso_administrativo'):
            return jsonify(success=False,message='Ajuste inválido'),400
        condition = f'{pk} = %s'+(' AND tipo_usuario = %s' if filtro else '')
        cursor.execute(f'SELECT {pk} FROM {tabla} WHERE {condition} FOR UPDATE',[ident]+params)
        if not cursor.fetchone():
            return jsonify(success=False,message='Registro no encontrado'),404
        cursor.execute(f'UPDATE {tabla} SET '+', '.join(k+' = %s' for k in changes)+f' WHERE {condition}',list(changes.values())+[ident]+params)
        cursor.execute('INSERT INTO kova_admin_auditoria (id_administrador,modulo,registro) VALUES (%s,%s,%s)',(session['admin_id'],modulo,str(ident)))
        conn.commit()
        return jsonify(success=True)
    except Exception:
        if conn: conn.rollback()
        app.logger.exception('Error en módulo administrativo')
        return jsonify(success=False,message='No fue posible completar la operación'),500
    finally:
        if cursor: cursor.close()
        if conn: conn.close()

# ============================================================
# KOVA - CONTROL DE ACCIONES ADMINISTRATIVAS
# ============================================================

ADMIN_CONTROL_ESTADOS = {

    'usuarios': {
        'tabla': 'usuarios',
        'pk': 'id_usuario',
        'estado': 'estado_cuenta',
        'motivo': 'motivo_estado',
        'admin': 'id_admin_estado',
        'acciones': {
            'suspender': 'suspendido',
            'bloquear': 'bloqueado',
            'reactivar': 'activo',
            'eliminar': 'eliminado'
        }
    },

    
    'mascotas': {
        'tabla': 'registro_mascota',
        'pk': 'id_mascota',
        'estado': 'estado_registro',
        'motivo': 'motivo_baja',
        'admin': 'id_admin_baja',
        'acciones': {
            'reactivar': 'activo',
            'suspender': 'suspendido',
            'bloquear': 'bloqueado',
            'eliminar': 'eliminado'
        }
    },


    'productos': {
        'tabla': 'productos_vendedor',
        'pk': 'id_producto',
        'estado': 'estado_publicacion',
        'motivo': 'motivo_baja',
        'admin': 'id_admin_baja',
        'acciones': {
            'despublicar': 'despublicado',
            'reactivar': 'activo',
            'eliminar': 'eliminado'
        }
    },

    'servicios': {
        'tabla': 'servicios',
        'pk': 'id_servicio',
        'estado': 'estado_publicacion',
        'motivo': 'motivo_baja',
        'admin': 'id_admin_baja',
        'acciones': {
            'despublicar': 'despublicado',
            'reactivar': 'activo',
            'eliminar': 'eliminado'
        }
    }

}


# ============================================================
# KOVA - EJECUTAR ACCIONES ADMINISTRATIVAS
# ============================================================

@app.route(
    '/api/admin/acciones/<modulo>/<int:id_registro>',
    methods=['POST']
)
@administrador_requerido
def admin_ejecutar_accion(modulo, id_registro):

    # Validar protección CSRF.

    token = request.headers.get('X-CSRF-Token', '')
    token_sesion = session.get('admin_csrf', '')

    if (
        not token_sesion
        or not compare_digest(token, token_sesion)
        or not origen_autorizado_kova()
    ):
        return jsonify({
            'success': False,
            'message': 'Solicitud no autorizada.'
        }), 403

    # Validar identificador.

    if id_registro <= 0:
        return jsonify({
            'success': False,
            'message': 'Identificador no válido.'
        }), 400

    # Identificar vendedores y prestadores.

    tipo_requerido = {
        'vendedores': 'Vendedor de Productos',
        'prestadores': 'Prestador de servicios'
    }.get(modulo)

    modulo_original = modulo

    if modulo in ('vendedores', 'prestadores'):
        modulo = 'usuarios'

    configuracion = ADMIN_CONTROL_ESTADOS.get(modulo)

    if not configuracion:
        return jsonify({
            'success': False,
            'message': 'Módulo no autorizado.'
        }), 404

    datos = request.get_json(silent=True)

    if not isinstance(datos, dict):
        return jsonify({
            'success': False,
            'message': 'Datos no válidos.'
        }), 400

    accion = datos.get('accion', '')
    motivo = datos.get('motivo', '')

    if (
        not isinstance(accion, str)
        or not isinstance(motivo, str)
    ):
        return jsonify({
            'success': False,
            'message': 'Datos no válidos.'
        }), 400

    accion = accion.strip().lower()
    motivo = motivo.strip()

    nuevo_estado = configuracion['acciones'].get(accion)

    if not nuevo_estado:
        return jsonify({
            'success': False,
            'message': 'Acción no permitida.'
        }), 400

    # Todas las acciones deben estar justificadas.

    if len(motivo) < 5 or len(motivo) > 500:
        return jsonify({
            'success': False,
            'message': (
                'Escribe un motivo de entre '
                '5 y 500 caracteres.'
            )
        }), 400

    tabla = configuracion['tabla']
    pk = configuracion['pk']
    campo_estado = configuracion['estado']
    campo_motivo = configuracion['motivo']
    campo_admin = configuracion['admin']

    id_admin = session['admin_id']

    conn = None
    cursor = None

    try:

        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        conn.start_transaction()

        condicion = f'{pk} = %s'
        parametros = [id_registro]

        if tipo_requerido:
            condicion += ' AND tipo_usuario = %s'
            parametros.append(tipo_requerido)

        # Bloquear temporalmente el registro
        # durante la transacción.

        cursor.execute(
            f"""
            SELECT {pk}, {campo_estado}
            FROM {tabla}
            WHERE {condicion}
            FOR UPDATE
            """,
            parametros
        )

        registro = cursor.fetchone()

        if not registro:

            conn.rollback()

            return jsonify({
                'success': False,
                'message': 'Registro no encontrado.'
            }), 404

        estado_anterior = registro[campo_estado]

        if estado_anterior == nuevo_estado:

            conn.rollback()

            return jsonify({
                'success': False,
                'message': (
                    'El registro ya tiene ese estado.'
                )
            }), 409

        # Una baja lógica solamente podrá
        # revertirse mediante un superadministrador.

        if (
            estado_anterior == 'eliminado'
            and (
                accion != 'reactivar'
                or session.get('admin_rol')
                != 'superadministrador'
            )
        ):

            conn.rollback()

            return jsonify({
                'success': False,
                'message': (
                    'El registro fue eliminado. '
                    'Solo un superadministrador '
                    'puede restaurarlo.'
                )
            }), 403

        campos = [
            f'{campo_estado} = %s',
            f'{campo_motivo} = %s',
            f'{campo_admin} = %s'
        ]

        valores = [
            nuevo_estado,
            motivo,
            id_admin
        ]

        if modulo == 'usuarios':
            campos.append(
                'fecha_cambio_estado = NOW()'
            )

        if nuevo_estado == 'eliminado':

            campos.append(
                'fecha_eliminacion = NOW()'
            )

        elif nuevo_estado == 'activo':

            campos.append(
                'fecha_eliminacion = NULL'
            )

        # Actualizar el registro.

        cursor.execute(
            f"""
            UPDATE {tabla}
            SET {', '.join(campos)}
            WHERE {condicion}
            """,
            valores + parametros
        )

        # Registrar el historial administrativo.

        cursor.execute("""
            INSERT INTO kova_admin_acciones (
                id_administrador,
                modulo,
                id_registro,
                accion,
                estado_anterior,
                estado_nuevo,
                motivo
            )
            VALUES (
                %s, %s, %s, %s, %s, %s, %s
            )
        """, (
            id_admin,
            modulo,
            id_registro,
            accion,
            estado_anterior,
            nuevo_estado,
            motivo
        ))

        # Registrar la auditoría general.

        cursor.execute("""
            INSERT INTO kova_admin_auditoria (
                id_administrador,
                modulo,
                registro
            )
            VALUES (%s, %s, %s)
        """, (
            id_admin,
            modulo_original,
            str(id_registro)
        ))

        conn.commit()

        mensajes = {
            'suspender': 'Cuenta suspendida correctamente.',
            'bloquear': 'Cuenta bloqueada correctamente.',
            'reactivar': 'Registro reactivado correctamente.',
            'despublicar': 'Publicación retirada correctamente.',
            'eliminar': 'Registro dado de baja correctamente.'
        }

        return jsonify({
            'success': True,
            'message': mensajes[accion],
            'id_registro': id_registro,
            'estado_anterior': estado_anterior,
            'estado_nuevo': nuevo_estado
        }), 200

    except Exception:

        if conn:
            conn.rollback()

        app.logger.exception(
            'Error al ejecutar acción administrativa.'
        )

        return jsonify({
            'success': False,
            'message': (
                'No fue posible completar '
                'la acción administrativa.'
            )
        }), 500

    finally:

        if cursor is not None:
            cursor.close()

        if conn is not None:
            conn.close()


# ============================================================
# KOVA - HISTORIAL DE ACCIONES ADMINISTRATIVAS
# ============================================================

@app.route(
    '/api/admin/historial-acciones',
    methods=['GET']
)
@administrador_requerido
def admin_historial_acciones():

    if session.get('admin_rol') != 'superadministrador':

        return jsonify({
            'success': False,
            'message': 'Permisos insuficientes.'
        }), 403

    conn = None
    cursor = None

    try:

        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        cursor.execute("""
            SELECT
                a.id_accion,
                a.id_administrador,
                ad.nombre_completo AS administrador,
                a.modulo,
                a.id_registro,
                a.accion,
                a.estado_anterior,
                a.estado_nuevo,
                a.motivo,
                a.fecha_accion
            FROM kova_admin_acciones AS a

            LEFT JOIN administradores AS ad
                ON a.id_administrador =
                   ad.id_administrador

            ORDER BY a.id_accion DESC
            LIMIT 500
        """)

        acciones = cursor.fetchall()

        for accion in acciones:

            if accion.get('fecha_accion'):

                accion['fecha_accion'] = (
                    accion['fecha_accion'].isoformat()
                )

        return jsonify({
            'success': True,
            'total': len(acciones),
            'acciones': acciones
        }), 200

    except Exception:

        app.logger.exception(
            'Error al consultar historial administrativo.'
        )

        return jsonify({
            'success': False,
            'message': (
                'No fue posible consultar el historial.'
            )
        }), 500

    finally:

        if cursor is not None:
            cursor.close()

        if conn is not None:
            conn.close()


# ============================================================
# KOVA - CONSULTAR ESTADO ACTUAL DE LA CUENTA
# ============================================================

@app.route('/api/cuenta/estado', methods=['GET'])
def consultar_estado_cuenta():

    id_usuario = session.get('id_usuario')

    if not id_usuario:

        return jsonify({
            'success': False,
            'codigo': 'SESION_REQUERIDA',
            'message': 'Debes iniciar sesión.'
        }), 401

    conn = None
    cursor = None

    try:

        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        cursor.execute("""
            SELECT
                id_usuario,
                tipo_usuario,
                estado_cuenta,
                motivo_estado,
                fecha_cambio_estado
            FROM usuarios
            WHERE id_usuario = %s
        """, (id_usuario,))

        usuario = cursor.fetchone()

        if not usuario:

            session.clear()

            return jsonify({
                'success': False,
                'codigo': 'CUENTA_NO_DISPONIBLE',
                'message': 'La cuenta no está disponible.'
            }), 403

        estado = str(
            usuario.get('estado_cuenta') or ''
        ).strip().lower()

        if estado not in ('activo', 'suspendido'):

            session.clear()

            return jsonify({
                'success': False,
                'codigo': 'ACCESO_RESTRINGIDO',
                'estado_cuenta': estado,
                'message': (
                    'El acceso a tu cuenta ha sido '
                    'restringido por KOVA.'
                )
            }), 403

        session['estado_cuenta'] = estado

        mensajes = {

            'activo': (
                'Tu cuenta está activa.'
            ),

            'suspendido': (
                'Tu cuenta ha sido suspendida. '
                'No podrás realizar operaciones '
                'hasta que sea reactivada.'
            )

        }

        fecha = usuario.get('fecha_cambio_estado')

        respuesta = jsonify({
            'success': True,
            'estado_cuenta': estado,
            'tipo_usuario': usuario['tipo_usuario'],
            'motivo': (
                usuario.get('motivo_estado')
                if estado == 'suspendido'
                else None
            ),
            'fecha_cambio_estado': (
                fecha.isoformat() if fecha else None
            ),
            'operaciones_permitidas': estado == 'activo',
            'message': mensajes[estado]
        })

        respuesta.headers['Cache-Control'] = 'no-store'

        return respuesta, 200

    except Exception:

        app.logger.exception(
            'Error al consultar estado de cuenta.'
        )

        return jsonify({
            'success': False,
            'message': (
                'No fue posible verificar '
                'el estado de tu cuenta.'
            )
        }), 503

    finally:

        if cursor is not None:
            cursor.close()

        if conn is not None:
            conn.close()

# ============================================================
# KOVA - PROTECCION GLOBAL DE CUENTAS
# ============================================================

# Rutas que pueden utilizarse sin una sesión de usuario.
# El webhook de PayPal conserva su propia validación.

KOVA_API_PUBLICAS = {
    '/api/assistant/chat',
    '/api/login',
    '/api/register',
    '/api/google_login',
    '/api/request-reset-code',
    '/api/verify-reset-code',
    '/api/productos',
    '/api/catalogo_servicios',
    '/api/paypal/webhook'
}


# ============================================================
# KOVA - VALIDAR ESTADO ANTES DE CADA SOLICITUD
# ============================================================

@app.before_request
def kova_proteger_cuentas():

    ruta = request.path
    metodo = request.method

    # Permitir solicitudes de verificación CORS.

    if metodo == 'OPTIONS':
        return None

    # No interferir con imágenes, CSS y JavaScript.

    if ruta.startswith('/static/'):
        return None

    # Los administradores tienen su propio sistema
    # de autenticación y permisos.

    if (
        ruta == '/admin'
        or ruta.startswith('/admin/')
        or ruta.startswith('/api/admin/')
    ):
        return None

    # No interferir con autenticación pública
    # ni notificaciones verificadas de PayPal.

    if ruta in KOVA_API_PUBLICAS:
        return None

    # Permitir consultar el estado y cerrar sesión.

    if ruta in (
        '/api/cuenta/estado',
        '/api/logout'
    ):
        return None

    id_usuario = session.get('id_usuario')

    es_api = (
        ruta.startswith('/api/')
        or ruta == '/actualizar_historial'
        or ruta.startswith('/obtener_historial/')
    )

    paginas_protegidas = {
        '/usuarios',
        '/vendedor',
        '/prestador',
        '/perfil',
        '/galeria',
        '/mapa'
    }

    # Impedir operaciones privadas sin autenticación.

    if not id_usuario:

        if es_api:

            return jsonify({
                'success': False,
                'status': 'error',
                'codigo': 'SESION_REQUERIDA',
                'message': 'Debes iniciar sesión.'
            }), 401

        if ruta in paginas_protegidas:
            return redirect('/login')

        return None

    conn = None
    cursor = None

    try:

        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        cursor.execute("""
            SELECT
                id_usuario,
                estado_cuenta,
                motivo_estado
            FROM usuarios
            WHERE id_usuario = %s
        """, (id_usuario,))

        usuario = cursor.fetchone()

        estado = (
            str(
                usuario.get('estado_cuenta') or ''
            ).strip().lower()
            if usuario
            else 'no_disponible'
        )

        # ============================================
        # CUENTAS BLOQUEADAS O ELIMINADAS
        # ============================================

        if estado not in ('activo', 'suspendido'):

            session.clear()

            mensaje = (
                'El acceso a tu cuenta ha sido '
                'restringido por la administración '
                'de KOVA. Comunícate con soporte.'
            )

            if es_api:

                return jsonify({
                    'success': False,
                    'status': 'error',
                    'codigo': 'ACCESO_RESTRINGIDO',
                    'estado_cuenta': estado,
                    'message': mensaje
                }), 403

            return redirect(
                '/login?estado=acceso_restringido'
            )

        # Actualizar el estado de la sesión.

        session['estado_cuenta'] = estado

        # ============================================
        # CUENTAS SUSPENDIDAS
        # ============================================

        if estado == 'suspendido':

            # Permitir únicamente solicitudes
            # de consulta en esta primera validación.

            if metodo not in ('GET', 'HEAD'):

                return jsonify({
                    'success': False,
                    'status': 'error',
                    'codigo': 'CUENTA_SUSPENDIDA',
                    'estado_cuenta': 'suspendido',
                    'motivo': usuario.get('motivo_estado'),
                    'message': (
                        'Tu cuenta está suspendida. '
                        'No puedes realizar operaciones '
                        'hasta que sea reactivada.'
                    )
                }), 403

        return None

    except Exception:

        app.logger.exception(
            'Error al validar el estado de cuenta.'
        )

        return jsonify({
            'success': False,
            'status': 'error',
            'codigo': 'VALIDACION_NO_DISPONIBLE',
            'message': (
                'No fue posible verificar el estado '
                'de tu cuenta. Intenta nuevamente.'
            )
        }), 503

    finally:

        if cursor is not None:
            cursor.close()

        if conn is not None:
            conn.close()


# ============================================================
# KOVA - PROTECCION GLOBAL DE MASCOTAS
# ============================================================

@app.before_request
def kova_proteger_mascotas():

    if request.method == 'OPTIONS':
        return None

    endpoint = request.endpoint

    rutas_mascotas = {
        'editar_mascota',
        'eliminar_mascota_perfil',
        'subir_y_procesar_ia',
        'obtener_galeria_mascota',
        'actualizar_foto_perfil_ia',
        'actualizar_historial',
        'obtener_historial',
        'descargar_expediente_pdf'
    }

    rutas_usuario = {
        'listar_mascotas',
        'registrar_mascota'
    }

    if endpoint not in rutas_mascotas | rutas_usuario:
        return None

    id_usuario = session.get('id_usuario')

    if not id_usuario:
        return jsonify({
            'success': False,
            'status': 'error',
            'codigo': 'SESION_REQUERIDA',
            'message': 'Debes iniciar sesión.'
        }), 401

    es_consulta = request.method in ('GET', 'HEAD')

    if not es_consulta and not origen_autorizado_kova():
        return jsonify({
            'success': False,
            'status': 'error',
            'message': 'Origen no autorizado.'
        }), 403

    argumentos = request.view_args or {}

    datos = (
        request.get_json(silent=True)
        if request.is_json
        else request.form
    )

    datos = datos or {}

    if not hasattr(datos, 'get'):
        return jsonify({
            'success': False,
            'status': 'error',
            'message': 'Datos no válidos.'
        }), 400

    # ========================================================
    # VALIDAR PROPIETARIO EN CONSULTA Y REGISTRO
    # ========================================================

    if endpoint in rutas_usuario:

        usuario_solicitado = (
            argumentos.get('id_usuario')
            if endpoint == 'listar_mascotas'
            else datos.get('usuario_id')
        )

        if str(usuario_solicitado) != str(id_usuario):
            return jsonify({
                'success': False,
                'status': 'error',
                'codigo': 'PROPIETARIO_NO_AUTORIZADO',
                'message': (
                    'No tienes permiso para realizar '
                    'operaciones sobre otra cuenta.'
                )
            }), 403

        return None

    # ========================================================
    # IDENTIFICAR MASCOTA
    # ========================================================

    id_mascota = argumentos.get('id_mascota')

    if id_mascota is None:
        id_mascota = datos.get('id_mascota')

    try:
        id_mascota = int(str(id_mascota))

        if id_mascota <= 0:
            raise ValueError()

    except (ValueError, TypeError):

        return jsonify({
            'success': False,
            'status': 'error',
            'message': 'Identificador de mascota no válido.'
        }), 400

    conexion = None
    cursor = None

    try:

        conexion = get_db_connection()
        cursor = conexion.cursor(dictionary=True)

        cursor.execute("""
            SELECT
                id_mascota,
                id_usuario,
                nombre_mascota,
                estado_registro
            FROM registro_mascota
            WHERE id_mascota = %s
              AND id_usuario = %s
        """, (
            id_mascota,
            id_usuario
        ))

        mascota = cursor.fetchone()

        if not mascota:
            return jsonify({
                'success': False,
                'status': 'error',
                'codigo': 'MASCOTA_NO_DISPONIBLE',
                'message': 'Mascota no disponible.'
            }), 404

        estado = str(
            mascota.get('estado_registro') or ''
        ).strip().lower()

        # ====================================================
        # MASCOTAS BLOQUEADAS O ELIMINADAS
        # ====================================================

        if estado not in ('activo', 'suspendido'):

            return jsonify({
                'success': False,
                'status': 'error',
                'codigo': 'MASCOTA_RESTRINGIDA',
                'estado_registro': estado,
                'message': (
                    'Esta mascota tiene una restricción '
                    'administrativa. Contacta con el '
                    'equipo de soporte de KOVA.'
                )
            }), 403

        # ====================================================
        # MASCOTAS SUSPENDIDAS
        # ====================================================

        if estado == 'suspendido' and not es_consulta:

            return jsonify({
                'success': False,
                'status': 'error',
                'codigo': 'MASCOTA_RESTRINGIDA',
                'estado_registro': estado,
                'message': (
                    'Esta mascota se encuentra suspendida '
                    'temporalmente. Puedes consultar su '
                    'información, pero no modificarla '
                    'ni eliminarla.'
                )
            }), 403

        # ====================================================
        # VALIDAR IMAGEN DE GALERIA
        # ====================================================

        if endpoint == 'actualizar_foto_perfil_ia':

            nombre_archivo = datos.get('nombre_archivo')

            cursor.execute("""
                SELECT id_galeria
                FROM galeria_ia
                WHERE id_mascota = %s
                  AND nombre_archivo = %s
                LIMIT 1
            """, (
                id_mascota,
                nombre_archivo
            ))

            if not cursor.fetchone():

                return jsonify({
                    'success': False,
                    'status': 'error',
                    'message': (
                        'La imagen no pertenece '
                        'a esta mascota.'
                    )
                }), 403

        return None

    except Exception:

        app.logger.exception(
            'Error al validar permisos de mascota.'
        )

        return jsonify({
            'success': False,
            'status': 'error',
            'codigo': 'VALIDACION_NO_DISPONIBLE',
            'message': (
                'No fue posible verificar los permisos '
                'de esta mascota.'
            )
        }), 503

    finally:

        if cursor is not None:
            cursor.close()

        if conexion is not None:
            conexion.close()

# ============================================================
# KOVA - SEGURIDAD DE ALERTAS DE GEOCERCAS
# ============================================================

@app.route('/api/enviar_alerta_geocerca', methods=['POST'])
def enviar_alerta_geocerca():

    # Validar sesión del usuario
    id_usuario = session.get('id_usuario')

    if not id_usuario:
        return jsonify({
            'success': False,
            'codigo': 'SESION_REQUERIDA',
            'message': 'Debes iniciar sesión.'
        }), 401

    # Validar origen de la solicitud
    if not origen_autorizado_kova():
        return jsonify({
            'success': False,
            'codigo': 'ORIGEN_NO_AUTORIZADO',
            'message': 'Solicitud no autorizada.'
        }), 403

    # Obtener información de la solicitud
    datos = request.get_json(silent=True)

    if not isinstance(datos, dict):
        return jsonify({
            'success': False,
            'message': 'Solicitud inválida.'
        }), 400

    id_mascota = datos.get('id_mascota')

    if type(id_mascota) is not int or id_mascota <= 0:
        return jsonify({
            'success': False,
            'message': 'Identificador de mascota inválido.'
        }), 400

    conexion = None
    cursor = None

    try:

        conexion = get_db_connection()
        cursor = conexion.cursor(dictionary=True)

        # ====================================================
        # VALIDAR ESTADO DE LA CUENTA
        # ====================================================

        cursor.execute("""
            SELECT id_usuario, estado_cuenta
            FROM usuarios
            WHERE id_usuario = %s
            LIMIT 1
        """, (id_usuario,))

        usuario = cursor.fetchone()

        if not usuario or usuario['estado_cuenta'] != 'activo':

            return jsonify({
                'success': False,
                'codigo': 'CUENTA_RESTRINGIDA',
                'message': (
                    'Tu cuenta tiene una restricción '
                    'administrativa. Contacta con el '
                    'equipo de soporte de KOVA.'
                )
            }), 403

        # ====================================================
        # VALIDAR PROPIEDAD DE LA MASCOTA
        # ====================================================

        cursor.execute("""
            SELECT
                id_mascota,
                id_usuario,
                nombre_mascota,
                estado_registro
            FROM registro_mascota
            WHERE id_mascota = %s
              AND id_usuario = %s
            LIMIT 1
        """, (id_mascota, id_usuario))

        mascota = cursor.fetchone()

        if not mascota:

            return jsonify({
                'success': False,
                'codigo': 'MASCOTA_NO_DISPONIBLE',
                'message': 'Mascota no encontrada.'
            }), 404

        # ====================================================
        # VALIDAR ESTADO ADMINISTRATIVO
        # ====================================================

        if mascota['estado_registro'] != 'activo':

            return jsonify({
                'success': False,
                'codigo': 'MASCOTA_RESTRINGIDA',
                'message': (
                    'Esta mascota tiene una restricción '
                    'administrativa. No es posible '
                    'generar alertas manuales.'
                )
            }), 403

        # ====================================================
        # AUTORIZAR SIMULACION DE GEOCERCA
        # ====================================================

        return jsonify({
            'success': True,
            'status': 'success',
            'simulacion': True,
            'id_mascota': mascota['id_mascota'],
            'nombre_mascota': mascota['nombre_mascota'],
            'message': (
                'Simulación de geocerca autorizada '
                'correctamente.'
            )
        }), 200

    except Exception:

        app.logger.exception(
            'Error al validar alerta de geocerca.'
        )

        return jsonify({
            'success': False,
            'codigo': 'VALIDACION_NO_DISPONIBLE',
            'message': (
                'No fue posible verificar los permisos '
                'de la mascota.'
            )
        }), 503

    finally:

        if cursor is not None:
            cursor.close()

        if conexion is not None:
            conexion.close()



# ============================================================
# KOVA ASSISTANT - CHATBOT
# ============================================================

@app.route('/api/assistant/chat', methods=['POST'])
def kova_assistant_chat():

    datos = request.get_json(silent=True)

    if not isinstance(datos, dict):
        return jsonify({
            'success': False,
            'respuesta': 'Solicitud no válida.'
        }), 400

    mensaje = datos.get('mensaje', '')

    try:

        resultado = obtener_respuesta(mensaje)

        if not resultado.get('success'):
            return jsonify(resultado), 400

        return jsonify(resultado), 200

    except Exception:

        app.logger.exception(
            'Error en KOVA Assistant.'
        )

        return jsonify({
            'success': False,
            'respuesta': (
                'KOVA Assistant no está disponible '
                'temporalmente. Inténtalo más tarde.'
            )
        }), 500


# ============================================================
# INICIO DE LA APLICACION
# ============================================================

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=False)
