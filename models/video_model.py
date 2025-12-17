# Autor: Byron Melo
# Fecha: 17/12/2025
# Versión: 1.0
# Descripción:
#   Define el modelo de datos (Entidad) para la gestión de videos procesados dentro del sistema.
#   Utiliza el patrón ORM de SQLAlchemy para mapear la clase Python 'Video'
#   directamente a la tabla 'videos' en la base de datos.
#   Esta clase es responsable de la estructura, tipos de datos y reglas de integridad para
#   persistir el historial de análisis de rosas.

from datetime import datetime
# Importamos la instancia 'db' desde el módulo database.
# Esta instancia actúa como un Singleton que gestiona la conexión y sesión con la BD.
from database import db 

class Video(db.Model):
    """
    Modelo de Base de Datos que representa un registro de procesamiento de video.
    Hereda de db.Model para adquirir capacidades de persistencia, consultas y gestión de transacciones.
    """
    
    # Definición explícita del nombre de la tabla en la base de datos (SQLite/PostgreSQL/MySQL).
    # Es buena práctica definirlo para evitar nombres automáticos impredecibles.
    __tablename__ = 'videos'

    # --- DEFINICIÓN DE ESQUEMA (COLUMNAS DE LA BDD) ---

    # Identificador único (Primary Key). 
    # Al ser Integer y PK, SQLAlchemy lo configura automáticamente como AUTOINCREMENT.
    id = db.Column(db.Integer, primary_key=True)

    # Almacena el nombre del archivo original subido por el usuario (ej: 'video_rosas_01.mp4').
    # nullable=False impone una restricción de integridad: no se permite guardar un registro sin nombre.
    filename = db.Column(db.String(100), nullable=False)

    # Marca de tiempo (Timestamp) de cuándo se procesó el video.
    # Nota técnica: Se pasa la función `datetime.utcnow` (sin paréntesis) como referencia, 
    # no el valor. Esto asegura que la fecha se calcule dinámicamente en el momento de la inserción (INSERT),
    # no cuando se inicia la aplicación.
    processed_date = db.Column(db.DateTime, default=datetime.utcnow)

    # Almacena el resultado cuantitativo del algoritmo de IA (Total de rosas únicas detectadas).
    rose_count = db.Column(db.Integer, nullable=False)

    # Ruta relativa de almacenamiento del reporte CSV generado.
    # Se define como nullable=True para permitir flexibilidad (ej: si el reporte falla pero el video se guarda).
    report_path = db.Column(db.String(200), nullable=True) 

    # --- MÉTODOS AUXILIARES ---

    def __repr__(self):
        """
        Representación oficial en cadena del objeto.
        Útil para logs y depuración en consola, permite identificar la instancia rápidamente.
        Retorna: <Video nombre_archivo - Rosas: N>
        """
        return f'<Video {self.filename} - Rosas: {self.rose_count}>'

    def to_dict(self):
        """
        Método de Serialización (Data Transfer Object pattern).
        Convierte la instancia del modelo de SQLAlchemy (objeto complejo) a un diccionario de Python (nativo).
        
        Propósito Crítico:
        Las APIs REST envían respuestas en formato JSON. Las librerías JSON estándar no saben
        cómo convertir objetos de base de datos o fechas directamente. Este método prepara los datos
        para ser enviados al Frontend (Angular).
        """
        return {
            'id': self.id,
            'filename': self.filename,
            # isoformat() convierte el objeto datetime a un string estándar ISO 8601 (por ejemplo a "2025-12-17T10:00:00")
            # que es el formato universalmente aceptado por navegadores y frameworks como Angular, ya que este framework
            # lo usaremos en el frontend.
            'processed_date': self.processed_date.isoformat(),
            'rose_count': self.rose_count,
            'report_path': self.report_path
        }