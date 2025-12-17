# Autor: Byron Melo
# Fecha: 17/12/2025
# Versión: 1.0
# Descripción:
#   Punto de entrada principal (Entry Point) y orquestador de la aplicación Flask.
#   
#   Arquitectura:
#   Implementa el patrón de diseño "Application Factory" (Fábrica de Aplicaciones).
#   En lugar de crear la 'app' globalmente, se envuelve en una función `create_app()`.
#   Esto permite crear múltiples instancias de la app con diferentes configuraciones 
#   (ej: una para desarrollo, otra para pruebas unitarias/testing) y evita problemas
#   de referencias circulares.
#
#   Responsabilidades:
#   1. Cargar configuraciones (Config).
#   2. Inicializar extensiones (Base de Datos).
#   3. Registrar rutas y controladores (Blueprints).
#   4. Garantizar la existencia de la infraestructura de carpetas.

import os
from flask import Flask
from database import db  # Importamos la instancia "unbound" (no vinculada) de SQLAlchemy

# Importante: Importamos el modelo Video aunque no lo usemos explícitamente aquí.
# Esto es necesario para que SQLAlchemy "sepa" que existe esta tabla antes de ejecutar create_all().
from models.video_model import Video 

# Importamos el Blueprint (módulo de rutas) del controlador de procesamiento
from controllers.processing_controller import processing_bp
from config import Config

def create_app():
    """
    Constructor de la aplicación (Factory Function).
    Inicializa el núcleo de Flask y ensambla todos los componentes.
    """
    
    # Instanciamos el objeto WSGI de Flask.
    # __name__ le dice a Flask dónde buscar recursos (templates, static files) relativos a este archivo.
    app = Flask(__name__)

    # 

    # --- CARGA DE CONFIGURACIÓN ---
    # Inyección de Dependencias:
    # Leemos la clase 'Config' y cargamos sus atributos en el diccionario interno app.config.
    # Esto separa la lógica de configuración del código de ejecución.
    app.config.from_object(Config)

    # --- VALIDACIÓN DE INFRAESTRUCTURA ---
    # Fail-safe (A prueba de fallos):
    # Antes de arrancar, garantizamos físicamente que las carpetas de trabajo existan.
    # Si no existen, 'os.makedirs' las crea. 'exist_ok=True' evita errores si ya existen.
    # Usamos las rutas definidas en la configuración cargada previamente.
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    os.makedirs(app.config['PROCESSED_FOLDER'], exist_ok=True)

    # --- INICIALIZACIÓN DE EXTENSIONES (BD) ---
    # Vinculamos la instancia de SQLAlchemy (db) con esta instancia específica de la App.
    # Aquí es donde 'db' lee la URI de la base de datos de 'app.config'.
    db.init_app(app)

    # --- GESTIÓN DEL ESQUEMA DE BASE DE DATOS ---
    # App Context (Contexto de Aplicación):
    # Flask necesita "activar" la aplicación momentáneamente para acceder a variables como
    # la conexión a la BD. Sin 'with app.app_context()', db.create_all() fallaría
    # porque no sabría a qué base de datos conectarse.
    with app.app_context():
        # Crea las tablas definidas en los modelos (Video) si no existen en el archivo .db
        db.create_all()
        print(">> Base de datos conectada y tablas verificadas.")

    # --- REGISTRO DE BLUEPRINTS (RUTAS) ---
    # Arquitectura Modular:
    # En lugar de definir rutas aquí, "montamos" el módulo de procesamiento.
    # url_prefix='/api': Todas las rutas de este blueprint tendrán ese prefijo.
    # Ejemplo: /upload_video se convierte automáticamente en /api/upload_video.
    app.register_blueprint(processing_bp, url_prefix='/api')

    # --- RUTAS GLOBALES / HEALTH CHECK ---
    # Endpoint raíz simple para verificar que el servidor está vivo (Health Check).
    # Útil para balanceadores de carga o monitoreo (Ping).
    @app.route('/')
    def home():
        return "API de Conteo de Rosas - Funcionando v1.0"

    # Retornamos la instancia configurada lista para ser ejecutada por un servidor WSGI (Gunicorn) o local.
    return app

# --- BLOQUE DE EJECUCIÓN ---
# Este bloque solo se ejecuta si corremos el archivo directamente (python app.py).
# Si este archivo fuera importado por otro script, este bloque se ignoraría.
if __name__ == '__main__':
    app = create_app()
    # Arrancamos el servidor de desarrollo integrado de Flask.
    # debug=True: Activa el "Hot Reload" (reinicia el server al guardar cambios) y el debugger interactivo.
    # port=5000: Puerto estándar de Flask.
    app.run(debug=True, port=5000)