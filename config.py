# Autor: Byron Melo
# Fecha: 17/12/2025
# Versión: 1.0
# Descripción:
#   Módulo de configuración centralizada de la aplicación.
#   Implementa el patrón de diseño de configuración basada en Clases.
#   Este archivo agrupa todas las variables de entorno, rutas del sistema de archivos
#   y parámetros de conexión a base de datos en un solo lugar (Single Source of Truth).
#   
#   Ventaja Arquitectónica:
#   Permite modificar el comportamiento de la infraestructura (ej: cambiar de SQLite a PostgreSQL)
#   sin tocar el código fuente de los controladores o la lógica de negocio.

import os

class Config:
    """
    Clase contenedora de la configuración base.
    Flask leerá los atributos de clase (escritos en MAYÚSCULAS) y los inyectará
    automáticamente en el contexto de la aplicación (app.config).
    """

    # --- DEFINICIÓN DE RUTAS BASE (PORTABILIDAD) ---
    
    # Calculamos la ruta absoluta del directorio raíz del proyecto dinámicamente.
    # __file__: Es una variable especial de Python que contiene la ruta de ESTE archivo.
    # os.path.abspath: Convierte rutas relativas en absolutas (por ejemplo: C:/Users/Byron/Proyecto...).
    # Importancia: Esto garantiza que el código funcione independientemente de en qué carpeta
    # o sistema operativo (Windows/Linux) se ejecute.
    
    BASE_DIR = os.path.abspath(os.path.dirname(__file__))

    # --- CONFIGURACIÓN DE BASE DE DATOS (SQLAlchemy) ---
    
    # Connection String (Cadena de Conexión):
    # Especifica el protocolo (sqlite:///) y la ubicación del archivo.
    # Usamos os.path.join para concatenar rutas de forma segura, respetando los separadores
    # del sistema operativo ('/' en Linux, '\' en Windows).
    
    SQLALCHEMY_DATABASE_URI = 'sqlite:///' + os.path.join(BASE_DIR, 'rosas.db')
    
    # Flag de Optimización:
    # SQLAlchemy tiene su propio sistema de eventos para detectar cambios en objetos.
    # Si se deja en True, consume memoria adicional (overhead) significativa.
    # Se establece en False porque Flask-SQLAlchemy ya maneja lo necesario y para mejorar el rendimiento.
    
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # --- CONFIGURACIÓN DE ALMACENAMIENTO DE ARCHIVOS ---
    
    # Centralizamos las rutas de almacenamiento.
    # Evitamos el "Hardcoding" (escribir rutas a mano) en los controladores.
    # Si mañana decidimos cambiar el nombre de la carpeta 'uploads' a 'videos_in',
    # solo cambiamos esta línea y todo el sistema se actualiza.
    
    UPLOAD_FOLDER = os.path.join(BASE_DIR, 'uploads')
    PROCESSED_FOLDER = os.path.join(BASE_DIR, 'processed')