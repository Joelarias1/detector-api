# API Detector de Fraude de Pantallas

API para detectar fraudes en imágenes usando YOLO, análisis de brillo/glare y OCR para validación de contenido con optimizaciones de rendimiento.

## Estructura del Proyecto

```
detector-api/
├── api.py                 # API principal con FastAPI
├── services/
│   ├── __init__.py
│   └── detector_service.py # Lógica de detección de fraude
├── config/
│   ├── __init__.py
│   └── settings.py        # Configuración centralizada
├── uploads/               # Carpeta para archivos subidos
├── pruebas_recibidas/     # Carpeta para guardar pruebas
├── requirements.txt       # Dependencias del proyecto
└── README.md             # Este archivo
```

## Arquitectura

### Separación de Responsabilidades

1. **`api.py`**: 
   - Maneja las peticiones HTTP
   - Valida archivos subidos
   - Coordina el flujo de trabajo
   - Maneja errores HTTP

2. **`services/detector_service.py`**:
   - Contiene toda la lógica de detección
   - Maneja el modelo YOLO
   - Realiza análisis OCR de segundo nivel
   - Analiza imágenes
   - Guarda pruebas

3. **`config/settings.py`**:
   - Configuración centralizada
   - Parámetros del modelo
   - Umbrales de detección
   - Configuración de la API

## Instalación

1. **Activar entorno virtual:**
   ```bash
   source venv/bin/activate
   ```

2. **Instalar dependencias:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Ejecutar la API:**
   ```bash
   uvicorn api:app --reload
   ```

## Uso

### Endpoint Principal
- **POST** `/analizar-imagen/`
- **Parámetros:**
  - `archivo`: Archivo de imagen (requerido)
  - `texto_prefijo`: Prefijo para el nombre del archivo (opcional, default: "proof")

### Endpoint de Salud
- **GET** `/health`
- Verifica el estado del servicio

### Ejemplo de Uso

```bash
curl -X POST "http://localhost:8000/analizar-imagen/" \
     -H "accept: application/json" \
     -H "Content-Type: multipart/form-data" \
     -F "archivo=@imagen.jpg" \
     -F "texto_prefijo=test"
```

## Configuración

Puedes modificar los parámetros en `config/settings.py`:

- **Modelo YOLO**: `YOLO_MODEL = 'yolov8s.pt'`
- **Umbral de confianza**: `UMBRAL_CONFIANZA = 0.55`
- **Umbral de brillo**: `UMBRAL_BRILLO_PROMEDIO = 100`
- **Objetos sospechosos**: `FRAUD_OBJECTS = ["cell phone", "laptop", "tv", "monitor"]`
- **Idiomas OCR**: `OCR_LANGUAGES = ['es', 'en']`
- **Dimensión máxima**: `MAX_IMAGE_DIMENSION = 1280`

## Funcionalidades

### Análisis de Dos Niveles

1. **Primer Nivel - Detección de Objetos**:
   - **Cualquier objeto sospechoso = Fraude inmediato**
   - Detecta smartphones, laptops, TVs, monitores
   - Analiza brillo promedio y reflejos
   - Determina si es una pantalla activa

2. **Segundo Nivel - Análisis OCR**:
   - Si se detecta una pantalla activa, realiza OCR
   - Extrae y valida texto del contenido
   - Detecta fraudes más sofisticados (pantallas sin texto legible)

### Lógica de Detección Mejorada

- **Presencia de objeto sospechoso**: Fraude automático
- **Pantalla activa**: Análisis adicional con OCR
- **Motivos específicos**:
  - Alto brillo + reflejos
  - Solo alto brillo (pantalla encendida)
  - Solo reflejos significativos
  - Pantalla apagada o bajo brillo

### Optimizaciones de Rendimiento

1. **Redimensionamiento Automático**:
   - Imágenes grandes se redimensionan automáticamente
   - Mejora significativa en velocidad de procesamiento
   - Mantiene la calidad de detección

2. **Análisis Granular**:
   - Motivos específicos de fraude (brillo alto vs reflejos)
   - Análisis completo de todos los objetos detectados
   - Respuestas más detalladas y precisas

## Ventajas de esta Estructura

1. **Separación de responsabilidades**: API y lógica de negocio separadas
2. **Configuración centralizada**: Fácil modificación de parámetros
3. **Reutilización**: El servicio puede usarse en otros contextos
4. **Mantenibilidad**: Código más organizado y fácil de mantener
5. **Testabilidad**: Cada componente puede probarse independientemente
