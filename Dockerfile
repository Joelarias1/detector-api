# --- Etapa 1: Imagen Base ---
# Usamos una imagen oficial de Python 3.11, que es ligera y moderna.
FROM python:3.11-slim

# --- Etapa 2: Configurar el Entorno ---
# Establecemos el directorio de trabajo dentro del contenedor.
# A partir de aquí, todos los comandos se ejecutan en /app
WORKDIR /app

# --- Etapa 3: Instalar Dependencias ---
# Copiamos solo el archivo de requerimientos primero. Docker es inteligente
# y solo reinstalará si este archivo cambia, haciendo las builds más rápidas.
COPY requirements.txt .

# Instalamos las librerías de Python.
# --no-cache-dir ahorra espacio en la imagen final.
# La primera vez que construyas la imagen, se descargarán los modelos de YOLO.
RUN pip install --no-cache-dir -r requirements.txt

# --- Etapa 4: Copiar el Código de la Aplicación ---
# Copia el resto de los archivos de tu proyecto (como api.py) al contenedor.
COPY . .

# --- Etapa 5: Ejecutar la API ---
# Expone el puerto 8000 para que podamos acceder a la API desde fuera del contenedor.
EXPOSE 8000

# El comando que se ejecutará cuando el contenedor inicie.
# Inicia el servidor Uvicorn y lo hace accesible desde cualquier IP (0.0.0.0).
CMD ["uvicorn", "api:app", "--host", "0.0.0.0", "--port", "8000"]