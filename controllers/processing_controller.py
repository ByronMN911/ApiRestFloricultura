# Autor: Byron Melo
# Fecha: 17/12/2025
# Versión: 1.0
# Descripción:
#   Controlador principal para la lógica de Negocio y Visión Artificial.
#   Este módulo implementa el patrón Blueprint de Flask para modularizar la API.
#   
#   Responsabilidades:
#   1. Orquestación del flujo de entrada/salida de archivos de video.
#   2. Ejecución del motor de inferencia YOLOv11 (Tracking).
#   3. Implementación de algoritmos de post-procesamiento (Mapeo de IDs, Cálculos geométricos).
#   4. Generación de reportes (CSV) y renderizado de video con telemetría (Visualización).
#   5. Interacción con la capa de persistencia (Base de Datos).

import os
import cv2
import pandas as pd
import numpy as np
from ultralytics import YOLO
from flask import Blueprint, request, jsonify, current_app
from werkzeug.utils import secure_filename
from database import db
from models.video_model import Video

# Definición del Blueprint.
# Permite agrupar rutas bajo un mismo espacio de nombres (namespace).
# Esto facilita la escalabilidad si luego agregamos más controladores.
processing_bp = Blueprint('processing_bp', __name__)

# --- CONSTANTES DE CALIBRACIÓN Y CONFIGURACIÓN ---
# Umbral de confianza: Solo se consideran detecciones con >78% de probabilidad.
# Un valor más bajo aumenta falsos positivos; uno más alto pierde rosas reales.
MIN_CONFIDENCE = 0.78  
# Resolución de inferencia: 960px. Ajustado para balancear velocidad vs precisión.
IMG_SIZE = 960

# Factores de conversión Píxel-a-Centímetro (Fotogrametría).
# Estos valores deben ser calibrados físicamente según la distancia focal de la cámara.
RATIO_PX_CM_15 = 85/1 # Escala a 15cm de distancia
RATIO_PX_CM_25 = 55/1 # Escala a 25cm de distancia

# Lista blanca de extensiones para prevenir subida de scripts maliciosos.
ALLOWED_EXTENSIONS = {'mp4', 'avi', 'mov'}

def allowed_file(filename):
    """Valida la extensión del archivo mediante split de cadenas."""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# --- MOTOR DE PROCESAMIENTO DE VIDEO (CORE) ---
def process_video_logic(input_path, output_path, csv_path, model_path):
    """
    Ejecuta el pipeline de visión por computadora sobre el video.
    
    Args:
        input_path (str): Ruta absoluta del video fuente.
        output_path (str): Ruta donde se escribirá el video procesado.
        csv_path (str): Ruta para el reporte de datos.
        model_path (str): Ruta del archivo de pesos (.pt).
        
    Returns:
        int: Cantidad total de rosas únicas detectadas.
        -1: Código de error en caso de fallo crítico.
    """
    
    # 1. Carga del Modelo (Inferencia)
    # Verificación defensiva de la existencia del archivo de pesos.
    if not os.path.exists(model_path):
        print(f"Error Crítico: No se encuentra el modelo en {model_path}")
        return -1
        
    print(f"Iniciando carga del modelo YOLO: {model_path}")
    model_p = YOLO(model_path)

    # 2. Inicialización del Stream de Video
    video = cv2.VideoCapture(input_path)
    if not video.isOpened():
        print("Error I/O: No se pudo abrir el stream de video.")
        return -1

    # Extracción de metadatos del video original para replicarlos en la salida.
    width = int(video.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(video.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = int(video.get(cv2.CAP_PROP_FPS))
    
    # Fallback: Si el video no tiene metadata de FPS, asumimos 30 para evitar divisiones por cero.
    if fps == 0: fps = 30 
    
    # Configuración del Codec de Compresión (mp4v es estándar y compatible con HTML5).
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    out = cv2.VideoWriter(output_path, fourcc, fps, (width, height))

    # --- GESTIÓN DE ESTADO (STATE MANAGEMENT) ---
    # YOLO asigna IDs no secuenciales y a veces reutiliza números. 
    # Creamos nuestro propio sistema de mapeo para garantizar IDs limpios (1, 2, 3...).
    id_mapping = {}         # Mapa {ID_YOLO -> ID_NUESTRO}
    next_sequential_id = 1  # Contador incremental
    
    # Almacén de datos en memoria RAM para estadísticas finales.
    roses_data = {}         # Estructura: {id: {diametro_max, frames, ...}}
    frame_idx = 0

    print(">> Pipeline de procesamiento iniciado...")

    # Bucle de lectura Frame a Frame
    while True:
        ret, frame = video.read()
        if not ret:
            break # Fin del stream (EOF)

        frame_idx += 1

        # A. TRACKING (Rastreo de Objetos)
        # persist=True: Instruye a YOLO a usar filtro de Kalman para recordar objetos entre frames.
        # verbose=False: Silencia los logs de consola de YOLO para no saturar el servidor.
        results = model_p.track(frame, persist=True, conf=MIN_CONFIDENCE, imgsz=IMG_SIZE, verbose=False)
        boxes = results[0].boxes

        # Verificamos si hay detecciones válidas con ID asignado (Tracking exitoso)
        if boxes.id is not None:
            # Transferencia de Tensores (GPU) a Numpy Arrays (CPU) para manipulación.
            det_boxes = boxes.xyxy.cpu().numpy().astype(int)
            track_ids_yolo = boxes.id.int().cpu().tolist()

            for box, yolo_id in zip(det_boxes, track_ids_yolo):
                
                # B. Lógica de Mapeo de IDs (Normalización)
                if yolo_id not in id_mapping:
                    id_mapping[yolo_id] = next_sequential_id
                    next_sequential_id += 1
                
                my_id = id_mapping[yolo_id]

                # C. Cálculos Geométricos
                x1, y1, x2, y2 = box
                w_box = x2 - x1
                h_box = y2 - y1
                
                # Cálculo del centroide y radio promedio
                center_x = int(x1 + (w_box / 2))
                center_y = int(y1 + (h_box / 2))
                radius = max(w_box, h_box) / 2.0

                # D. Fotogrametría (Conversión Px -> Cm)
                # Se calculan ambas referencias, pero se utiliza la de 25cm para el registro.
                diam15 = 2 * (radius / RATIO_PX_CM_15)
                diam25 = 2 * (radius / RATIO_PX_CM_25)
                current_diam_cm = diam25

                # E. Actualización de Estadísticas (Upsert logic)
                if my_id not in roses_data:
                    # Nuevo registro
                    roses_data[my_id] = {
                        'id_rosa': my_id,
                        'diametro_max_cm': current_diam_cm,
                        'frames_aparecidos': 1,
                        'frame_inicial': frame_idx
                    }
                else:
                    # Actualización de registro existente
                    roses_data[my_id]['frames_aparecidos'] += 1
                    # Algoritmo de Máximos: Guardamos siempre la mejor medida capturada 
                    # (cuando la rosa está más cerca o mejor enfocada).
                    if current_diam_cm > roses_data[my_id]['diametro_max_cm']:
                        roses_data[my_id]['diametro_max_cm'] = current_diam_cm

                # F. Renderizado (Visualización / Overlay)
                # Dibujado de primitivas gráficas sobre el frame original.
                cv2.circle(frame, (center_x, center_y), int(radius), (255, 200, 0), 2)
                
                # Etiqueta de ID con fondo para contraste
                label_text = f"ID:{my_id}"
                (w_text, h_text), _ = cv2.getTextSize(label_text, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 1)
                cv2.rectangle(frame, (x1, y1 - 25), (x1 + w_text + 10, y1), (255, 200, 0), -1)
                cv2.putText(frame, label_text, (x1 + 5, y1 - 5), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 2)

                # Etiqueta de Medición con efecto de borde (Stroke)
                medida_text = f"D: {roses_data[my_id]['diametro_max_cm']:.2f}cm"
                cv2.putText(frame, medida_text, (x2 + 5, y1 + 20), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 3) # Sombra
                cv2.putText(frame, medida_text, (x2 + 5, y1 + 20), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1) # Texto

        # G. HUD (Heads-Up Display)
        # Panel informativo flotante en la esquina superior izquierda.
        count_text = f"Rosas: {len(roses_data)}"
        cv2.rectangle(frame, (10, 10), (220, 60), (0, 0, 0), -1)
        cv2.rectangle(frame, (10, 10), (220, 60), (255, 255, 255), 2)
        cv2.putText(frame, count_text, (25, 45), cv2.FONT_HERSHEY_DUPLEX, 1.0, (255, 255, 255), 2)

        # Escritura del frame procesado al buffer de salida
        out.write(frame)

    # 3. Finalización y Limpieza de Recursos
    video.release()
    out.release()

    # 4. Generación de Reporte CSV
    if roses_data:
        # Convertimos el diccionario a Lista -> DataFrame
        lista_rosas = list(roses_data.values())
        df = pd.DataFrame(lista_rosas)
        df = df.sort_values(by='id_rosa')
        df.to_csv(csv_path, index=False)
    else:
        # Manejo de caso vacío (Edge Case): Generar estructura vacía para no romper el cliente
        pd.DataFrame(columns=['id_rosa', 'diametro_max_cm']).to_csv(csv_path, index=False)

    return len(roses_data)

# --- ENDPOINT API REST ---
@processing_bp.route('/upload_video', methods=['POST'])
def upload_video():
    """
    Endpoint transaccional para la carga y procesamiento de video.
    Orquesta la subida, procesamiento y persistencia.
    """
    
    # 1. Validación de la Petición HTTP
    if 'file' not in request.files:
        return jsonify({'error': 'Payload inválido: No se encontró el archivo'}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'Nombre de archivo vacío'}), 400
        
    if file and allowed_file(file.filename):
        # 2. Sanitización y Almacenamiento (Seguridad)
        # secure_filename elimina caracteres peligrosos (ej: ../../hack.sh)
        filename = secure_filename(file.filename)
        # current_app permite acceder a la configuración global desde este blueprint
        input_path = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
        file.save(input_path)

        # 3. Definición de Rutas de Salida
        processed_filename = "proc_" + filename
        csv_filename = "report_" + filename.rsplit('.', 1)[0] + ".csv"
        
        output_video_path = os.path.join(current_app.config['PROCESSED_FOLDER'], processed_filename)
        output_csv_path = os.path.join(current_app.config['PROCESSED_FOLDER'], csv_filename)
        
        # Ruta dinámica del modelo (Best Practice: No usar rutas absolutas hardcodeadas)
        model_path = os.path.join(os.getcwd(), 'weights', 'best.pt')

        # 4. Ejecución del Core de IA
        try:
            total_rosas = process_video_logic(input_path, output_video_path, output_csv_path, model_path)
            
            # Verificación de fallo interno en la función lógica
            if total_rosas == -1:
                return jsonify({'error': 'Error interno en el motor de IA'}), 500

            # 5. Persistencia en Base de Datos (Transacción)
            nuevo_video = Video(
                filename=filename,
                rose_count=total_rosas,
                report_path=csv_filename # Guardamos referencia relativa
            )
            db.session.add(nuevo_video)
            db.session.commit() # Commit final: Guarda cambios en SQLite

            # 6. Respuesta al Cliente (DTO)
            return jsonify({
                'message': 'Procesamiento exitoso',
                'video_id': nuevo_video.id,
                'total_rosas': total_rosas,
                'csv_url': f"/download/{csv_filename}", 
                'video_url': f"/download/{processed_filename}"
            }), 200

        except Exception as e:
            # Captura global de excepciones para evitar caídas del servidor (Crash)
            print(f"Excepción no controlada: {e}")
            return jsonify({'error': str(e)}), 500

    return jsonify({'error': 'Tipo de archivo no permitido (Solo MP4/AVI/MOV)'}), 400