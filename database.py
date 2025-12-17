# Autor: Byron Melo
# Fecha: 17/12/2025
# Versión: 1.0
# Descripción:
#   Módulo de infraestructura de persistencia.
#   Este archivo se encarga exclusivamente de instanciar el objeto manejador de la base de datos (SQLAlchemy).
#   
#   Decisión de Arquitectura:
#   Se ha separado la instanciación de la base de datos del archivo principal (app.py) para
#   prevenir errores de "Importación Circular". Esto permite que los Modelos importen 'db'
#   sin necesidad de importar la aplicación entera, desacoplando la lógica.

from flask_sqlalchemy import SQLAlchemy

# --- INSTANCIA GLOBAL DE BASE DE DATOS ---

# Inicializamos el objeto SQLAlchemy vacío (sin pasarle la 'app' en el constructor).
#
# Concepto Técnico: Patrón de Inicialización Diferida
# o también conocido como Unbound Extension.
#
# 1. Estado Actual: En este punto, el objeto 'db' existe en memoria pero no sabe nada
#    sobre la configuración de la base de datos ni tiene conexión activa. Es un objeto "no vinculado".
#
# 2. Vinculación Futura: La conexión real se establecerá más tarde en el archivo 'app.py'
#    cuando se llame al método 'db.init_app(app)'.
#
# 3. Utilidad: Este objeto 'db' actuará como un Singleton durante el ciclo de vida de la petición,
#    gestionando el Pool de Conexiones y las sesiones (transacciones) de forma transparente.

db = SQLAlchemy()