"""transform.py: filas planas (salida de extract) -> un JSON por proyecto curricular."""
import logging
import re

log = logging.getLogger(__name__)

RE_HORA = re.compile(r"^(\d{1,2})-(\d{1,2})$")
CLAVE_BLOQUE = ("dia", "sede", "edificio", "salon", "docente")


def _fusionar_horas(bloques: list[dict]) -> list[dict]:
    """Une horas contiguas del mismo día y lugar: 6-7 + 7-8 -> 6-8."""
    fusionados: list[dict] = []
    for b in bloques:
        ult = fusionados[-1] if fusionados else None
        if ult and ult["fin"] == b["ini"] and all(ult[k] == b[k] for k in CLAVE_BLOQUE):
            ult["fin"] = b["fin"]
        else:
            fusionados.append(dict(b))
    return [
        {
            "dia": b["dia"],
            "hora": f"{b['ini']}-{b['fin']}",
            "sede": b["sede"],
            "edificio": b["edificio"],
            "salon": b["salon"],
            "docente": b["docente"],
        }
        for b in fusionados
    ]


def transform(filas: list[dict]) -> list[dict]:
    proyectos: dict[str, dict] = {}

    for f in filas:
        m = RE_HORA.match(f["hora"])
        if not m:
            log.warning("Hora no reconocida %r en %s / %s", f["hora"], f["proyecto"], f["espacio"])
            continue

        proyecto = proyectos.setdefault(f["proyecto"], {"facultad": f["facultad"], "grupos": {}})
        clave = (f["codigo"], f["espacio"], f["grp"])
        grupo = proyecto["grupos"].setdefault(
            clave,
            {"codigo": f["codigo"], "nombre_espacio_academico": f["espacio"], "GRP": f["grp"], "_bloques": []},
        )
        grupo["_bloques"].append(
            {
                "dia": f["dia"],
                "ini": int(m[1]),
                "fin": int(m[2]),
                "sede": f["sede"] or None,
                "edificio": f["edificio"] or None,
                "salon": f["salon"] or None,
                "docente": f["docente"] or None,
            }
        )

    resultado = []
    for nombre, p in proyectos.items():
        calendario = []
        for g in p["grupos"].values():
            bloques = g.pop("_bloques")
            calendario.append({**g, "horario": _fusionar_horas(bloques)})
        resultado.append({"proyecto_curricular": nombre, "facultad": p["facultad"], "calendario": calendario})
    return resultado