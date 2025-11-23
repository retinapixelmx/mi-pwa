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
            cursor.execute('SELECT id, nombre, biometric_enabled FROM users WHERE email = %s AND password_hash = %s',
                          (data['email'], password_hash))
            user = cursor.fetchone()
            conn.close()
            
            if user:
                self.send_response(200)
                self.send_header('Access-Control-Allow-Origin', '*')
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({
                    'status': 'success', 
                    'user_id': user[0], 
                    'nombre': user[1],
                    'biometric_enabled': bool(user[2])
                }).encode())
            else:
                self.send_response(401)
                self.send_header('Access-Control-Allow-Origin', '*')
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({'status': 'error', 'message': 'Credenciales inválidas'}).encode())
                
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