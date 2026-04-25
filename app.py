import os
import mysql.connector
from mysql.connector import Error
import base64
import numpy as np
import cv2
import json
import io
from PIL import Image
from flask import Flask, request, jsonify, send_from_directory

app = Flask(__name__, static_folder='.', static_url_path='')

try:
    import face_recognition
except Exception as e:
    import traceback
    print("WARNING: face_recognition not found. Make sure dlib and face_recognition are installed.")
    traceback.print_exc()
    face_recognition = None

# Configuración de base de datos XAMPP MySQL
DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': '',
    'database': 'sacp_db'
}

def get_db_connection():
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
        if conn.is_connected():
            return conn
    except Error as e:
        print(f"Error conectando a MySQL: {e}")
    return None

@app.route('/')
def index():
    return app.send_static_file('index.html')

@app.route('/<path:path>')
def serve_static(path):
    return app.send_static_file(path)

@app.route('/api/extract_face', methods=['POST'])
def extract_face():
    if not face_recognition:
        return jsonify({'error': 'face_recognition module is not installed.'}), 500

    data = request.json
    if not data or 'image' not in data:
        return jsonify({'error': 'No image provided'}), 400

    try:
        encoded_data = data['image'].split(',')[1] if ',' in data['image'] else data['image']
        image_data = base64.b64decode(encoded_data)
        try:
            image = Image.open(io.BytesIO(image_data))
            rgb_img = np.array(image.convert('RGB'), dtype=np.uint8)
            rgb_img = np.ascontiguousarray(rgb_img)
            with open('debug_log.txt', 'a') as f:
                f.write(f"shape: {rgb_img.shape}, dtype: {rgb_img.dtype}, contig: {rgb_img.flags['C_CONTIGUOUS']}\\n")
        except Exception as e:
            return jsonify({'error': 'Failed to decode image.'}), 400
        
        try:
            face_locations = face_recognition.face_locations(rgb_img)
        except Exception as e:
            with open('debug_log.txt', 'a') as f:
                f.write(f"face_locations threw: {e}\\n")
            raise e
        
        if not face_locations:
            return jsonify({'error': 'No face detected in the image.'}), 400

        face_encodings = face_recognition.face_encodings(rgb_img, face_locations)
        if not face_encodings:
            return jsonify({'error': 'Could not extract facial features.'}), 400

        vector = face_encodings[0].tolist()
        return jsonify({'message': 'Success', 'vector': vector})
    
    except Exception as e:
        debug_info = "unknown"
        try:
            debug_info = f"shape={rgb_img.shape}, dtype={rgb_img.dtype}, contig={rgb_img.flags['C_CONTIGUOUS']}"
        except Exception:
            pass
        print(f"Error during extraction: {e} | {debug_info}")
        return jsonify({'error': f"{str(e)} | {debug_info}"}), 500

@app.route('/api/register', methods=['POST'])
def register_person():
    data = request.json
    print("Datos recibidos:", data)
    
    required_fields = ['nombre_completo', 'tipo_persona', 'vector_facial']
    for field in required_fields:
        if field not in data:
            return jsonify({'error': f'Missing required field: {field}'}), 400

    nombre = data['nombre_completo']
    tipo = data['tipo_persona']
    vector_json = json.dumps(data['vector_facial'])
    
    # Optional fields mapping
    id_casa = data.get('id_casa')
    if id_casa == '': id_casa = None
    
    # If the user is creating a new Casa
    crear_casa = data.get('crear_casa', False)
    nombre_residente = data.get('nombre_residente', '')
    telefono_whatsapp = data.get('telefono_whatsapp', '')
    
    # Staff fields
    empresa = data.get('empresa', None)
    hora_inicio = data.get('hora_inicio', None)
    hora_fin = data.get('hora_fin', None)

    conn = get_db_connection()
    if not conn:
        return jsonify({'error': 'No se pudo conectar a la base de datos MySQL (XAMPP).'}), 500

    try:
        cursor = conn.cursor()
        
        # 1. Manejar Casa si es necesario
        if crear_casa and nombre_residente and telefono_whatsapp:
            cursor.execute('''
                INSERT INTO Casa (nombre_residente, telefono_whatsapp) 
                VALUES (%s, %s)
            ''', (nombre_residente, telefono_whatsapp))
            id_casa = cursor.lastrowid
        
        # 2. Insertar en Persona
        cursor.execute('''
            INSERT INTO Persona (nombre, vector_facial, tipo_persona, id_casa)
            VALUES (%s, %s, %s, %s)
        ''', (nombre, vector_json, tipo, id_casa))
        
        id_persona = cursor.lastrowid
        
        # 3. Insertar en Staff si aplica
        if tipo == 'Staff':
            cursor.execute('''
                INSERT INTO Staff (id_persona, empresa, hora_inicio, hora_fin)
                VALUES (%s, %s, %s, %s)
            ''', (id_persona, empresa, hora_inicio, hora_fin))
            
        conn.commit()
        return jsonify({'message': 'Person registered successfully!'})

    except Error as e:
        if conn: conn.rollback()
        print(f"Db Error: {e}")
        return jsonify({'error': f'MySQL Error: {str(e)}'}), 500
    finally:
        if conn and conn.is_connected():
            cursor.close()
            conn.close()

# --- DETECCIONES API ---
@app.route('/api/detecciones', methods=['GET'])
def get_detecciones():
    conn = get_db_connection()
    if not conn: return jsonify({'error': 'DB Error'}), 500
    try:
        cursor = conn.cursor(dictionary=True)
        query = '''
            SELECT 
                d.id_deteccion, 
                d.fecha_hora, 
                p.nombre, 
                p.tipo_persona, 
                c.ubicacion_fisica as camara_ubicacion, 
                casa.nombre_residente, 
                casa.id_casa,
                s.empresa
            FROM Deteccion d
            JOIN Persona p ON d.id_persona = p.id_persona
            JOIN Camara c ON d.id_camara = c.id_camara
            LEFT JOIN Casa casa ON p.id_casa = casa.id_casa
            LEFT JOIN Staff s ON p.id_persona = s.id_persona
            ORDER BY d.fecha_hora DESC
            LIMIT 150
        '''
        cursor.execute(query)
        detecciones = cursor.fetchall()
        
        # Format the datetime object to string for JSON serialization
        for det in detecciones:
            if det['fecha_hora']:
                det['fecha_hora'] = det['fecha_hora'].strftime('%Y-%m-%d %H:%M:%S')

        return jsonify({'detecciones': detecciones})
    except Error as e:
        return jsonify({'error': str(e)}), 500
    finally:
        if conn and conn.is_connected():
            cursor.close()
            conn.close()

# --- DASHBOARD API ---
@app.route('/api/dashboard', methods=['GET'])
def get_dashboard():
    conn = get_db_connection()
    if not conn: return jsonify({'error': 'DB Error'}), 500
    try:
        cursor = conn.cursor(dictionary=True)
        
        # Stats
        cursor.execute("SELECT COUNT(*) as count FROM Deteccion WHERE DATE(fecha_hora) = CURDATE()")
        detecciones_hoy = cursor.fetchone()['count']
        
        cursor.execute("SELECT COUNT(*) as count FROM Persona WHERE tipo_persona = 'Residente'")
        total_residentes = cursor.fetchone()['count']
        
        cursor.execute("SELECT COUNT(*) as count FROM Persona WHERE tipo_persona = 'Staff'")
        total_staff = cursor.fetchone()['count']
        
        cursor.execute("""
            SELECT COUNT(*) as count 
            FROM Deteccion d 
            JOIN Persona p ON d.id_persona = p.id_persona 
            WHERE p.tipo_persona NOT IN ('Residente', 'Staff') AND DATE(d.fecha_hora) = CURDATE()
        """)
        alertas_hoy = cursor.fetchone()['count']

        # Chart Data (Last 7 Days)
        cursor.execute("""
            SELECT DATE(fecha_hora) as date_val, COUNT(*) as conteo 
            FROM Deteccion
            WHERE fecha_hora >= DATE(NOW() - INTERVAL 6 DAY)
            GROUP BY date_val 
            ORDER BY date_val
        """)
        chart_rows = cursor.fetchall()
        
        import datetime
        chart_data = []
        labels = []
        
        # Build 7 days array even if no data
        today = datetime.date.today()
        for i in range(6, -1, -1):
            target_date = today - datetime.timedelta(days=i)
            labels.append(target_date.strftime('%a').capitalize())
            
            val = next((row['conteo'] for row in chart_rows if row['date_val'] == target_date), 0)
            chart_data.append(val)
            
        # Recent activity (For the sidebar)
        cursor.execute("""
            SELECT d.fecha_hora, p.nombre, p.tipo_persona, c.ubicacion_fisica as camara
            FROM Deteccion d
            JOIN Persona p ON d.id_persona = p.id_persona
            JOIN Camara c ON d.id_camara = c.id_camara
            ORDER BY d.fecha_hora DESC
            LIMIT 5
        """)
        recientes = cursor.fetchall()
        for r in recientes:
            if r['fecha_hora']: r['fecha_hora'] = r['fecha_hora'].strftime('%H:%M:%S')

        return jsonify({
            'stats': {
                'detecciones_hoy': detecciones_hoy,
                'residentes': total_residentes,
                'staff': total_staff,
                'alertas': alertas_hoy
            },
            'chart': {
                'labels': labels,
                'data': chart_data
            },
            'recientes': recientes
        })
    except Error as e:
        return jsonify({'error': str(e)}), 500
    finally:
        if conn and conn.is_connected():
            cursor.close()
            conn.close()

# --- BLACKLIST API ---
@app.route('/api/blacklist/register', methods=['POST'])
def register_blacklist():
    if 'image' not in request.files:
        return jsonify({'error': 'No se encontró la imagen en la solicitud'}), 400
    
    file = request.files['image']
    if file.filename == '':
        return jsonify({'error': 'Nombre de archivo vacío'}), 400
    
    nombre = request.form.get('nombre')
    motivo = request.form.get('motivo')
    nivel_riesgo = request.form.get('nivel_riesgo')
    instrucciones = request.form.get('instrucciones')

    if not all([nombre, motivo, nivel_riesgo]):
        return jsonify({'error': 'Faltan campos obligatorios'}), 400

    try:
        if not face_recognition:
            return jsonify({'error': 'face_recognition module no instalado'}), 500

        # Create numpy array from image upload
        in_memory_file = file.read()
        try:
            image = Image.open(io.BytesIO(in_memory_file))
            rgb_img = np.array(image.convert('RGB'), dtype=np.uint8)
            rgb_img = np.ascontiguousarray(rgb_img)
        except Exception as e:
            return jsonify({'error': 'No se pudo leer la imagen.'}), 400
        face_locations = face_recognition.face_locations(rgb_img)
        
        if not face_locations:
            return jsonify({'error': 'No se detectó ningún rostro en la imagen.'}), 400
        if len(face_locations) > 1:
            return jsonify({'error': 'Se detectó más de un rostro, por favor usa una foto individual.'}), 400

        face_encoding = face_recognition.face_encodings(rgb_img, face_locations)[0]
        vector_facial_json = json.dumps(face_encoding.tolist())

        conn = get_db_connection()
        if not conn:
            return jsonify({'error': 'Database error'}), 500
            
        cursor = conn.cursor()
        
        # 1. Insert into Persona
        insert_persona = """
            INSERT INTO Persona (nombre, vector_facial, tipo_persona) 
            VALUES (%s, %s, %s)
        """
        cursor.execute(insert_persona, (nombre, vector_facial_json, 'Lista_Negra'))
        id_persona = cursor.lastrowid
        
        # 2. Insert into Lista_Negra
        insert_blacklist = """
            INSERT INTO Lista_Negra (id_persona, motivo_exclusion, nivel_riesgo, instrucciones_guardia)
            VALUES (%s, %s, %s, %s)
        """
        cursor.execute(insert_blacklist, (id_persona, motivo, nivel_riesgo, instrucciones))
        
        conn.commit()
        
        return jsonify({
            'success': True, 
            'message': 'Sujeto registrado en Lista Negra exitosamente.',
            'id_persona': id_persona
        })

    except Exception as e:
        print(f"Error registrando en blacklist: {e}")
        return jsonify({'error': str(e)}), 500
    finally:
        if 'cursor' in locals() and cursor: cursor.close()
        if 'conn' in locals() and conn and conn.is_connected(): conn.close()


# --- CAMARAS API ---
@app.route('/api/camaras', methods=['GET'])
def get_cameras():
    conn = get_db_connection()
    if not conn: return jsonify({'error': 'DB Error'}), 500
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM Camara ORDER BY id_camara ASC")
        camaras = cursor.fetchall()
        return jsonify({'camaras': camaras})
    except Error as e:
        return jsonify({'error': str(e)}), 500
    finally:
        if conn and conn.is_connected():
            cursor.close()
            conn.close()

@app.route('/api/camaras', methods=['POST'])
def add_camera():
    data = request.json
    conn = get_db_connection()
    if not conn: return jsonify({'error': 'DB Error'}), 500
    try:
        cursor = conn.cursor()
        cursor.execute("INSERT INTO Camara (ubicacion_fisica, estado) VALUES (%s, %s)",
                       (data['ubicacion_fisica'], data.get('estado', 'Activa')))
        conn.commit()
        return jsonify({'message': 'Camera added'})
    except Error as e:
        return jsonify({'error': str(e)}), 500
    finally:
        if conn and conn.is_connected():
            cursor.close()
            conn.close()

@app.route('/api/camaras/<int:id>', methods=['PUT', 'DELETE'])
def update_delete_camera(id):
    conn = get_db_connection()
    if not conn: return jsonify({'error': 'DB Error'}), 500
    try:
        cursor = conn.cursor()
        if request.method == 'PUT':
            data = request.json
            cursor.execute("UPDATE Camara SET ubicacion_fisica=%s, estado=%s WHERE id_camara=%s",
                           (data['ubicacion_fisica'], data['estado'], id))
            conn.commit()
            return jsonify({'message': 'Camera updated'})
        elif request.method == 'DELETE':
            cursor.execute("DELETE FROM Camara WHERE id_camara=%s", (id,))
            conn.commit()
            return jsonify({'message': 'Camera deleted'})
    except Error as e:
        return jsonify({'error': str(e)}), 500
    finally:
        if conn and conn.is_connected():
            cursor.close()
            conn.close()

last_detection_times = {}
import time

@app.route('/api/recognize', methods=['POST'])
def recognize_face():
    if not face_recognition:
        return jsonify({'error': 'face_recognition module is not installed.'}), 500

    data = request.json
    if not data or 'image' not in data:
        return jsonify({'error': 'No image provided'}), 400

    id_camara = data.get('id_camara', 1)

    try:
        encoded_data = data['image'].split(',')[1] if ',' in data['image'] else data['image']
        image_data = base64.b64decode(encoded_data)
        try:
            image = Image.open(io.BytesIO(image_data))
            rgb_img = np.array(image.convert('RGB'), dtype=np.uint8)
            rgb_img = np.ascontiguousarray(rgb_img)
        except Exception as e:
            return jsonify({'error': 'Failed to decode image.'}), 400
        
        face_locations = face_recognition.face_locations(rgb_img)
        if not face_locations:
            return jsonify({'faces': []})

        face_encodings = face_recognition.face_encodings(rgb_img, face_locations)
        
        conn = get_db_connection()
        known_encodings = []
        known_names = []
        known_ids = []
        known_types = []
        
        if conn:
            try:
                cursor = conn.cursor(dictionary=True)
                cursor.execute("SELECT id_persona, nombre, vector_facial, tipo_persona FROM Persona WHERE vector_facial IS NOT NULL")
                personas = cursor.fetchall()
                for p in personas:
                    if p['vector_facial']:
                        try:
                            vec = json.loads(p['vector_facial'])
                            known_encodings.append(np.array(vec))
                            known_names.append(p['nombre'])
                            known_ids.append(p['id_persona'])
                            known_types.append(p['tipo_persona'])
                        except:
                            pass
            finally:
                if conn is not None and conn.is_connected():
                    cursor.close()
        
        results = []
        current_time = time.time()
        
        for (top, right, bottom, left), face_encoding in zip(face_locations, face_encodings):
            name = "Desconocido"
            confidence = 0.0
            person_id = None
            person_type = None
            blacklist_info = None
            
            if known_encodings:
                distances = face_recognition.face_distance(known_encodings, face_encoding)
                best_match_index = np.argmin(distances)
                
                min_distance = distances[best_match_index]
                if min_distance <= 0.61:
                    name = known_names[best_match_index]
                    person_id = known_ids[best_match_index]
                    person_type = known_types[best_match_index]
                    confidence = round((1 - (min_distance / 0.61)) * 100, 1)
                    if confidence < 0: confidence = 1
                    
                    if person_type == 'Lista_Negra' and conn is not None and conn.is_connected():
                        bl_cursor = conn.cursor(dictionary=True)
                        bl_cursor.execute("SELECT motivo_exclusion, nivel_riesgo, instrucciones_guardia FROM Lista_Negra WHERE id_persona = %s", (person_id,))
                        blacklist_info = bl_cursor.fetchone()
                        bl_cursor.close()

                    # Logic to save to Deteccion with a 5-minute debounce
                    if conn is not None and conn.is_connected() and person_id:
                        cache_key = f"{person_id}_{id_camara}"
                        # 300 seconds = 5 minutes
                        if cache_key not in last_detection_times or (current_time - last_detection_times[cache_key]) > 300:
                            try:
                                insert_cursor = conn.cursor()
                                insert_cursor.execute(
                                    "INSERT INTO Deteccion (id_persona, id_camara) VALUES (%s, %s)",
                                    (person_id, id_camara)
                                )
                                conn.commit()
                                insert_cursor.close()
                                last_detection_times[cache_key] = current_time
                                print(f"Detección guardada en BD: {name} en cámara {id_camara}")
                            except Exception as db_err:
                                print(f"Error guardando detección: {db_err}")

            results.append({
                'box': [top, right, bottom, left],
                'name': name,
                'id': person_id,
                'confidence': confidence,
                'type': person_type if person_id else 'Desconocido',
                'blacklist_info': blacklist_info
            })

        if conn is not None and conn.is_connected():
            conn.close()

        return jsonify({'faces': results})
    
    except Exception as e:
        print(f"Error during recognition: {e}")
        return jsonify({'error': str(e)}), 500

# --- LOGIN API ---
@app.route('/api/login', methods=['POST'])
def login():
    data = request.json
    ip_address = data.get('ip')
    
    if not ip_address:
        return jsonify({'error': 'IP no proporcionada'}), 400

    conn = get_db_connection()
    if not conn:
        return jsonify({'error': 'Error de base de datos'}), 500
        
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT rol FROM Terminales_Acceso WHERE ip_address = %s", (ip_address,))
        terminal = cursor.fetchone()
        
        if terminal:
            return jsonify({'success': True, 'rol': terminal['rol']})
        else:
            return jsonify({'error': 'Acceso Denegado. IP no registrada.'}), 401
    except Error as e:
        return jsonify({'error': str(e)}), 500
    finally:
        if conn and conn.is_connected():
            cursor.close()
            conn.close()

if __name__ == '__main__':
    print("Iniciando servidor de API Flask (MySQL)...")
    app.run(host='0.0.0.0', port=5000, debug=True)
