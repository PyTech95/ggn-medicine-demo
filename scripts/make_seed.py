"""Build the sample PDFs. The company, its people and every figure are invented.

Usage: make_seed.py   (needs reportlab and pypdfium2; writes to seed/)
"""
import io
import random
from pathlib import Path

import pypdfium2 as pdfium
from PIL import Image, ImageFilter
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

OUT = Path(__file__).resolve().parent.parent / "seed"
INK = colors.HexColor("#1c2b33")
BODY = ParagraphStyle("b", fontName="Helvetica", fontSize=10.5, leading=15.5, textColor=INK, spaceAfter=7)
H1 = ParagraphStyle("h1", parent=BODY, fontName="Helvetica-Bold", fontSize=20, leading=25, spaceAfter=10)
H2 = ParagraphStyle("h2", parent=BODY, fontName="Helvetica-Bold", fontSize=13.5, leading=18, spaceBefore=10, spaceAfter=5)
CELL = ParagraphStyle("c", parent=BODY, fontSize=9.5, leading=12, spaceAfter=0)
HEAD = ParagraphStyle("hd", parent=CELL, fontName="Helvetica-Bold")


def table(rows, widths):
    data = [[Paragraph(c, HEAD if i == 0 else CELL) for c in r] for i, r in enumerate(rows)]
    t = Table(data, colWidths=[w * mm for w in widths], repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e3e9ea")), ("GRID", (0, 0), (-1, -1), .4, colors.HexColor("#9aa8ad")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5)]))
    return [t, Spacer(1, 10)]


def build(target, code, story, footer="Documento de muestra. Empresa ficticia."):
    def frame(canvas, doc):
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(colors.HexColor("#5a6a70"))
        canvas.drawString(22 * mm, 284 * mm, "Metalúrgica Quebrada Honda S.A.")
        canvas.drawRightString(188 * mm, 284 * mm, code)
        canvas.drawString(22 * mm, 11 * mm, footer)
        canvas.drawRightString(188 * mm, 11 * mm, f"{doc.page}")
    flow = []
    for item in story:
        if isinstance(item, list):
            flow += item
        elif isinstance(item, str):
            kind, _, text = item.partition("::")
            flow.append(PageBreak() if kind == "page" else Paragraph(text, {"h1": H1, "h2": H2, "p": BODY}[kind]))
    SimpleDocTemplate(target, pagesize=A4, leftMargin=22 * mm, rightMargin=22 * mm, topMargin=24 * mm,
                      bottomMargin=22 * mm, title=code, author="Muestra", invariant=1).build(
                          flow, onFirstPage=frame, onLaterPages=frame)


PRENSA = [
    "h1::Prensa hidráulica PH-200. Manual de mantenimiento",
    "p::Este manual es para el personal de planta y de mantenimiento. Describe los controles diarios, el plan de "
    "mantenimiento preventivo, el bloqueo de energía y los códigos de falla de la prensa PH-200.",
    "h2::1. Datos técnicos",
    table([["Característica", "Valor"], ["Fuerza nominal", "200 toneladas"], ["Presión máxima de trabajo", "250 bar"],
           ["Capacidad del tanque hidráulico", "180 litros"], ["Aceite recomendado", "ISO VG 46"],
           ["Temperatura normal del aceite", "35 a 55 °C"], ["Tensión de alimentación", "380 V trifásica, 50 Hz"]], [80, 86]),
    "h2::2. Control antes de cada turno",
    "p::El operario revisa el nivel de aceite en el visor, busca pérdidas en mangueras y conexiones y prueba la parada de "
    "emergencia. También comprueba que la cortina de luz detenga el movimiento al interrumpir el haz. Si alguno de estos "
    "controles falla, la prensa no se usa y se avisa a mantenimiento.",
    "p::El resultado se anota en la planilla MT-04, que queda junto a la máquina.",
    "page::",
    "h2::3. Plan de mantenimiento preventivo",
    "p::Las horas se leen en el contador del tablero. Si la prensa trabaja en tres turnos, los plazos se reducen a la mitad.",
    table([["Tarea", "Frecuencia", "Responsable"], ["Limpiar guías y engrasar columnas", "Cada 100 horas", "Operario"],
           ["Reapretar conexiones hidráulicas", "Cada 250 horas", "Mantenimiento"],
           ["Cambiar el filtro de retorno", "Cada 500 horas", "Mantenimiento"],
           ["Analizar una muestra de aceite", "Cada 1.000 horas", "Laboratorio externo"],
           ["Cambiar el aceite hidráulico", "Cada 2.000 horas o una vez por año", "Mantenimiento"],
           ["Reemplazar los sellos del cilindro principal", "Cada 6.000 horas", "Servicio técnico"]], [70, 56, 40]),
    "h2::4. Cambio del aceite hidráulico",
    "p::Antes de empezar, aplicá el bloqueo de energía de la sección 5 y esperá a que el aceite baje de 40 °C. Vaciá el "
    "tanque por la válvula inferior, limpiá el fondo con paño sin pelusa y cambiá también el filtro de retorno.",
    "p::Cargá aceite ISO VG 46 nuevo, filtrado a 10 micrones, hasta la marca superior del visor. Hacé diez ciclos sin carga, "
    "purgá el aire y volvé a controlar el nivel. No mezcles aceites de marcas distintas.",
    "page::",
    "h2::5. Bloqueo de energía",
    "p::Nadie trabaja dentro de la prensa sin bloqueo. Cada persona coloca su propio candado rojo y su tarjeta, y solo esa "
    "persona puede retirarlos.",
    "p::Primero bajá el pistón hasta el apoyo y apagá el equipo. Después cortá el seccionador principal y colocá el candado. "
    "Abrí la válvula de descarga hasta que el manómetro marque 0 bar. Por último, intentá arrancar la máquina para confirmar "
    "que no tiene energía.",
    "h2::6. Pares de apriete",
    table([["Unión", "Tornillo", "Par de apriete"], ["Tapa del cilindro", "M24", "710 Nm"],
           ["Base de la bomba", "M16", "210 Nm"], ["Soporte de la cortina de luz", "M8", "25 Nm"]], [70, 40, 56]),
    "page::",
    "h2::7. Códigos de falla",
    table([["Código", "Causa probable", "Qué hacer"],
           ["E12", "Presión baja: filtro tapado o pérdida", "Parar, revisar el nivel y cambiar el filtro de retorno"],
           ["E17", "Aceite por encima de 65 °C", "Parar 30 minutos y limpiar el radiador"],
           ["E23", "Cortina de luz interrumpida o desalineada", "Limpiar los lentes y alinear el soporte"],
           ["E31", "Falla de la parada de emergencia", "No usar la prensa. Llamar a mantenimiento"]], [20, 66, 80]),
    "h2::8. Repuestos que deben estar en depósito",
    table([["Repuesto", "Código interno", "Cantidad mínima"], ["Filtro de retorno", "RP-5510", "4"],
           ["Juego de sellos del cilindro", "RP-5522", "1"], ["Manguera de alta presión 3/4", "RP-5537", "2"]], [70, 50, 46]),
    "p::Cuando un repuesto llega a la cantidad mínima, el pañol genera el pedido de compra el mismo día.",
]

REGLAMENTO = [
    "h1::Reglamento interno del personal",
    "p::Vigente desde el 1 de marzo de 2026. Alcanza a todo el personal de planta y administración.",
    "h2::1. Horarios y turnos",
    table([["Turno", "Entrada", "Salida"], ["Mañana", "06:00", "14:00"], ["Tarde", "14:00", "22:00"],
           ["Administración", "08:30", "17:00"]], [60, 53, 53]),
    "p::Hay diez minutos de tolerancia al ingreso. Tres llegadas tarde en un mes generan una conversación con el supervisor.",
    "h2::2. Vacaciones",
    table([["Antigüedad", "Días corridos por año"], ["Hasta 5 años", "14"], ["Más de 5 y hasta 10 años", "21"],
           ["Más de 10 y hasta 20 años", "28"], ["Más de 20 años", "35"]], [90, 76]),
    "p::Las vacaciones se piden con 45 días de anticipación por el formulario RH-11. El supervisor responde en cinco días "
    "hábiles. No se otorgan vacaciones a más de dos personas del mismo puesto a la vez.",
    "page::",
    "h2::3. Licencias",
    table([["Motivo", "Duración", "Comprobante"], ["Casamiento", "10 días corridos", "Acta"],
           ["Fallecimiento de cónyuge, hijos o padres", "3 días corridos", "Acta de defunción"],
           ["Examen de nivel medio o universitario", "2 días por examen, hasta 10 por año", "Constancia del examen"],
           ["Mudanza", "1 día por año", "Cambio de domicilio"]], [66, 58, 42]),
    "h2::4. Ausencia por enfermedad",
    "p::Avisá antes de que empiece tu turno al interno 220 o por mensaje al supervisor. El certificado médico se entrega "
    "dentro de las 48 horas. Si la ausencia dura más de tres días, el servicio médico puede llamar o visitarte.",
    "h2::5. Elementos de protección",
    "p::En planta son obligatorios los zapatos de seguridad, los anteojos y la protección auditiva. En el sector de prensas "
    "se suman guantes anticorte. La empresa repone los zapatos cada doce meses, o antes si están dañados.",
    "page::",
    "h2::6. Uso del comedor",
    "p::El comedor abre de 11:30 a 14:30 y de 19:00 a 20:30. El almuerzo está incluido para todo el personal. Las dietas "
    "especiales se avisan a cocina con un día de anticipación.",
    "h2::7. Celulares",
    "p::No se usa el celular mientras se opera una máquina ni al caminar por los pasillos de autoelevadores. Se puede usar en "
    "el comedor y en las zonas marcadas en azul.",
    "h2::8. Consultas y reclamos",
    "p::Las consultas van a Recursos Humanos, interno 214, de lunes a viernes de 9 a 16. También hay un buzón anónimo junto "
    "al comedor, que se abre todos los viernes.",
]

SALARIOS = [
    "h1::Escala salarial y beneficios 2026",
    "p::Uso exclusivo de Recursos Humanos. No se comparte con el resto del personal.",
    "h2::1. Escala por categoría",
    table([["Categoría", "Puesto", "Sueldo bruto mensual"], ["C1", "Operario inicial", "$ 1.480.000"],
           ["C2", "Operario calificado", "$ 1.790.000"], ["C3", "Técnico de mantenimiento", "$ 2.150.000"],
           ["C4", "Supervisor de turno", "$ 2.680.000"]], [30, 70, 66]),
    "h2::2. Adicionales",
    "p::El turno tarde suma un 12 % sobre el sueldo básico. El presentismo es del 8 % y se pierde con la segunda ausencia "
    "injustificada del mes. La antigüedad suma un 1 % por año cumplido.",
    "page::",
    "h2::3. Revisión de sueldos",
    "p::La escala se revisa en abril, agosto y diciembre. La propuesta la prepara Recursos Humanos y la aprueba la dirección "
    "antes del día 20 de esos meses.",
    "h2::4. Bono anual",
    "p::El bono equivale a un sueldo si la planta cumple el 95 % del plan de producción y no hay accidentes con baja. Con un "
    "cumplimiento de entre 90 % y 95 % se paga medio sueldo. Se liquida en marzo.",
]

DERRAMES = [
    "h1::Procedimiento ante derrames de aceite",
    "p::Se aplica a cualquier derrame de aceite hidráulico o lubricante dentro de la planta.",
    "h2::1. Primeros pasos",
    "p::Detené la máquina y avisá al supervisor. Cerrá el paso con conos amarillos en un radio de tres metros. No uses agua: "
    "extiende el aceite y aumenta el riesgo de resbalones.",
    "h2::2. Contención",
    "p::Usá el kit antiderrame, que está junto a la columna B4 y en la entrada del depósito. Rodeá el derrame con las mangas "
    "absorbentes y cubrilo con material granulado durante quince minutos.",
    "h2::3. Residuos",
    "p::Todo el material usado va a la bolsa roja, con etiqueta y fecha. La bolsa se lleva al recinto de residuos peligrosos. "
    "Nunca se tira en la basura común.",
    "h2::4. Derrames de más de 20 litros",
    "p::Llamá a Seguridad e Higiene, interno 333. Seguridad evalúa si hay que evacuar el sector y completa el informe SH-07 "
    "dentro de las 24 horas.",
]

COMPRESSOR = [
    "h1::AC-15 Air Compressor. Quick reference",
    "p::Supplier document, provided in English only. Keep it next to the unit.",
    "h2::1. Specifications",
    table([["Item", "Value"], ["Maximum pressure", "10 bar"], ["Air flow", "1,600 litres per minute"], ["Tank size", "270 litres"],
           ["Noise level", "72 dB(A)"]], [80, 86]),
    "h2::2. Daily care",
    "p::Drain the condensate from the tank at the end of each day. Check the oil level with the unit stopped. Keep one metre of "
    "free space around the air intake.",
    "h2::3. Service intervals",
    table([["Part", "Interval"], ["Air filter", "Every 2,000 hours"], ["Oil and oil filter", "Every 4,000 hours"],
           ["Separator element", "Every 8,000 hours"], ["Drive belt", "Inspect every 1,000 hours"]], [80, 86]),
    "page::",
    "h2::4. Troubleshooting",
    "p::If the unit starts but does not build pressure, check the intake valve and look for leaks in the hoses. If it stops by "
    "itself, the thermal protection has tripped: wait 20 minutes, clean the cooler and press reset.",
    "h2::5. Warranty",
    "p::The warranty covers 24 months from delivery or 6,000 hours, whichever comes first. It is void if non-original filters "
    "are fitted.",
]


def scan(source: bytes, target: Path) -> None:
    """Photocopy look: pictures of pages with no text layer, so the service has to use OCR."""
    random.seed(4)
    images = []
    for page in pdfium.PdfDocument(source):
        image = page.render(scale=2.1, grayscale=True).to_pil().rotate(random.uniform(-.5, .5), fillcolor=246, resample=Image.BICUBIC)
        images.append(image.filter(ImageFilter.GaussianBlur(.5)).point(lambda v: min(246, int(v * .92 + 14))))
    images[0].save(target, "PDF", resolution=151, save_all=True, append_images=images[1:], quality=70)


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    build(str(OUT / "manual-prensa-ph200.pdf"), "MT-PH200 rev. 3", PRENSA)
    build(str(OUT / "reglamento-interno.pdf"), "RH-01 rev. 7", REGLAMENTO)
    build(str(OUT / "escala-salarial.pdf"), "RH-30 confidencial", SALARIOS)
    build(str(OUT / "compressor-ac15.pdf"), "AC-15 QR-EN", COMPRESSOR, "Sample document. Fictional company.")
    paper = io.BytesIO()
    build(paper, "SH-12 rev. 2", DERRAMES)
    scan(paper.getvalue(), OUT / "derrames-escaneado.pdf")
