"""extract.py: lee el PDF de horarios con PyMuPDF y devuelve filas planas con su contexto.

El reporte (Reportico/FPDF) tiene las columnas en las mismas coordenadas x en todas las páginas,
así que se asignan las palabras a su columna por posición en vez de depender de find_tables().
"""
import re
from collections import defaultdict

import pymupdf

# Inicio (x0) de cada columna de la tabla. Verificado en las 1120 tablas del PDF.
COLUMNAS = [
    ("cod", 0),
    ("espacio", 70),
    ("dia", 295),
    ("hora", 360),
    ("sede", 395),
    ("edificio", 466),
    ("salon", 593),
    ("docente", 721),
]
X_ETIQUETA = 36   # etiquetas de metadatos (GRP., INSCRITOS...) empiezan en x≈31
X_VALOR = 170     # sus valores empiezan en x≈181
X_VALOR_MAX = 200
TOL_Y = 3         # tolerancia para agrupar palabras de una misma línea
GAP_MAX = 12      # hueco (pt) a partir del cual una palabra ya no pertenece al valor del metadato

META = {
    "Anio": "anio",
    "Periodo": "periodo",
    "FACULTAD": "facultad",
    "PROYECTO CURRICULAR": "proyecto",
    "ESPACIO ACADEMICO": "espacio_meta",
    "GRP.": "grp",
    "INSCRITOS": "inscritos",
}

# El PDF trae las Ñ como "?" (PE?A, DISE?O). Entre dos letras casi seguro es una Ñ.
RE_ENIE = re.compile(r"(?<=[A-Z])\?(?=[A-Z])")


def _columna(x0: float) -> str:
    nombre = COLUMNAS[0][0]
    for col, inicio in COLUMNAS:
        if x0 >= inicio:
            nombre = col
    return nombre


Palabra = tuple[float, float, str]  # (x0, x1, texto)


def _celdas(palabras: list[Palabra]) -> dict[str, str]:
    celdas: dict[str, list[str]] = defaultdict(list)
    for x0, _x1, texto in palabras:
        celdas[_columna(x0)].append(texto)
    return {col: " ".join(ws) for col, ws in celdas.items()}


def _lineas(page) -> list[list[Palabra]]:
    palabras = sorted(page.get_text("words"), key=lambda w: (w[1], w[0]))
    lineas: list[list[Palabra]] = []
    y_ref = None
    for x0, y0, x1, _y1, texto, *_ in palabras:
        if y_ref is None or abs(y0 - y_ref) > TOL_Y:
            lineas.append([])
            y_ref = y0
        lineas[-1].append((x0, x1, texto))
    return [sorted(l) for l in lineas]


def _partir_valor(palabras: list[Palabra]) -> tuple[str, list[Palabra]]:
    """Separa el valor de un metadato (palabras pegadas, puede desbordar hacia la derecha)
    de lo que venga después de un hueco grande: la continuación de la fila anterior."""
    valor: list[str] = []
    prev_x1 = None
    for i, (x0, x1, texto) in enumerate(palabras):
        if prev_x1 is not None and x0 - prev_x1 > GAP_MAX:
            return " ".join(valor), palabras[i:]
        valor.append(texto)
        prev_x1 = x1
    return " ".join(valor), []


def _continuar(fila: dict | None, palabras: list[Palabra]) -> None:
    """Pega a la fila anterior el texto de una celda que se partió en varias líneas."""
    if fila is None or not palabras:
        return
    for col, texto in _celdas(palabras).items():
        if col != "cod":
            fila[col] = f"{fila[col]} {texto}".strip()


def extract_pdf(path: str) -> list[dict]:
    filas: list[dict] = []
    ctx = {v: None for v in META.values()}
    meta_actual = None   # última clave de metadatos (su valor puede partirse en 2 líneas)
    fila = None          # última fila de datos (para las continuaciones, también entre páginas)

    with pymupdf.open(path) as doc:
        for page in doc:
            for linea in _lineas(page):
                x_ini = linea[0][0]

                if x_ini < X_ETIQUETA:
                    # Línea de metadatos: etiqueta (x≈31) + valor (x≈181, puede desbordar a la derecha).
                    # Tras un hueco grande puede venir la continuación de la fila anterior, que cayó
                    # a la misma altura (por eso find_tables se confunde).
                    etiqueta = " ".join(t for x, _x1, t in linea if x < X_VALOR)
                    valor, resto = _partir_valor([p for p in linea if p[0] >= X_VALOR])
                    _continuar(fila, resto)
                    clave = META.get(etiqueta)
                    if clave is None:
                        raise ValueError(f"Etiqueta de metadatos desconocida: {etiqueta!r} (pág. {page.number + 1})")
                    ctx[clave] = valor
                    if clave == "proyecto":
                        ctx["espacio_meta"] = ctx["grp"] = ctx["inscritos"] = None
                    elif clave == "espacio_meta":
                        ctx["grp"] = ctx["inscritos"] = None
                    meta_actual = clave

                elif X_VALOR <= x_ini < X_VALOR_MAX and meta_actual:
                    # El valor de un metadato que se partió en dos líneas
                    valor, resto = _partir_valor(linea)
                    _continuar(fila, resto)
                    ctx[meta_actual] = f"{ctx[meta_actual]} {valor}".strip()

                else:
                    celdas = _celdas(linea)
                    if celdas.get("cod") == "Cod." and celdas.get("docente") == "Docente":
                        continue  # encabezado de columnas (se repite en cada grupo)
                    if re.fullmatch(r"\d+", celdas.get("cod", "")):
                        fila = {
                            "anio": ctx["anio"],
                            "periodo": ctx["periodo"],
                            "facultad": ctx["facultad"],
                            "proyecto": ctx["proyecto"],
                            "grp": ctx["grp"],
                            "inscritos": ctx["inscritos"],
                            "codigo": celdas["cod"],
                            **{c: celdas.get(c, "") for c, _ in COLUMNAS[1:]},
                        }
                        filas.append(fila)
                    else:
                        _continuar(fila, linea)

    for f in filas:
        for k, v in f.items():
            if isinstance(v, str):
                f[k] = RE_ENIE.sub("Ñ", v).strip()
    return filas