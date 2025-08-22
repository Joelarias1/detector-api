import cv2
import numpy as np
from ultralytics import YOLO
from fastapi import FastAPI, UploadFile, File, HTTPException
from PIL import Image
import io
import os
from datetime import datetime

# --- 1. CONFIGURACIÓN Y CARGA DEL MODELO ---
print("Cargando modelo YOLOv8...")
MODELO = YOLO('yolov8s.pt')
# ... (los umbrales y configuraciones se mantienen igual)
UMBRAL_CONFIANZA = 0.55
UMBRAL_BRILLO_PROMEDIO = 100
UMBRAL_PORCENTAJE_GLARE = 0.3
UMBRAL_INTENSIDAD_GLARE = 230
FRAUD_OBJECTS = ["cell phone", "laptop", "tv", "monitor"]

# --- NUEVO: CONFIGURACIÓN PARA GUARDAR PRUEBAS ---
CARPETA_PRUEBAS = "pruebas_recibidas"
# Crea la carpeta para guardar las pruebas si no existe
if not os.path.exists(CARPETA_PRUEBAS):
    os.makedirs(CARPETA_PRUEBAS)
    print(f"Carpeta '{CARPETA_PRUEBAS}' creada para guardar las pruebas.")

print("Modelo cargado exitosamente.")


# --- 2. LA LÓGICA DE ANÁLISIS (Se mantiene igual) ---
def analizar_imagen(imagen_bytes: bytes):
    """
    Recibe los bytes de una imagen, la analiza en busca de pantallas activas
    y devuelve un diccionario con el resultado detallado.
    """
    try:
        imagen_pil = Image.open(io.BytesIO(imagen_bytes))
        frame = cv2.cvtColor(np.array(imagen_pil), cv2.COLOR_RGB2BGR)

        resultados = MODELO(frame, verbose=False, conf=UMBRAL_CONFIANZA)

        respuesta = {
            "es_fraude": False,
            "motivo": "Análisis completado: Objeto legítimo.",
            "detalles": []
        }

        for r in resultados:
            for box in r.boxes:
                nombre_objeto = r.names[int(box.cls)]
                if nombre_objeto in FRAUD_OBJECTS:
                    # ... (la lógica de detección de brillo es la misma)
                    coords = list(map(int, box.xyxy[0]))
                    x1, y1, x2, y2 = coords
                    confianza = box.conf.item()
                    area_objeto_detectado = frame[y1:y2, x1:x2]
                    if area_objeto_detectado.size == 0: continue
                    area_gris = cv2.cvtColor(area_objeto_detectado, cv2.COLOR_BGR2GRAY)
                    brillo_promedio = np.mean(area_gris)
                    _, mascara_glare = cv2.threshold(area_gris, UMBRAL_INTENSIDAD_GLARE, 255, cv2.THRESH_BINARY)
                    pixeles_glare = cv2.countNonZero(mascara_glare)
                    total_pixeles = area_objeto_detectado.shape[0] * area_objeto_detectado.shape[1]
                    porcentaje_glare = (pixeles_glare / total_pixeles) * 100 if total_pixeles > 0 else 0
                    
                    detalle = f"Objeto: '{nombre_objeto}', Conf: {confianza:.2f}, BrilloProm: {brillo_promedio:.2f}, %Glare: {porcentaje_glare:.2f}"
                    respuesta["detalles"].append(detalle)
                    print(f"-> {detalle}")

                    if brillo_promedio > UMBRAL_BRILLO_PROMEDIO or porcentaje_glare > UMBRAL_PORCENTAJE_GLARE:
                        respuesta["es_fraude"] = True
                        respuesta["motivo"] = "Alerta: Pantalla activa detectada."
                        return respuesta
        
        return respuesta

    except Exception as e:
        print(f"[ERROR] Ocurrió un error durante el análisis: {e}")
        raise HTTPException(status_code=500, detail=f"Error interno al procesar la imagen: {e}")


# --- 3. CREACIÓN DE LA APLICACIÓN API ---
app = FastAPI(
    title="API Detector de Fraude de Pantallas",
    description="Sube una imagen para analizar si es una foto de una pantalla activa.",
    version="1.1.0" # Versión actualizada
)


# --- 4. EL ENDPOINT (ACTUALIZADO PARA GUARDAR PRUEBAS) ---
@app.post("/analizar-imagen/")
async def endpoint_analizar_imagen(archivo: UploadFile = File(...), texto_prefijo: str = "proof"):
    """
    Recibe un archivo de imagen, lo procesa, guarda una copia como prueba
    y devuelve un resultado en formato JSON.
    """
    print(f"\nRecibida petición para analizar el archivo: {archivo.filename}")
    
    contenido_imagen = await archivo.read()
    resultado_analisis = analizar_imagen(contenido_imagen)
    
    # --- INICIO DEL NUEVO BLOQUE: GUARDAR IMAGEN COMO PRUEBA ---
    try:
        # 1. Determina el resultado para el nombre del archivo
        resultado_str = "fraude" if resultado_analisis["es_fraude"] else "legitimo"
        
        # 2. Obtiene la fecha y hora actual en un formato para archivos
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # 3. Construye el nombre del archivo con el formato solicitado
        nombre_archivo = f"{texto_prefijo}-{timestamp}-{resultado_str}.jpg"
        ruta_completa = os.path.join(CARPETA_PRUEBAS, nombre_archivo)
        
        # 4. Guarda los bytes de la imagen en el archivo
        with open(ruta_completa, "wb") as f:
            f.write(contenido_imagen)
        
        print(f"✅ Prueba guardada exitosamente en: {ruta_completa}")

    except Exception as e:
        print(f"[ERROR] No se pudo guardar la imagen de prueba: {e}")
    # --- FIN DEL NUEVO BLOQUE ---

    return resultado_analisis