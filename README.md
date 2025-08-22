# API Detector de Fraude de Pantallas

API para detectar fraudes en imágenes usando YOLO y análisis de brillo/glare.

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

## Ventajas de esta Estructura

1. **Separación de responsabilidades**: API y lógica de negocio separadas
2. **Configuración centralizada**: Fácil modificación de parámetros
3. **Reutilización**: El servicio puede usarse en otros contextos
4. **Mantenibilidad**: Código más organizado y fácil de mantener
5. **Testabilidad**: Cada componente puede probarse independientemente
