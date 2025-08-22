# --- Etapa 1: Imagen Base ---
# Usamos 'bullseye' que es robusta y compatible.
FROM python:3.11-bullseye

# --- Etapa 2: Configurar el Entorno ---
WORKDIR /app

# --- Etapa 3: Instalar Dependencias (Versión Optimizada) ---
# Se añade "&& apt-get clean && rm -rf /var/lib/apt/lists/*" al final.
# Esto limpia los archivos de caché descargados por apt-get,
# reduciendo significativamente el tamaño final de la imagen.
RUN apt-get update && apt-get install -y --no-install-recommends \
    libgl1-mesa-glx \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

# Copiamos el archivo de requerimientos.
COPY requirements.txt .

# Instalamos las librerías de Python.
RUN pip install --no-cache-dir -r requirements.txt

# --- Etapa 4: Copiar el Código de la Aplicación ---
COPY . .

# --- Etapa 5: Ejecutar la API ---
EXPOSE 8000
CMD ["uvicorn", "api:app", "--host", "0.0.0.0", "--port", "8000"]