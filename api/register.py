from http.server import BaseHTTPRequestHandler
import json
import os
import hashlib
import mysql.connector

class handler(BaseHTTPRequestHandler):
    def do_POST(self):
        try:
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            data = json.loads(post_data.decode('utf-8'))
            
            password_hash = hashlib.sha256(data['password'].encode()).hexdigest()
            
            # Conexión a PlanetScale
            conn = mysql.connector.connect(
                host=os.environ.get('DATABASE_HOST'),
                user=os.environ.get('DATABASE_USERNAME'),
                password=os.environ.get('DATABASE_PASSWORD'),
                database=os.environ.get('DATABASE_NAME'),
                ssl_disabled=False,
                ssl_verify_cert=True
            )
            
            cursor = conn.cursor()
            cursor.execute('''INSERT INTO users (nombre, apellido_paterno, apellido_materno, email, celular, password_hash) 
                             VALUES (%s, %s, %s, %s, %s, %s)''',
                          (data['nombre'], data['apellido_paterno'], data['apellido_materno'], 
                           data['email'], data['celular'], password_hash))
            conn.commit()
            user_id = cursor.lastrowid
            conn.close()
            
            self.send_response(200)
            self.send_header('Access-Control-Allow-Origin', '*')
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({'status': 'success', 'user_id': user_id}).encode())
            
        except mysql.connector.IntegrityError:
            self.send_response(400)
            self.send_header('Access-Control-Allow-Origin', '*')
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({'status': 'error', 'message': 'Email ya registrado'}).encode())
        except Exception as e:
            self.send_response(500)
            self.send_header('Access-Control-Allow-Origin', '*')
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({'status': 'error', 'message': str(e)}).encode())
    
    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()