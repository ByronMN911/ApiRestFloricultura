# API REST para Detección y Análisis de Rosas (Computer Vision)
Este proyecto implementa una API REST basada en arquitectura MVC (Modelo-Vista-Controlador) utilizando Flask y Python. El sistema procesa archivos de video para realizar la detección, seguimiento (tracking) y medición de rosas rojas mediante modelos de Deep Learning (YOLOv11) y algoritmos de visión por computadora (OpenCV).

El servicio permite la identificación de objetos únicos, asignación de IDs persistentes y cálculo de diámetro en centímetros mediante factores de conversión de fotogrametría.

# Stack Tecnológico
Lenguaje: Python 3.13.7

Framework Web: Flask

Computer Vision: OpenCV, Ultralytics (YOLOv11)

ORM / Persistencia: SQLAlchemy (SQLite)

Análisis de Datos: Pandas, NumPy

# Requisitos Previos
Antes de iniciar la instalación, asegúrese de cumplir con los siguientes requisitos en el entorno local:

Python 3.10 o superior (no utilizar versiones nuevas ya que son muy inestables).

Git para control de versiones.

Archivo de pesos del modelo entrenado (best.pt).

# Guía de Instalación y Configuración
Siga los pasos detallados a continuación para desplegar el entorno de desarrollo local.

1. Clonación del Repositorio
Obtenga el código fuente desde el repositorio remoto:

git clone https://github.com/ByronMN911/ApiRestFloricultura.git

cd api-rosas-backend

2. Configuración del Entorno Virtual
Es mandatorio aislar las dependencias del proyecto para evitar conflictos, genere el entorno virtual usand el
siguiente comando en la consola dentro de Visual Studio Code (CMD):

python -m venv venv

3. Activación del Entorno
Active el entorno virtual según su sistema operativo:

Windows (PowerShell / CMD): venv\Scripts\activate

Linux / MacOS: source venv/bin/activate

4. Instalación de Dependencias
Instale los paquetes requeridos especificados en el archivo de manifiesto:

pip install -r requirements.txt

5. Integración del Modelo de IA

El sistema requiere el archivo de pesos binario del modelo YOLO para funcionar, por defecto este archivo (best.pt) ya viene incluido en la carpeta weitghts del repositorio, esto fue posible gracias a que pesa menos de 100mb.

En un futuro el modelo YOLO entrenado puede pesar más de 100 MB, por lo tanto Github no permitirá subir ese archivo a menos que paguemos cierta cantidad, la solución por ahora es la siguiente:

1. Crear un directorio llamado weights en la raíz del proyecto.
2. Colocar el archivo best.pt dentro de dicho directorio.
3. Ruta absoluta esperada: ./proyecto_rosas_backend/weights/best.pt

# Despliegue del Servicio
Para iniciar el servidor de desarrollo, ejecute el punto de entrada de la aplicación en un CMD dentro de Visual Studio Code:

python app.py

El servicio estará disponible por defecto en: http://127.0.0.1:5000

# Documentación de la API
A continuación se describen los endpoints disponibles para consumo (actualmente solo 1).

1. Procesamiento de Video

Endpoint: /api/upload_video

Método: POST

Content-Type: multipart/form-data

# Ejemplo de Respuesta (JSON 200 OK)

{
    "csv_url": "/download/report_video_output.csv",
    "message": "Procesamiento exitoso",
    "total_rosas": 15,
    "video_id": 102,
    "video_url": "/download/proc_video_output.mp4"
}

# Arquitectura del Proyecto
La estructura de directorios sigue el patrón de diseño MVC:

app.py: Inicialización de la aplicación, configuración de SQLAlchemy y registro de Blueprints.

controllers/: Lógica de negocio, contiene los controladores para la inferencia de YOLO y procesamiento de imágenes.

models/: Definición de esquemas de base de datos (Entidad Video).

database.py: Instancia de conexión a la base de datos.

uploads/: Almacenamiento temporal para la ingesta de videos crudos.

processed/: Almacenamiento de resultados (videos procesados con bounding boxes y reportes CSV).

weights/: Directorio contenedor para los modelos de IA (best.pt).

# Autoría
Desarrollado por Byron Melo. 
Proyecto de investigación e implementación de algoritmos de visión artificial aplicados a la floricultura.
