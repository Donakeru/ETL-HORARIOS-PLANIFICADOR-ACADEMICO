"""main.py: PDF de horarios -> un JSON por proyecto curricular.

Uso: python main.py [ruta_pdf] [carpeta_salida]
"""
import json
import logging
import re
import sys
from pathlib import Path

from extract import extract_pdf
from transform import transform

from config import INPUT_DIR, BASE_DIR, OUTPUT_DIR

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
log = logging.getLogger("etl")


def main() -> None:

    pdf_list = list(Path(INPUT_DIR).glob("*.pdf"))

    for pdf in pdf_list:

        filas = extract_pdf(str(pdf))
        log.info("Extraídas %d filas de %s", len(filas), pdf.name)

        for proyecto in transform(filas):
            nombre = re.sub(r"\W+", "_", proyecto["proyecto_curricular"]).strip("_").lower()
            destino = OUTPUT_DIR / f"{nombre}.json"
            destino.write_text(json.dumps(proyecto, ensure_ascii=False, indent=2), encoding="utf-8")
            log.info("%s -> %d grupos (%s)", proyecto["proyecto_curricular"], len(proyecto["calendario"]), destino.name)


if __name__ == "__main__":
    main()