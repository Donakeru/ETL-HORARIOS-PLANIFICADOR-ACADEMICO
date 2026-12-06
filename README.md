# ETL de horarios académicos

Proyecto que extrae información de horarios desde archivos PDF y genera archivos JSON, uno por cada proyecto curricular.

## Requisitos

- Python 3.13 o superior
- [uv](https://docs.astral.sh/uv/)

## Instalación

1. Instala las dependencias del proyecto:

   ```bash
   uv sync
   ```

2. Instala `python-dotenv`, utilizado para leer la configuración del archivo `.env`:

   ```bash
   uv pip install python-dotenv
   ```

3. Crea el archivo de configuración:

   ```bash
   cp .env.example .env
   ```

4. Revisa el semestre configurado en `.env`:

   ```env
   CURRENT_SEMESTER=2026-3
   ```

## Uso

Coloca los archivos PDF de horarios en:

```text
data/input/<semestre>/
```

Por ejemplo:

```text
data/input/2026-3/horarios.pdf
```

Ejecuta el proceso desde la raíz del proyecto:

```bash
uv run python src/main.py
```

Los resultados se guardan en:

```text
data/output/
```

El programa genera un archivo JSON por proyecto curricular.

## Estructura del proyecto

```text
data/
├── input/       # Archivos PDF de entrada, organizados por semestre
├── output/      # Archivos JSON generados
├── rejected/    # Archivos rechazados
└── logs/        # Registros del proceso

src/
├── config.py    # Carga la configuración y define las rutas
├── extract.py   # Extrae datos de los archivos PDF
├── transform.py # Agrupa y transforma los horarios
└── main.py      # Ejecuta el flujo ETL
```

## Formato de salida

Cada archivo JSON contiene el proyecto curricular, la facultad y su calendario de grupos, con información como:

- Código y nombre del espacio académico
- Grupo
- Día y hora
- Sede, edificio y salón
- Docente

El procesamiento depende del formato actual de los PDF. Si cambia la estructura de los reportes, puede ser necesario ajustar el extractor.
