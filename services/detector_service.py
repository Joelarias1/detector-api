import cv2
import numpy as np
from ultralytics import YOLO
from PIL import Image
import io
import os
from datetime import datetime
from typing import Dict, List, Any
import easyocr
from config.settings import (
    YOLO_MODEL,
    UMBRAL_CONFIANZA,
    UMBRAL_BRILLO_PROMEDIO,
    UMBRAL_PORCENTAJE_GLARE,
    UMBRAL_INTENSIDAD_GLARE,
    FRAUD_OBJECTS,
    CARPETA_PRUEBAS,
    PREFIJO_POR_DEFECTO,
    OCR_LANGUAGES,
    MAX_IMAGE_DIMENSION
)

class DetectorService:
    """
    Servicio para detectar fraudes en imágenes usando YOLO y análisis de brillo/glare
    """
    
    def __init__(self):
        # Configuración del modelo YOLO
        print("Cargando modelo YOLOv8...")
        self.modelo = YOLO(YOLO_MODEL)
        
        # NUEVO: Inicializa el lector de OCR
        print("Cargando modelo de OCR (EasyOCR)...")
        self.lector_ocr = easyocr.Reader(OCR_LANGUAGES)
        
        # Umbrales de configuración desde settings
        self.umbral_confianza = UMBRAL_CONFIANZA
        self.umbral_brillo_promedio = UMBRAL_BRILLO_PROMEDIO
        self.umbral_porcentaje_glare = UMBRAL_PORCENTAJE_GLARE
        self.umbral_intensidad_glare = UMBRAL_INTENSIDAD_GLARE
        self.fraud_objects = FRAUD_OBJECTS
        
        # Configuración para guardar pruebas
        self.carpeta_pruebas = CARPETA_PRUEBAS
        self._crear_carpeta_pruebas()
        
        # Configuración de rendimiento
        self.max_image_dimension = MAX_IMAGE_DIMENSION
        
        print("Todos los modelos cargados exitosamente.")
    
    def _crear_carpeta_pruebas(self):
        """Crea la carpeta para guardar las pruebas si no existe"""
        if not os.path.exists(self.carpeta_pruebas):
            os.makedirs(self.carpeta_pruebas)
            print(f"Carpeta '{self.carpeta_pruebas}' creada para guardar las pruebas.")
    
    def _redimensionar_imagen(self, frame: np.ndarray, max_dim: int = None) -> np.ndarray:
        """
        MEJORA DE RENDIMIENTO: Redimensiona la imagen si supera una dimensión máxima.
        """
        if max_dim is None:
            max_dim = self.max_image_dimension
            
        h, w, _ = frame.shape
        if h > max_dim or w > max_dim:
            escala = max_dim / max(h, w)
            nuevo_w, nuevo_h = int(w * escala), int(h * escala)
            print(f"-> Redimensionando imagen de {w}x{h} a {nuevo_w}x{nuevo_h}")
            return cv2.resize(frame, (nuevo_w, nuevo_h), interpolation=cv2.INTER_AREA)
        return frame
    
    def analizar_imagen(self, imagen_bytes: bytes) -> Dict[str, Any]:
        """
        Analiza una imagen en busca de pantallas activas con OCR
        
        Args:
            imagen_bytes: Bytes de la imagen a analizar
            
        Returns:
            Dict con el resultado del análisis
        """
        try:
            # Convertir bytes a imagen OpenCV
            imagen_pil = Image.open(io.BytesIO(imagen_bytes))
            frame = cv2.cvtColor(np.array(imagen_pil), cv2.COLOR_RGB2BGR)
            
            # MEJORA: Aplicar redimensionamiento para optimizar
            frame = self._redimensionar_imagen(frame)
            
            # Realizar detección con YOLO
            resultados = self.modelo(frame, verbose=False, conf=self.umbral_confianza)
            
            # Inicializar respuesta
            respuesta = {
                "es_fraude": False,
                "motivo": "Análisis completado: Objeto legítimo.",
                "objetos_detectados": []  # Cambiamos 'detalles' por una lista más estructurada
            }
            
            for r in resultados:
                for box in r.boxes:
                    nombre_objeto = r.names[int(box.cls)]
                    
                    if nombre_objeto in self.fraud_objects:
                        # La simple presencia de un teléfono ya es fraude.
                        respuesta["es_fraude"] = True
                        
                        resultado_objeto = self._analizar_objeto_sospechoso(frame, box, nombre_objeto)
                        
                        if resultado_objeto:
                            # Actualizamos el motivo principal con la evidencia encontrada
                            respuesta["motivo"] = resultado_objeto["motivo_deteccion"]
                            
                            if resultado_objeto["es_pantalla_activa"]:
                                area_objeto = frame[
                                    resultado_objeto["coords"][1]:resultado_objeto["coords"][3], 
                                    resultado_objeto["coords"][0]:resultado_objeto["coords"][2]
                                ]
                                resultado_ocr = self._analizar_texto_con_ocr(area_objeto)
                                resultado_objeto["analisis_contenido"] = resultado_ocr
                                if resultado_ocr["texto_detectado"]:
                                    respuesta["motivo"] += " y texto legible."
                                else:
                                    respuesta["motivo"] += " pero sin texto claro."

                            respuesta["objetos_detectados"].append(resultado_objeto)
            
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
        
        # --- LÓGICA MEJORADA PARA DETERMINAR EL ESTADO DE LA PANTALLA ---
        es_pantalla_activa = False
        motivo_deteccion = f"Alerta: Se detectó un '{nombre_objeto}'."  # Motivo base

        # Comprobamos las condiciones de una pantalla activa
        tiene_brillo_alto = brillo_promedio > self.umbral_brillo_promedio
        tiene_reflejos = porcentaje_glare > self.umbral_porcentaje_glare

        if tiene_brillo_alto and tiene_reflejos:
            es_pantalla_activa = True
            motivo_deteccion = f"Alerta: Se detectó un '{nombre_objeto}' con alto brillo y reflejos."
        elif tiene_brillo_alto:
            es_pantalla_activa = True
            motivo_deteccion = f"Alerta: Se detectó un '{nombre_objeto}' con alto brillo (pantalla encendida)."
        elif tiene_reflejos:
            es_pantalla_activa = True
            motivo_deteccion = f"Alerta: Se detectó un '{nombre_objeto}' con reflejos significativos."
        else:
            motivo_deteccion = f"Alerta: Se detectó un '{nombre_objeto}' (pantalla apagada o con bajo brillo)."

        return {
            "tipo_objeto": nombre_objeto,
            "confianza_deteccion": round(confianza, 2),
            "es_pantalla_activa": es_pantalla_activa,
            "motivo_deteccion": motivo_deteccion,  # <-- Nuevo campo más específico
            "analisis_pantalla": {
                "brillo_promedio": round(brillo_promedio, 2),
                "porcentaje_reflejos": round(porcentaje_glare, 2)
            },
            "coords": coords
        }
    
    def _analizar_texto_con_ocr(self, area_objeto: np.ndarray) -> Dict[str, Any]:
        """
        Realiza OCR en el área de un objeto detectado para validar contenido.
        
        Args:
            area_objeto: Área de la imagen donde se detectó el objeto
            
        Returns:
            Dict con el resultado del análisis OCR
        """
        print("-> Realizando análisis OCR de segundo nivel...")
        
        print("-> Realizando análisis OCR...")
        area_rgb = cv2.cvtColor(area_objeto, cv2.COLOR_BGR2RGB)
        resultados_ocr = self.lector_ocr.readtext(area_rgb)
        
        texto_detectado = [resultado[1] for resultado in resultados_ocr]
        confianza_promedio = np.mean([resultado[2] for resultado in resultados_ocr]) if texto_detectado else 0
        
        print(f"-> OCR encontró texto: {texto_detectado if texto_detectado else 'Ninguno'}")

        return {
            "texto_detectado": texto_detectado,
            "cantidad_bloques_texto": len(texto_detectado),
            "confianza_ocr_promedio": round(confianza_promedio, 2)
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
