# Integración R&D con Notion

Este repositorio contiene un script de ejemplo para sincronizar una
estructura de carpetas en OneDrive con bases de datos en Notion.

## Requisitos

- Python 3.9+
- Dependencias: `requests` y `python-dotenv` (`pip install -r requirements.txt`)
- Token de Microsoft Graph con acceso a OneDrive
- Token de Notion y un `page_id` donde se crearán las bases de datos

## Variables de entorno

Antes de ejecutar el script se deben definir:

- `GRAPH_TOKEN`: token de acceso a Microsoft Graph.
- `NOTION_TOKEN`: token de integración de Notion.
- `NOTION_PARENT_PAGE`: identificador de la página principal en Notion
  (por ejemplo la página `R&D_2`).

Puedes copiar el archivo `.env.example` a `.env` y rellenar los valores para
que el script los cargue automáticamente.

### Obtener un token de Microsoft Graph

1. Ingresa a [portal.azure.com](https://portal.azure.com) y registra una
   aplicación (Azure Active Directory → App registrations).
2. Anota el `Application (client) ID` y el `Directory (tenant) ID`.
3. En **Certificates & secrets** crea un *client secret*.
4. Otorga permisos de API `Files.Read.All` y `offline_access` en **API
   permissions**.
5. Genera un token de acceso usando OAuth 2.0 (por ejemplo con el flujo de
   *device code*). Ese valor se utilizará como `GRAPH_TOKEN`.

### Obtener el token de Notion

1. Crea una integración interna en
   [https://www.notion.so/my-integrations](https://www.notion.so/my-integrations)
   y copia el *Internal Integration Token* como `NOTION_TOKEN`.
2. Comparte la página donde quieras crear las bases de datos con la nueva
   integración y copia de la URL el identificador de la página (para
   `NOTION_PARENT_PAGE`).

## Estructura de ejemplo

El directorio `examples/` incluye una estructura mínima de OneDrive para
referencia:

```
examples/R&D_2/
├── DISC_2/EXP-0001-EAP/EXP-0001-EAP.docx
├── FLOT_2/EXP-0002-ABC/EXP-0002-ABC.docx
└── ANAL_2/EXP-0003-XYZ/EXP-0003-XYZ.docx
```

## Ejecución

```bash
cp .env.example .env  # editar los valores primero
pip install -r requirements.txt
python sync_experiments.py
```

El script recorrerá las áreas `DISC_2`, `FLOT_2` y `ANAL_2` dentro de la
carpeta `R&D_2` en OneDrive. Por cada experimento encontrado creará una
fila en la base de datos correspondiente en Notion con el nombre del
experimento, operario, fechas y un enlace al informe.

## Notas

- El script crea automáticamente una base de datos por cada área si no
  existe una con el mismo nombre en la página principal de Notion.
- Las conclusiones del informe no se extraen automáticamente; pueden
  completarse manualmente en Notion.
