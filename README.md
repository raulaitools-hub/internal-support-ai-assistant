# Asistente de soporte interno con IA

Aplicación full-stack de demostración que ayuda a un equipo de soporte a gestionar consultas internas. Recibe un ticket, busca una guía ficticia, propone una respuesta o recomienda derivar el caso y deja la decisión final en manos de una persona.

El proyecto muestra cómo combinar una interfaz web, una API, un flujo con estado y un modelo de lenguaje para resolver un problema empresarial concreto. La interfaz está disponible en español e inglés.

## ¿Qué problema resuelve?

En una empresa pequeña, muchas consultas de soporte se repiten: problemas de acceso a la VPN, contraseñas olvidadas o solicitudes de instalación de programas. El equipo necesita localizar procedimientos, redactar respuestas y separar estas consultas de incidencias que requieren una revisión especializada.

Este prototipo reúne ese recorrido en una sola aplicación. Sus documentos y consultas son ficticios: está pensado para aprender, evaluar decisiones técnicas y mostrar el funcionamiento en una demostración breve.

## Funcionalidades

- Crear consultas mediante un asunto y una descripción.
- Clasificar la consulta y buscar entre tres guías: acceso a la VPN, restablecimiento de contraseña e instalación de software autorizado.
- Preparar un borrador acompañado de la guía utilizada o recomendar la derivación del caso.
- Revisar, editar y aprobar el borrador, o derivar el ticket a soporte.
- Consultar el estado y el historial de los tickets guardados localmente.
- Cambiar la interfaz entre español e inglés; las consultas escritas y respuestas ya guardadas conservan su idioma original.
- Ejecutar el flujo en modo de demostración sin credenciales o conectar Gemini para comprobar la cobertura y generar borradores.

El botón **Derivar a soporte** registra la decisión en la aplicación; esta versión no envía correos ni crea tickets en servicios externos.

## Cómo funciona

```mermaid
flowchart LR
    A[Consulta] --> B[API FastAPI]
    B --> C[Clasificación y búsqueda por reglas]
    C -->|Caso sensible o sin guía| D[Recomendar derivación]
    C -->|Guía candidata| E{Modo Gemini}
    E -->|Sí| F[Comprobar cobertura con Gemini]
    F -->|Cubierta| G[Generar borrador con Gemini]
    F -->|No cubierta o error| D
    E -->|No: modo demo| H[Preparar respuesta simulada]
    G --> I[Revisión humana]
    H --> I
    D --> I
    I --> J[(Guardar decisión en SQLite)]
```

1. **Recepción y persistencia.** La interfaz envía la consulta a la API, que valida los datos y crea un ticket.
2. **Clasificación y búsqueda.** Un conjunto de reglas identifica algunas solicitudes sensibles o fuera del alcance; para las demás, busca palabras relacionadas con las tres guías disponibles. No se trata de una búsqueda semántica completa.
3. **Comprobación de cobertura.** En modo Gemini, el modelo recibe la consulta y la guía candidata y devuelve una respuesta estructurada sobre si la guía cubre el caso. Si la respuesta no confirma cobertura, señala una incidencia sensible o falla la llamada, se recomienda la revisión humana sin crear un borrador.
4. **Propuesta de respuesta.** En modo Gemini, el modelo redacta un borrador basado en la guía, en el idioma seleccionado al crear el ticket. En modo demo, se presenta una respuesta simulada basada en el texto de la guía; no se llama a un modelo.
5. **Revisión.** Una persona puede editar y aprobar el borrador o derivar el caso. El estado y la decisión se guardan en SQLite. Las respuestas no se envían automáticamente.

La coincidencia de palabras y la comprobación con IA pueden equivocarse. Mostrar una fuente tampoco garantiza que cada afirmación del borrador esté respaldada; el equipo de soporte debe revisarlo.

## Tecnologías

| Componente | Tecnología | Función |
| --- | --- | --- |
| Interfaz | React + TypeScript + Vite | Formularios, historial, revisión e idiomas |
| API | Python + FastAPI | Validación, gestión de tickets e integración con el flujo |
| Orquestación | LangGraph | Pasos, estado y bifurcaciones entre respuesta y derivación |
| Persistencia | SQLite | Almacenamiento local de tickets y decisiones |
| IA opcional | Gemini API | Verificación de cobertura y redacción de borradores |
| Pruebas | pytest | Comprobaciones del backend con datos ficticios |

El flujo es deliberadamente pequeño: LangGraph coordina funciones con responsabilidades concretas; no pretende simular una organización de múltiples agentes autónomos.

## Ejecución local

**Requisitos:** Python 3.11 o superior y Node.js 20 o superior. Los comandos siguientes utilizan PowerShell en Windows y deben ejecutarse desde la carpeta raíz del repositorio.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
npm install --prefix frontend
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

El último comando crea la configuración de ejemplo solo si todavía no existe un archivo `.env`, para evitar sobrescribir credenciales locales.

En una primera terminal:

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8765
```

En otra terminal, desde la misma carpeta:

```powershell
npm run dev --prefix frontend
```

Abre la dirección que indique Vite, normalmente `http://localhost:5173`. La documentación interactiva de la API está en `http://127.0.0.1:8765/docs`.

Si el puerto del backend está ocupado, elige otro y arranca también el frontend con `VITE_API_TARGET` apuntando al puerto correspondiente; por ejemplo, en PowerShell, `$env:VITE_API_TARGET='http://127.0.0.1:8766'` antes de iniciar Vite.

## Configuración del modelo

Por defecto, `.env.example` configura `AI_MODE=demo`. Para usar Gemini, edita tu archivo local `.env`:

```dotenv
AI_MODE=gemini
GEMINI_API_KEY=tu_clave_local
GEMINI_MODEL=gemini-3.5-flash
```

También se reconoce `GOOGLE_API_KEY`. Reinicia el backend después de cambiar la configuración. La disponibilidad del modelo, los límites de cuota y los errores del proveedor dependen de la cuenta y pueden variar. Si falla la verificación, el caso se deriva a revisión; si falla la generación posterior, el ticket pasa a estado de error.

**No subas `.env` ni tus claves al repositorio.** En modo Gemini se envían al proveedor la consulta y la guía candidata: utiliza únicamente datos ficticios para la demostración y revisa las condiciones de tratamiento de datos del proveedor antes de usar información real.

## Recorrido de demostración

1. Crea una consulta con asunto `Error de VPN` y descripción `No puedo conectar por un error de autenticación`.
2. Observa la clasificación, la guía y el borrador; edita la respuesta si lo deseas y apruébala.
3. Crea otra consulta solicitando permisos de administrador y comprueba la recomendación de derivación.
4. Cambia el idioma a inglés y prueba, por ejemplo, `I forgot my password`.

El modo de ejecución se indica en el pie de la aplicación. Para una presentación sin depender de cuota o conexión al modelo, utiliza el modo demo.

## Pruebas y evaluación

```powershell
.\.venv\Scripts\python.exe -m pytest backend/test_main.py -q
npm run build --prefix frontend
```

Las pruebas del backend cubren creación y revisión de tickets, persistencia, derivación, transiciones inválidas, verificación de cobertura y fallos del proveedor. También incluyen ejemplos de consultas en inglés. Las llamadas al proveedor se simulan en las pruebas deterministas.

La carpeta `evaluacion/` contiene conjuntos de consultas ficticias y un ejecutor para comprobar la ruta y la guía esperadas. Por ejemplo:

```powershell
.\.venv\Scripts\python.exe evaluacion/ejecutar.py --mode rules --output evaluacion/mi-resultado.json
```

Los casos existentes ayudaron a detectar y corregir errores de clasificación; al haberse usado para ajustar reglas, **no constituyen una evaluación independiente ni una estimación de rendimiento real**. En una comprobación exploratoria previa con Gemini hubo errores del proveedor y no se obtuvo una muestra suficiente para evaluar de forma fiable el paso de cobertura.

## Límites y posibles evoluciones

- Es un prototipo local sin autenticación, autorización, aislamiento de datos ni protección de una aplicación de producción.
- Las reglas y la búsqueda por palabras clave cubren solo un conjunto reducido de expresiones y pueden seleccionar una guía inadecuada o no detectar un caso sensible.
- El verificador de IA puede fallar, rechazar casos válidos o verse afectado por contenido malicioso; la revisión humana sigue siendo necesaria.
- El procesamiento es síncrono y depende de la disponibilidad y cuota del proveedor cuando se activa Gemini.
- Como siguientes pasos se podrían evaluar alternativas de recuperación con casos independientes, mejorar el diagnóstico de errores y añadir una integración externa concreta si aporta valor al flujo.

## Estructura

```text
backend/       API, flujo, documentos ficticios y pruebas
frontend/      Aplicación React y traducciones
evaluacion/    Casos ficticios y ejecutor de evaluación
.env.example   Plantilla sin credenciales
```

