import cv2
import numpy as np
from ultralytics import YOLO
from PIL import Image
import io
import os
from datetime import datetime
from typing import Dict, List, Any
from config.settings import (
    YOLO_MODEL,
    UMBRAL_CONFIANZA,
    UMBRAL_BRILLO_PROMEDIO,
    UMBRAL_PORCENTAJE_GLARE,
    UMBRAL_INTENSIDAD_GLARE,
    FRAUD_OBJECTS,
    CARPETA_PRUEBAS,
    PREFIJO_POR_DEFECTO
)

class DetectorService:
    """
    Servicio para detectar fraudes en imágenes usando YOLO y análisis de brillo/glare
    """
    
    def __init__(self):
        # Configuración del modelo
        print("Cargando modelo YOLOv8...")
        self.modelo = YOLO(YOLO_MODEL)
        
        # Umbrales de configuración desde settings
        self.umbral_confianza = UMBRAL_CONFIANZA
        self.umbral_brillo_promedio = UMBRAL_BRILLO_PROMEDIO
        self.umbral_porcentaje_glare = UMBRAL_PORCENTAJE_GLARE
        self.umbral_intensidad_glare = UMBRAL_INTENSIDAD_GLARE
        self.fraud_objects = FRAUD_OBJECTS
        
        # Configuración para guardar pruebas
        self.carpeta_pruebas = CARPETA_PRUEBAS
        self._crear_carpeta_pruebas()
        
        print("Modelo cargado exitosamente.")
    
    def _crear_carpeta_pruebas(self):
        """Crea la carpeta para guardar las pruebas si no existe"""
        if not os.path.exists(self.carpeta_pruebas):
            os.makedirs(self.carpeta_pruebas)
            print(f"Carpeta '{self.carpeta_pruebas}' creada para guardar las pruebas.")
    
    def analizar_imagen(self, imagen_bytes: bytes) -> Dict[str, Any]:
        """
        Analiza una imagen en busca de pantallas activas
        
        Args:
            imagen_bytes: Bytes de la imagen a analizar
            
        Returns:
            Dict con el resultado del análisis
        """
        try:
            # Convertir bytes a imagen OpenCV
            imagen_pil = Image.open(io.BytesIO(imagen_bytes))
            frame = cv2.cvtColor(np.array(imagen_pil), cv2.COLOR_RGB2BGR)
            
            # Realizar detección con YOLO
            resultados = self.modelo(frame, verbose=False, conf=self.umbral_confianza)
            
            # Inicializar respuesta
            respuesta = {
                "es_fraude": False,
                "motivo": "Análisis completado: Objeto legítimo.",
                "detalles": []
            }
            
            # Analizar cada detección
            for r in resultados:
                for box in r.boxes:
                    nombre_objeto = r.names[int(box.cls)]
                    
                    if nombre_objeto in self.fraud_objects:
                        resultado_objeto = self._analizar_objeto_sospechoso(
                            frame, box, nombre_objeto
                        )
                        
                        if resultado_objeto:
                            respuesta["detalles"].append(resultado_objeto["detalle"])
                            
                            if resultado_objeto["es_fraude"]:
                                respuesta["es_fraude"] = True
                                respuesta["motivo"] = "Alerta: Pantalla activa detectada."
                                return respuesta
            
            return respuesta
            
        except Exception as e:
            print(f"[ERROR] Ocurrió un error durante el análisis: {e}")
            raise Exception(f"Error interno al procesar la imagen: {e}")
    
    def _analizar_objeto_sospechoso(self, frame: np.ndarray, box, nombre_objeto: str) -> Dict[str, Any]:
        """
        Analiza un objeto sospechoso detectado por YOLO
        
        Args:
            frame: Frame de la imagen
            box: Bounding box del objeto detectado
            nombre_objeto: Nombre del objeto detectado
            
        Returns:
            Dict con el resultado del análisis del objeto
        """
        coords = list(map(int, box.xyxy[0]))
        x1, y1, x2, y2 = coords
        confianza = box.conf.item()
        
        # Extraer área del objeto
        area_objeto_detectado = frame[y1:y2, x1:x2]
        if area_objeto_detectado.size == 0:
            return None
        
        # Convertir a escala de grises para análisis
        area_gris = cv2.cvtColor(area_objeto_detectado, cv2.COLOR_BGR2GRAY)
        
        # Calcular brillo promedio
        brillo_promedio = np.mean(area_gris)
        
        # Calcular porcentaje de glare
        _, mascara_glare = cv2.threshold(
            area_gris, 
            self.umbral_intensidad_glare, 
            255, 
            cv2.THRESH_BINARY
        )
        pixeles_glare = cv2.countNonZero(mascara_glare)
        total_pixeles = area_objeto_detectado.shape[0] * area_objeto_detectado.shape[1]
        porcentaje_glare = (pixeles_glare / total_pixeles) * 100 if total_pixeles > 0 else 0
        
        # Crear detalle del análisis
        detalle = (
            f"Objeto: '{nombre_objeto}', "
            f"Conf: {confianza:.2f}, "
            f"BrilloProm: {brillo_promedio:.2f}, "
            f"%Glare: {porcentaje_glare:.2f}"
        )
        
        print(f"-> {detalle}")
        
        # Determinar si es fraude
        es_fraude = (
            brillo_promedio > self.umbral_brillo_promedio or 
            porcentaje_glare > self.umbral_porcentaje_glare
        )
        
        return {
            "detalle": detalle,
            "es_fraude": es_fraude,
            "brillo_promedio": brillo_promedio,
            "porcentaje_glare": porcentaje_glare,
            "confianza": confianza
        }
    
    def guardar_prueba(self, imagen_bytes: bytes, resultado_analisis: Dict[str, Any], 
                      texto_prefijo: str = "proof") -> str:
        """
        Guarda la imagen como prueba con el resultado del análisis
        
        Args:
            imagen_bytes: Bytes de la imagen
            resultado_analisis: Resultado del análisis
            texto_prefijo: Prefijo para el nombre del archivo
            
        Returns:
            Ruta del archivo guardado
        """
        try:
            # Determinar el resultado para el nombre del archivo
            resultado_str = "fraude" if resultado_analisis["es_fraude"] else "legitimo"
            
            # Obtener timestamp
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            
            # Construir nombre del archivo
            nombre_archivo = f"{texto_prefijo}-{timestamp}-{resultado_str}.jpg"
            ruta_completa = os.path.join(self.carpeta_pruebas, nombre_archivo)
            
            # Guardar imagen
            with open(ruta_completa, "wb") as f:
                f.write(imagen_bytes)
            
            print(f"✅ Prueba guardada exitosamente en: {ruta_completa}")
            return ruta_completa
            
        except Exception as e:
            print(f"[ERROR] No se pudo guardar la imagen de prueba: {e}")
            raise Exception(f"Error al guardar la imagen de prueba: {e}")
