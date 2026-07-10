FROM python:3.12

# Dependencias del sistema (necesarias para OpenCV y Panda3D)
RUN apt-get update && apt-get install -y \
    libgl1 \
    libglib2.0-0 \
    libsm6 \
    libxext6 \
    libxrender-dev \
    graphviz \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Copiamos primero requirements (mejor uso de cache)
COPY requirements_clean.txt .
RUN pip install --no-cache-dir -r requirements_clean.txt

# Copiamos todo el proyecto
COPY . .

# Exponer puerto del servidor TCP
EXPOSE 5050

# Ejecutar tu archivo principal
CMD ["python", "entorno3DPandas.py"]