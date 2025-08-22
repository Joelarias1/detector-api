"""
Configuración centralizada para el servicio de detección de fraude
"""

# Configuración del modelo YOLO
YOLO_MODEL = 'yolov8s.pt'

# Umbrales de detección
UMBRAL_CONFIANZA = 0.55
UMBRAL_BRILLO_PROMEDIO = 100
UMBRAL_PORCENTAJE_GLARE = 0.3
UMBRAL_INTENSIDAD_GLARE = 230

# Objetos considerados como sospechosos
FRAUD_OBJECTS = ["cell phone", "laptop", "tv", "monitor"]

# Configuración de archivos
CARPETA_PRUEBAS = "pruebas_recibidas"
PREFIJO_POR_DEFECTO = "proof"

# Configuración de la API
API_TITLE = "API Detector de Fraude de Pantallas"
API_DESCRIPTION = "Sube una imagen para analizar si es una foto de una pantalla activa."
API_VERSION = "1.3.0"

# Configuración de OCR
OCR_LANGUAGES = ['es', 'en']  # Idiomas para EasyOCR

# Configuración de rendimiento
MAX_IMAGE_DIMENSION = 1280  # Dimensión máxima para redimensionar imágenes
