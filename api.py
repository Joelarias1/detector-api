from fastapi import FastAPI, UploadFile, File, HTTPException
from services.detector_service import DetectorService
from config.settings import API_TITLE, API_DESCRIPTION, API_VERSION, PREFIJO_POR_DEFECTO

# --- INICIALIZACIÓN DEL SERVICIO ---
detector_service = DetectorService()

# --- CREACIÓN DE LA APLICACIÓN API ---
app = FastAPI(
    title=API_TITLE,
    description=API_DESCRIPTION,
    version=API_VERSION
)


# --- ENDPOINT PRINCIPAL ---
@app.post("/analizar-imagen/")
async def endpoint_analizar_imagen(archivo: UploadFile = File(...), texto_prefijo: str = PREFIJO_POR_DEFECTO):
    """
    Recibe un archivo de imagen, lo procesa, guarda una copia como prueba
    y devuelve un resultado en formato JSON.
    """
    print(f"\nRecibida petición para analizar el archivo: {archivo.filename}")
    
    try:
        # Leer contenido de la imagen
        contenido_imagen = await archivo.read()
        
        # Analizar imagen usando el servicio
        resultado_analisis = detector_service.analizar_imagen(contenido_imagen)
        
        # Guardar imagen como prueba
        detector_service.guardar_prueba(
            contenido_imagen, 
            resultado_analisis, 
            texto_prefijo
        )
        
        return resultado_analisis
        
    except Exception as e:
        print(f"[ERROR] Error en el endpoint: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# --- ENDPOINT DE SALUD ---
@app.get("/health")
async def health_check():
    """Endpoint para verificar el estado del servicio"""
    return {
        "status": "healthy",
        "service": API_TITLE,
        "version": API_VERSION
    }