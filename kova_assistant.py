
import re
import unicodedata
from difflib import SequenceMatcher


# ============================================================
# KOVA ASSISTANT - NORMALIZACION DEL LENGUAJE
# ============================================================

def normalizar_texto(texto):
    texto = unicodedata.normalize("NFD", texto.lower())
    texto = "".join(
        c for c in texto
        if unicodedata.category(c) != "Mn"
    )
    texto = re.sub(r"[^a-z0-9\s]", " ", texto)
    return " ".join(texto.split())


# ============================================================
# BASE DE CONOCIMIENTO DE KOVA
# ============================================================

CONOCIMIENTO_KOVA = [

    {
        "intencion": "saludo",
        "preguntas": [
            "hola",
            "buenos dias",
            "buenas tardes",
            "buenas noches",
            "hey",
            "que tal"
        ],
        "respuesta": (
            "¡Hola! 🐾 Soy KOVA Assistant. "
            "Puedo ayudarte con tus mascotas, historial "
            "clínico, galería, catálogo, suscripciones "
            "y geocercas. ¿Qué deseas consultar?"
        )
    },

    {
        "intencion": "registrar_mascota",
        "preguntas": [
            "como registro una mascota",
            "registrar mascota",
            "agregar perro",
            "registrar chihuahua",
            "añadir mascota",
            "dar de alta un canino",
            "agregar integrante de mi familia"
        ],
        "respuesta": (
            "Para registrar una mascota:\n\n"
            "1. Inicia sesión en KOVA.\n"
            "2. Ingresa a Expediente 360°.\n"
            "3. Selecciona Registrar Mascota.\n"
            "4. Completa los datos solicitados.\n"
            "5. Guarda la información."
        ),
        "enlace": "/usuarios",
        "boton": "Ir a Expediente 360°"
    },

    {
        "intencion": "editar_mascota",
        "preguntas": [
            "editar mascota",
            "modificar datos de mi perro",
            "cambiar nombre de mi mascota",
            "actualizar informacion de mi mascota"
        ],
        "respuesta": (
            "Ingresa a Expediente 360°, selecciona "
            "la mascota correspondiente y utiliza "
            "la opción de edición para actualizar "
            "sus datos. Guarda los cambios al finalizar."
        ),
        "enlace": "/usuarios",
        "boton": "Editar mi mascota"
    },

    {
        "intencion": "eliminar_mascota",
        "preguntas": [
            "eliminar mascota",
            "como elimino una mascota",
            "borrar perro",
            "quitar mascota",
            "dar de baja mascota"
        ],
        "respuesta": (
            "Consulta las opciones disponibles para "
            "tu mascota desde tu perfil. Si no aparece "
            "la opción de eliminación, contacta con "
            "soporte de KOVA. Antes de eliminar un "
            "registro, conserva una copia de su "
            "información clínica."
        ),
        "enlace": "/perfil",
        "boton": "Ir a mi perfil"
    },

    {
        "intencion": "historial_clinico",
        "preguntas": [
            "historial clinico",
            "expediente medico",
            "expediente 360",
            "consultas veterinarias",
            "registrar vacunas",
            "actualizar historial clinico",
            "informacion medica de mi perro"
        ],
        "respuesta": (
            "En Expediente 360° puedes consultar "
            "la información clínica de tu mascota.\n\n"
            "Selecciona a tu mascota y utiliza "
            "Actualizar historial clínico para "
            "registrar nueva información."
        ),
        "enlace": "/usuarios",
        "boton": "Consultar expediente"
    },

    {
        "intencion": "descargar_pdf",
        "preguntas": [
            "descargar pdf",
            "generar pdf",
            "descargar historial clinico",
            "exportar expediente",
            "carnet digital",
            "imprimir historial medico",
            "descargar carnet"
        ],
        "respuesta": (
            "Ingresa a Expediente 360°, selecciona "
            "tu mascota y localiza la opción "
            "Exportar Carnet Digital Criptográfico."
        ),
        "enlace": "/usuarios",
        "boton": "Ir al expediente"
    },

    {
        "intencion": "galeria",
        "preguntas": [
            "galeria",
            "efectos de fotos",
            "editar fotos de mi mascota",
            "inteligencia artificial",
            "generar imagen",
            "crear fotos con ia"
        ],
        "respuesta": (
            "En la Galería de Efectos puedes "
            "personalizar fotografías de tu mascota "
            "y consultar tus creaciones guardadas."
        ),
        "enlace": "/galeria",
        "boton": "Abrir galería"
    },

    {
        "intencion": "mapa",
        "preguntas": [
            "mapa",
            "localizar mascota",
            "rastrear perro",
            "gps",
            "geocercas",
            "ubicacion de mi mascota",
            "alertas de geocerca"
        ],
        "respuesta": (
            "En Mapa y Geocercas puedes consultar "
            "las herramientas de localización de KOVA. "
            "El rastreo físico individual mediante GPS "
            "requiere un dispositivo compatible y "
            "su integración con la plataforma."
        ),
        "enlace": "/mapa",
        "boton": "Abrir mapa"
    },

    {
        "intencion": "catalogo",
        "preguntas": [
            "catalogo",
            "comprar productos",
            "comprar accesorios",
            "buscar productos",
            "servicios para mascotas",
            "buscar veterinario",
            "tienda"
        ],
        "respuesta": (
            "En el catálogo de KOVA puedes "
            "consultar los productos y servicios "
            "disponibles para tu mascota."
        ),
        "enlace": "/catalogo",
        "boton": "Explorar catálogo"
    },

    {
        "intencion": "pagos",
        "preguntas": [
            "paypal",
            "como pagar",
            "metodos de pago",
            "pagar producto",
            "problemas con mi pago",
            "realizar compra"
        ],
        "respuesta": (
            "Consulta las opciones de pago "
            "disponibles al realizar tu compra. "
            "KOVA cuenta con una integración de "
            "PayPal en desarrollo y validación. "
            "Nunca compartas contraseñas ni datos "
            "bancarios dentro del chat."
        ),
        "enlace": "/catalogo",
        "boton": "Ir al catálogo"
    },

    {
        "intencion": "suscripciones",
        "preguntas": [
            "suscripciones",
            "planes",
            "contratar plan",
            "cuanto cuesta la suscripcion",
            "membresia",
            "beneficios de los planes"
        ],
        "respuesta": (
            "En Suscripciones puedes consultar "
            "los planes disponibles, sus precios "
            "y beneficios publicados actualmente."
        ),
        "enlace": "/suscripciones",
        "boton": "Consultar planes"
    },

    {
        "intencion": "perfil",
        "preguntas": [
            "mi perfil",
            "editar perfil",
            "cambiar foto de perfil",
            "mis datos personales",
            "configurar cuenta"
        ],
        "respuesta": (
            "Desde tu perfil puedes consultar "
            "y actualizar la información de tu cuenta "
            "y acceder a las opciones disponibles "
            "según tu tipo de usuario."
        ),
        "enlace": "/perfil",
        "boton": "Abrir mi perfil"
    },

    {
        "intencion": "recuperar_contrasena",
        "preguntas": [
            "olvide mi contraseña",
            "recuperar contraseña",
            "no puedo iniciar sesion",
            "restablecer contraseña",
            "olvide mi clave"
        ],
        "respuesta": (
            "Ingresa a la pantalla de inicio de sesión "
            "y utiliza la opción de recuperación de "
            "contraseña. Sigue las instrucciones "
            "que aparecen en pantalla."
        ),
        "enlace": "/login",
        "boton": "Recuperar acceso"
    },

    {
        "intencion": "vendedor",
        "preguntas": [
            "vender productos",
            "registrar producto",
            "publicar producto",
            "soy vendedor"
        ],
        "respuesta": (
            "Si tienes una cuenta de vendedor, "
            "puedes gestionar tus productos desde "
            "el módulo correspondiente de KOVA."
        ),
        "enlace": "/vendedor",
        "boton": "Módulo de vendedores"
    },

    {
        "intencion": "prestador",
        "preguntas": [
            "ofrecer servicios",
            "registrar servicio",
            "publicar servicio",
            "soy prestador de servicios"
        ],
        "respuesta": (
            "Si tienes una cuenta de prestador "
            "de servicios, puedes gestionar tus "
            "publicaciones desde tu módulo."
        ),
        "enlace": "/prestador",
        "boton": "Módulo de servicios"
    },

    {
        "intencion": "agradecimiento",
        "preguntas": [
            "gracias",
            "muchas gracias",
            "perfecto gracias",
            "me ayudaste"
        ],
        "respuesta": (
            "¡Con mucho gusto! 🐾 "
            "Estoy aquí para ayudarte cuando "
            "lo necesites."
        )
    }
]


# ============================================================
# MOTOR DE PROCESAMIENTO DE LENGUAJE NATURAL
# ============================================================


# ============================================================
# KOVA ASSISTANT - RESPUESTAS DETALLADAS
# ============================================================

RESPUESTAS_DETALLADAS = {

    "registrar_mascota": (
        "Para registrar un nuevo integrante de tu familia:\n\n"
        "1. Inicia sesión como Titular de la mascota.\n"
        "2. Ingresa a Expediente 360°.\n"
        "3. Presiona el botón Registrar Mascota.\n"
        "4. Completa los datos solicitados de tu canino.\n"
        "5. Agrega su fotografía, si corresponde.\n"
        "6. Presiona Guardar Registro.\n\n"
        "Una vez guardado, podrás consultar su expediente "
        "y utilizar las funcionalidades disponibles en KOVA."
    ),

    "editar_mascota": (
        "Para modificar los datos de tu mascota:\n\n"
        "1. Ingresa a Expediente 360°.\n"
        "2. Selecciona la mascota que deseas modificar.\n"
        "3. Presiona el botón Editar Datos.\n"
        "4. Actualiza la información correspondiente.\n"
        "5. Guarda los cambios.\n\n"
        "Verifica que la información actualizada aparezca "
        "correctamente en el expediente."
    ),

    "eliminar_mascota": (
        "Para eliminar una mascota de tu cuenta:\n\n"
        "1. Ingresa a tu Perfil de usuario.\n"
        "2. Localiza el apartado de tus mascotas.\n"
        "3. Identifica la mascota que deseas eliminar.\n"
        "4. Presiona Eliminar mascota.\n"
        "5. Revisa el mensaje de confirmación.\n"
        "6. Presiona Sí, eliminar si estás seguro.\n\n"
        "IMPORTANTE: Antes de eliminarla, te recomendamos "
        "conservar una copia de su historial clínico."
    ),

    "historial_clinico": (
        "Para actualizar el historial clínico:\n\n"
        "1. Ingresa a Expediente 360°.\n"
        "2. Selecciona la mascota correspondiente.\n"
        "3. Presiona Actualizar historial clínico.\n"
        "4. Selecciona el tipo de atención veterinaria.\n"
        "5. Completa los campos correspondientes.\n"
        "6. Guarda la información registrada.\n\n"
        "Puedes registrar información relacionada con "
        "vacunación, desparasitación, consultas generales, "
        "nutrición veterinaria y otros procedimientos "
        "disponibles."
    ),

    "descargar_pdf": (
        "Para descargar el expediente de tu mascota:\n\n"
        "1. Ingresa a Expediente 360°.\n"
        "2. Selecciona la mascota correspondiente.\n"
        "3. Verifica que sus datos estén actualizados.\n"
        "4. Comprueba que su historial clínico esté registrado.\n"
        "5. Presiona Exportar Carnet Digital Criptográfico.\n\n"
        "Actualmente estamos mejorando la generación del "
        "documento PDF para que incluya correctamente "
        "los datos del canino y su historial clínico."
    ),

    "galeria": (
        "Para generar una fotografía personalizada:\n\n"
        "1. Ingresa a Galería de Efectos.\n"
        "2. Selecciona una mascota de tu familia.\n"
        "3. Selecciona el efecto que deseas utilizar.\n"
        "4. Presiona Generar Efecto con IA.\n"
        "5. Selecciona la fotografía solicitada.\n"
        "6. Presiona Ejecutar y Guardar.\n\n"
        "También puedes consultar tus creaciones y utilizar "
        "la opción Poner como Foto de Perfil."
    ),

    "mapa": (
        "Para consultar el mapa de tu mascota:\n\n"
        "1. Ingresa a Mapa y Geocercas.\n"
        "2. Selecciona la mascota que deseas consultar.\n"
        "3. Revisa la ubicación mostrada en el mapa.\n"
        "4. Consulta las opciones de geocercas disponibles.\n\n"
        "Actualmente, algunas funciones de rastreo son "
        "simuladas. La ubicación GPS individual en tiempo "
        "real requiere integrar un dispositivo físico."
    ),

    "catalogo": (
        "Para comprar productos en KOVA:\n\n"
        "1. Ingresa al Catálogo.\n"
        "2. Selecciona la categoría Productos.\n"
        "3. Localiza el producto que deseas adquirir.\n"
        "4. Consulta sus detalles.\n"
        "5. Presiona Agregar al carrito.\n"
        "6. Abre Carrito de compras.\n"
        "7. Verifica los productos y cantidades.\n"
        "8. Presiona Continuar a pagar.\n\n"
        "Utiliza únicamente los métodos de pago habilitados "
        "en la plataforma."
    ),

    "suscripciones": (
        "Para consultar o contratar una suscripción:\n\n"
        "1. Ingresa al apartado Suscripciones.\n"
        "2. Consulta los planes disponibles.\n"
        "3. Compara sus precios y beneficios.\n"
        "4. Selecciona el plan de tu preferencia.\n"
        "5. Presiona Suscribirme.\n"
        "6. Sigue las instrucciones de pago disponibles.\n\n"
        "La activación automática de todos los beneficios "
        "se encuentra en proceso de implementación."
    ),

    "perfil": (
        "Para actualizar tu perfil:\n\n"
        "1. Ingresa a tu Perfil de usuario.\n"
        "2. Localiza los datos que deseas modificar.\n"
        "3. Actualiza la información correspondiente.\n"
        "4. Presiona Guardar cambios.\n\n"
        "Para modificar tu fotografía, utiliza la opción "
        "Editar foto disponible en tu perfil."
    ),

    "recuperar_contrasena": (
        "Para recuperar el acceso a tu cuenta:\n\n"
        "1. Ingresa a la página de inicio de sesión.\n"
        "2. Selecciona la opción de recuperación de contraseña.\n"
        "3. Introduce tu correo electrónico registrado.\n"
        "4. Presiona ENVIAR CÓDIGO POR CORREO.\n"
        "5. Revisa tu correo electrónico.\n"
        "6. Introduce el código recibido y tu nueva contraseña.\n"
        "7. Presiona CAMBIAR CONTRASEÑA.\n\n"
        "Nunca compartas tu código de recuperación "
        "ni tu contraseña dentro del chatbot."
    )
}


# Actualizar las respuestas sin eliminar las preguntas,
# intenciones, enlaces ni botones existentes.

for elemento in CONOCIMIENTO_KOVA:

    intencion = elemento["intencion"]

    if intencion in RESPUESTAS_DETALLADAS:

        elemento["respuesta"] = (
            RESPUESTAS_DETALLADAS[intencion]
        )

PALABRAS_COMUNES = {
    "como", "que", "cual", "cuales", "donde",
    "puedo", "quiero", "necesito", "para",
    "de", "del", "la", "el", "los", "las",
    "un", "una", "mi", "mis", "en", "a",
    "por", "favor", "me", "y", "se"
}


def obtener_palabras(texto):
    return {
        palabra
        for palabra in texto.split()
        if palabra not in PALABRAS_COMUNES
    }


def calcular_similitud(mensaje, pregunta):

    mensaje = normalizar_texto(mensaje)
    pregunta = normalizar_texto(pregunta)

    if mensaje == pregunta:
        return 1.0

    palabras_mensaje = obtener_palabras(mensaje)
    palabras_pregunta = obtener_palabras(pregunta)

    if not palabras_mensaje or not palabras_pregunta:
        return 0.0

    comunes = palabras_mensaje & palabras_pregunta
    union = palabras_mensaje | palabras_pregunta

    coincidencia = len(comunes) / len(union)

    similitud = SequenceMatcher(
        None, mensaje, pregunta
    ).ratio()

    if not comunes and similitud < 0.80:
        return 0.0

    return (coincidencia * 0.65) + (similitud * 0.35)


# ============================================================
# GENERACION DE RESPUESTAS
# ============================================================

def obtener_respuesta(mensaje):

    if not isinstance(mensaje, str):
        return {
            "success": False,
            "respuesta": "El mensaje no es válido."
        }

    mensaje = mensaje.strip()

    if not mensaje or len(mensaje) > 500:
        return {
            "success": False,
            "respuesta": (
                "Escribe una pregunta de entre "
                "1 y 500 caracteres."
            )
        }

    mejor_resultado = None
    mejor_puntuacion = 0.0

    for elemento in CONOCIMIENTO_KOVA:

        for pregunta in elemento["preguntas"]:

            puntuacion = calcular_similitud(
                mensaje, pregunta
            )

            if puntuacion > mejor_puntuacion:
                mejor_puntuacion = puntuacion
                mejor_resultado = elemento

    if mejor_resultado and mejor_puntuacion >= 0.48:

        return {
            "success": True,
            "intencion": mejor_resultado["intencion"],
            "respuesta": mejor_resultado["respuesta"],
            "enlace": mejor_resultado.get("enlace"),
            "boton": mejor_resultado.get("boton")
        }

    return {
        "success": True,
        "intencion": "desconocida",
        "respuesta": (
            "Por el momento no tengo una respuesta "
            "precisa para esa pregunta. 🐾\n\n"
            "Puedo ayudarte con el registro de mascotas, "
            "Expediente 360°, historial clínico, galería, "
            "mapa, catálogo, pagos, suscripciones "
            "y configuración de tu cuenta.\n\n"
            "¿Puedes formular tu pregunta de otra manera?"
        ),
        "enlace": None,
        "boton": None
    }
