import base64
import io
import json

from datetime import datetime
from pathlib import Path
from urllib.parse import urlsplit
from xml.sax.saxutils import escape

from PIL import Image as PILImage

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm

from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    Image
)


# ============================================================
# KOVA - IDENTIDAD CORPORATIVA
# ============================================================

TURQUESA = colors.HexColor("#008BA3")
AZUL_OSCURO = colors.HexColor("#0E2A47")
ROSA = colors.HexColor("#F25487")
AZUL_CLARO = colors.HexColor("#EBF7FA")
ROSA_CLARO = colors.HexColor("#FDECF0")
GRIS = colors.HexColor("#4A5568")
BORDE = colors.HexColor("#CBD5E1")
BLANCO = colors.white

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"

LOGO_KOVA = STATIC_DIR / "img" / "LOGO_KOVA.png"


# ============================================================
# FUNCIONES AUXILIARES
# ============================================================

def texto_seguro(valor):

    if valor is None or str(valor).strip() in ("", "null"):
        return "No registrado"

    return escape(str(valor)).replace("\n", "<br/>")


def formatear_fecha(valor):

    if not valor:
        return "No registrada"

    if hasattr(valor, "strftime"):
        return valor.strftime("%d/%m/%Y")

    try:
        return datetime.fromisoformat(
            str(valor)
        ).strftime("%d/%m/%Y")

    except (ValueError, TypeError):
        return str(valor)


def obtener_imagen(origen, ancho=3.5 * cm, alto=3.5 * cm):

    if not origen:
        return None

    try:

        origen = str(origen)

        # Imagen almacenada en Base64.
        if origen.startswith("data:image/"):

            contenido = origen.split(",", 1)[1]

            if len(contenido) > 28_000_000:
                return None

            archivo = io.BytesIO(
                base64.b64decode(contenido, validate=True)
            )

        else:

            # Únicamente imágenes locales de KOVA.
            partes = urlsplit(origen)

            if partes.scheme or partes.netloc:
                return None

            ruta = Path(origen)

            if ruta.is_absolute() and ruta.is_relative_to(STATIC_DIR):
                ruta = ruta.resolve()

            else:
                ruta = (
                    BASE_DIR / origen.lstrip("/")
                ).resolve()

            if not ruta.is_relative_to(STATIC_DIR.resolve()):
                return None

            if not ruta.is_file():
                return None

            archivo = ruta

        with PILImage.open(archivo) as imagen:

            imagen.thumbnail((900, 900))

            imagen = imagen.convert("RGBA")

            fondo = PILImage.new(
                "RGBA",
                imagen.size,
                (255, 255, 255, 255)
            )

            fondo.alpha_composite(imagen)

            memoria = io.BytesIO()

            fondo.convert("RGB").save(
                memoria,
                format="PNG"
            )

            memoria.seek(0)

            proporcion = min(
                ancho / imagen.width,
                alto / imagen.height
            )

            return Image(
                memoria,
                width=imagen.width * proporcion,
                height=imagen.height * proporcion
            )

    except Exception:
        return None


# ============================================================
# GENERADOR DEL EXPEDIENTE 360°
# ============================================================

def generar_expediente_pdf(mascota, titular, historial):

    buffer = io.BytesIO()

    documento = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        rightMargin=1.7 * cm,
        leftMargin=1.7 * cm,
        topMargin=2.8 * cm,
        bottomMargin=2.2 * cm,
        title="KOVA - Expediente 360",
        author="KOVA",
        subject="Expediente clínico canino"
    )

    estilos = getSampleStyleSheet()

    estilos.add(ParagraphStyle(
        name="KovaTitulo",
        fontName="Helvetica-Bold",
        fontSize=23,
        leading=28,
        textColor=AZUL_OSCURO,
        spaceAfter=8
    ))

    estilos.add(ParagraphStyle(
        name="KovaSubtitulo",
        fontName="Helvetica",
        fontSize=11,
        leading=15,
        textColor=TURQUESA,
        spaceAfter=12
    ))

    estilos.add(ParagraphStyle(
        name="KovaTexto",
        fontName="Helvetica",
        fontSize=10,
        leading=15,
        textColor=GRIS,
        spaceAfter=5,
        splitLongWords=True
    ))

    estilos.add(ParagraphStyle(
        name="KovaSeccion",
        fontName="Helvetica-Bold",
        fontSize=12,
        leading=17,
        textColor=BLANCO
    ))

    estilos.add(ParagraphStyle(
        name="KovaRegistro",
        fontName="Helvetica-Bold",
        fontSize=12,
        leading=17,
        textColor=TURQUESA,
        spaceBefore=10,
        spaceAfter=7,
        keepWithNext=True
    ))

    estilos.add(ParagraphStyle(
        name="KovaNota",
        fontName="Helvetica-Oblique",
        fontSize=8,
        leading=12,
        textColor=GRIS
    ))

    elementos = []

    ancho_disponible = documento.width

    def parrafo(texto, estilo="KovaTexto"):
        return Paragraph(texto, estilos[estilo])

    def agregar_campo(etiqueta, valor):

        elementos.append(
            parrafo(
                f"<b>{texto_seguro(etiqueta)}:</b> "
                f"{texto_seguro(valor)}"
            )
        )

    def agregar_seccion(titulo):

        elementos.append(Spacer(1, 12))

        encabezado = Table(
            [[parrafo(
                texto_seguro(titulo),
                "KovaSeccion"
            )]],
            colWidths=[ancho_disponible]
        )

        encabezado.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), TURQUESA),
            ("TOPPADDING", (0, 0), (-1, -1), 9),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 9),
            ("LEFTPADDING", (0, 0), (-1, -1), 12)
        ]))

        encabezado.keepWithNext = True

        elementos.append(encabezado)
        elementos.append(Spacer(1, 10))

    # ========================================================
    # PORTADA Y DATOS PRINCIPALES
    # ========================================================

    elementos.append(
        parrafo(
            "Expediente 360°",
            "KovaTitulo"
        )
    )

    elementos.append(
        parrafo(
            "Carnet digital e historial clínico canino",
            "KovaSubtitulo"
        )
    )

    foto = obtener_imagen(
        mascota.get("imagen"),
        ancho=3.5 * cm,
        alto=3.5 * cm
    )

    if foto is None:
        foto = parrafo("Fotografía no disponible")

    informacion = [

        parrafo(
            f"<b>{texto_seguro(mascota.get('nombre_mascota'))}</b>",
            "KovaRegistro"
        ),

        parrafo(
            f"Raza: {texto_seguro(mascota.get('raza'))}"
        ),

        parrafo(
            f"Sexo: {texto_seguro(mascota.get('sexo'))}"
        ),

        parrafo(
            f"Peso (kg): {texto_seguro(mascota.get('peso_kg'))}"
        ),

        parrafo(
            f"Color: {texto_seguro(mascota.get('color'))}"
        )
    ]

    ficha = Table(
        [[foto, informacion]],
        colWidths=[
            4.5 * cm,
            ancho_disponible - 4.5 * cm
        ]
    )

    ficha.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), AZUL_CLARO),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ALIGN", (0, 0), (0, 0), "CENTER"),
        ("BOX", (0, 0), (-1, -1), 0.5, BORDE),
        ("TOPPADDING", (0, 0), (-1, -1), 12),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 12)
    ]))

    elementos.append(ficha)

    # ========================================================
    # 01 - DATOS GENERALES
    # ========================================================

    agregar_seccion("01. Datos generales del canino")

    agregar_campo(
        "Nombre",
        mascota.get("nombre_mascota")
    )

    agregar_campo(
        "Fecha de nacimiento",
        formatear_fecha(
            mascota.get("fecha_nacimiento")
        )
    )

    agregar_campo(
        "Raza",
        mascota.get("raza")
    )

    agregar_campo(
        "Sexo",
        mascota.get("sexo")
    )

    agregar_campo(
        "Color",
        mascota.get("color")
    )

    agregar_campo(
        "Peso (kg)",
        mascota.get("peso_kg")
    )

    agregar_campo(
        "Esterilización",
        mascota.get("esterilizado")
    )

    agregar_campo(
        "Identificador del expediente",
        mascota.get("id_mascota")
    )

    agregar_campo(
        "Descripción y señas particulares",
        mascota.get("descripcion")
    )

    # ========================================================
    # 02 - DATOS DEL TITULAR
    # ========================================================

    agregar_seccion("02. Datos del titular")

    agregar_campo(
        "Nombre completo",
        titular.get("nombre_completo")
    )

    agregar_campo(
        "Correo electrónico",
        titular.get("correo_electronico")
    )

    agregar_campo(
        "Teléfono",
        titular.get("telefono")
    )

    agregar_campo(
        "Tutor registrado de la mascota",
        mascota.get("nom_tutor")
    )

    for numero in range(1, 6):

        contacto = mascota.get(f"tel_cont_{numero}")

        if contacto:

            agregar_campo(
                f"Teléfono de contacto {numero}",
                contacto
            )

    # ========================================================
    # 03 - HISTORIAL CLÍNICO COMPLETO
    # ========================================================

    agregar_seccion("03. Historial clínico")

    agregar_campo(
        "Total de registros médicos",
        len(historial)
    )

    if not historial:

        elementos.append(
            parrafo(
                "No existen registros de actividad médica "
                "para esta mascota."
            )
        )

    categorias = {
        "preventiva": "Visita preventiva o de control",
        "quirurgica": "Consultas quirúrgicas y procedimientos",
        "reproduccion": "Reproducción y obstetricia",
        "especialidades": "Especialidades avanzadas",
        "enfermedad": "Consultas por enfermedad o urgencia"
    }

    etiquetas = {
        "vac_tipo_periodo": "Periodo de vacunación",
        "vac_aplicadas_previas": "Vacunas aplicadas previamente",
        "vac_nombre_comercial": "Nombre comercial y laboratorio",
        "vac_lote": "Número de lote",
        "vac_caducidad": "Fecha de caducidad",
        "vac_tipo_especifico": "Tipo de vacuna",
        "vac_via": "Vía de administración",
        "vac_proxima_cita": "Próxima cita",
        "desp_frecuencia": "Última desparasitación",
        "cachorro_fc": "Frecuencia cardiaca",
        "cachorro_temp": "Temperatura",
        "cachorro_sintomas": "Síntomas",
        "cachorro_alimentacion": "Tipo de alimentación"
    }

    for numero, registro in enumerate(historial, start=1):

        actividad = registro.get("actividad_medica")

        categoria = categorias.get(
            actividad,
            actividad or "Actividad médica"
        )

        subopcion = (
            registro.get("subopcion_medica")
            or categoria
        )

        elementos.append(
            parrafo(
                f"Registro {numero:03d} | "
                f"{texto_seguro(subopcion)}",
                "KovaRegistro"
            )
        )

        agregar_campo(
            "Fecha de consulta",
            formatear_fecha(
                registro.get("consulta_fecha")
            )
        )

        agregar_campo(
            "Categoría médica",
            categoria
        )

        campos_registro = {
            "nombre_mascota": "Nombre registrado",
            "sexo": "Sexo registrado",
            "fecha_nacimiento": "Fecha de nacimiento",
            "peso": "Peso registrado (kg)",
            "raza": "Raza",
            "color": "Color",
            "esterilizado": "Esterilización",
            "senas_particulares": "Señas particulares",
            "nombre_tutor": "Tutor registrado",
            "telefono_1": "Teléfono principal",
            "telefono_2": "Teléfono secundario",
            "email_tutor": "Correo del tutor",
            "direccion": "Dirección registrada"
        }

        for campo, etiqueta in campos_registro.items():

            valor = registro.get(campo)

            if valor is not None and str(valor).strip():

                if campo == "fecha_nacimiento":
                    valor = formatear_fecha(valor)

                agregar_campo(etiqueta, valor)

        detalles = registro.get("detalles_formulario")

        if isinstance(detalles, str):

            try:
                detalles = json.loads(detalles)

            except (ValueError, TypeError):

                agregar_campo(
                    "Detalles originales",
                    detalles
                )

                detalles = {}

        if isinstance(detalles, dict):

            for clave, valor in detalles.items():

                if valor is None or str(valor).strip() in ("", "null"):
                    continue

                etiqueta = etiquetas.get(
                    clave,
                    clave.replace("_", " ").capitalize()
                )

                agregar_campo(etiqueta, valor)

        # Referencia del archivo médico adjunto.

        if registro.get("consulta_imagen"):

            agregar_campo(
                "Archivo de evidencia",
                registro.get("consulta_imagen")
            )

        elementos.append(Spacer(1, 12))

    # ========================================================
    # NOTA FINAL
    # ========================================================

    agregar_seccion("04. Información del documento")

    agregar_campo(
        "Fecha de emisión",
        datetime.now().strftime("%d/%m/%Y")
    )

    elementos.append(
        parrafo(
            "Documento generado electrónicamente por KOVA "
            "a partir de la información almacenada en el "
            "expediente de la mascota. No sustituye un "
            "certificado veterinario oficial.",
            "KovaNota"
        )
    )

    elementos.append(
        parrafo(
            "Documento de carácter privado. Contiene "
            "información personal y registros clínicos.",
            "KovaNota"
        )
    )

    # ========================================================
    # ENCABEZADO Y PIE DE PÁGINA
    # ========================================================

    def decorar_pagina(canvas, doc):

        canvas.saveState()

        ancho, alto = letter

        canvas.setFillColor(TURQUESA)

        canvas.rect(
            0,
            alto - 0.3 * cm,
            ancho,
            0.3 * cm,
            fill=1,
            stroke=0
        )

        if LOGO_KOVA.is_file():

            canvas.drawImage(
                str(LOGO_KOVA),
                1.7 * cm,
                alto - 2.35 * cm,
                width=1.8 * cm,
                height=1.8 * cm,
                preserveAspectRatio=True,
                mask="auto"
            )

        canvas.setFillColor(AZUL_OSCURO)
        canvas.setFont("Helvetica-Bold", 15)

        canvas.drawString(
            3.8 * cm,
            alto - 1.25 * cm,
            "KOVA"
        )

        canvas.setFillColor(GRIS)
        canvas.setFont("Helvetica", 8)

        canvas.drawString(
            3.8 * cm,
            alto - 1.7 * cm,
            "Tecnología | Bienestar | Comunidad"
        )

        canvas.setStrokeColor(ROSA)

        canvas.line(
            1.7 * cm,
            alto - 2.45 * cm,
            ancho - 1.7 * cm,
            alto - 2.45 * cm
        )

        canvas.setStrokeColor(TURQUESA)

        canvas.line(
            1.7 * cm,
            1.7 * cm,
            ancho - 1.7 * cm,
            1.7 * cm
        )

        canvas.setFillColor(GRIS)
        canvas.setFont("Helvetica", 8)

        canvas.drawString(
            1.7 * cm,
            1.25 * cm,
            "KOVA | Expediente 360° | Documento privado"
        )

        canvas.drawRightString(
            ancho - 1.7 * cm,
            1.25 * cm,
            f"Página {doc.page}"
        )

        canvas.restoreState()

    documento.build(
        elementos,
        onFirstPage=decorar_pagina,
        onLaterPages=decorar_pagina
    )

    buffer.seek(0)

    return buffer