from http.server import HTTPServer, BaseHTTPRequestHandler
import json
import mysql.connector
from datetime import datetime
import urllib.parse
import hashlib
import secrets
import os

class QRHandler(BaseHTTPRequestHandler):
    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'POST, GET, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()

    def do_POST(self):
        if self.path == '/api/register':
            self.handle_register()
        elif self.path == '/api/login':
            self.handle_login()
        elif self.path == '/api/enable-biometric':
            self.handle_enable_biometric()
        elif self.path == '/api/biometric-login':
            self.handle_biometric_login()
        elif self.path == '/api/qr':
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            data = json.loads(post_data.decode('utf-8'))
            
            conn = mysql.connector.connect(
                host=os.environ.get('MYSQLHOST', 'localhost'),
                port=int(os.environ.get('MYSQLPORT', 3306)),
                user=os.environ.get('MYSQLUSER', 'root'),
                password=os.environ.get('MYSQLPASSWORD', 'mys@lt3stuser2025'),
                database=os.environ.get('MYSQLDATABASE', 'qr_database')
            )
            cursor = conn.cursor()
            cursor.execute('''CREATE TABLE IF NOT EXISTS qr_scans 
                             (id INT AUTO_INCREMENT PRIMARY KEY, qr_data TEXT, timestamp TEXT, 
                              latitude DECIMAL(10,8), longitude DECIMAL(11,8))''')
            
            user_id = data.get('user_id', 1)  # Default user if not provided
            cursor.execute('INSERT INTO qr_scans (user_id, qr_data, timestamp, latitude, longitude) VALUES (%s, %s, %s, %s, %s)',
                          (user_id, data['qr'], data['timestamp'], data.get('latitude'), data.get('longitude')))
            conn.commit()
            conn.close()
            
            self.send_response(200)
            self.send_header('Access-Control-Allow-Origin', '*')
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({'status': 'success'}).encode())

    def do_GET(self):
        if self.path == '/api/qr':
            conn = mysql.connector.connect(
                host=os.environ.get('MYSQLHOST', 'localhost'),
                port=int(os.environ.get('MYSQLPORT', 3306)),
                user=os.environ.get('MYSQLUSER', 'root'),
                password=os.environ.get('MYSQLPASSWORD', 'mys@lt3stuser2025'),
                database=os.environ.get('MYSQLDATABASE', 'qr_database')
            )
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM qr_scans ORDER BY id DESC')
            records = cursor.fetchall()
            conn.close()
            
            data = [{
                'id': r[0], 
                'qr': r[1], 
                'timestamp': r[2], 
                'latitude': float(r[3]) if r[3] else None, 
                'longitude': float(r[4]) if r[4] else None
            } for r in records]
            
            self.send_response(200)
            self.send_header('Access-Control-Allow-Origin', '*')
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps(data).encode())
    
    def handle_register(self):
        content_length = int(self.headers['Content-Length'])
        post_data = self.rfile.read(content_length)
        data = json.loads(post_data.decode('utf-8'))
        
        password_hash = hashlib.sha256(data['password'].encode()).hexdigest()
        
        try:
            conn = mysql.connector.connect(
                host=os.environ.get('MYSQLHOST', 'localhost'),
                port=int(os.environ.get('MYSQLPORT', 3306)),
                user=os.environ.get('MYSQLUSER', 'root'),
                password=os.environ.get('MYSQLPASSWORD', 'mys@lt3stuser2025'),
                database=os.environ.get('MYSQLDATABASE', 'qr_database')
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
    
    def handle_login(self):
        content_length = int(self.headers['Content-Length'])
        post_data = self.rfile.read(content_length)
        data = json.loads(post_data.decode('utf-8'))
        
        password_hash = hashlib.sha256(data['password'].encode()).hexdigest()
        
        conn = mysql.connector.connect(
            host=os.environ.get('MYSQLHOST', 'localhost'),
            port=int(os.environ.get('MYSQLPORT', 3306)),
            user=os.environ.get('MYSQLUSER', 'root'),
            password=os.environ.get('MYSQLPASSWORD', 'mys@lt3stuser2025'),
            database=os.environ.get('MYSQLDATABASE', 'qr_database')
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
    
    def handle_enable_biometric(self):
        content_length = int(self.headers['Content-Length'])
        post_data = self.rfile.read(content_length)
        data = json.loads(post_data.decode('utf-8'))
        
        conn = mysql.connector.connect(
            host=os.environ.get('MYSQLHOST', 'localhost'),
            port=int(os.environ.get('MYSQLPORT', 3306)),
            user=os.environ.get('MYSQLUSER', 'root'),
            password=os.environ.get('MYSQLPASSWORD', 'mys@lt3stuser2025'),
            database=os.environ.get('MYSQLDATABASE', 'qr_database')
        )
        cursor = conn.cursor()
        cursor.execute('UPDATE users SET biometric_enabled = TRUE, biometric_key = %s WHERE id = %s',
                      (data['credential_id'], data['user_id']))
        conn.commit()
        conn.close()
        
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Content-Type', 'application/json')
        self.end_headers()
        self.wfile.write(json.dumps({'status': 'success'}).encode())
    
    def handle_biometric_login(self):
        content_length = int(self.headers['Content-Length'])
        post_data = self.rfile.read(content_length)
        data = json.loads(post_data.decode('utf-8'))
        
        conn = mysql.connector.connect(
            host=os.environ.get('MYSQLHOST', 'localhost'),
            port=int(os.environ.get('MYSQLPORT', 3306)),
            user=os.environ.get('MYSQLUSER', 'root'),
            password=os.environ.get('MYSQLPASSWORD', 'mys@lt3stuser2025'),
            database=os.environ.get('MYSQLDATABASE', 'qr_database')
        )
        cursor = conn.cursor()
        cursor.execute('SELECT id, nombre FROM users WHERE biometric_key = %s AND biometric_enabled = TRUE',
                      (data['credential_id'],))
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
                'nombre': user[1]
            }).encode())
        else:
            self.send_response(401)
            self.send_header('Access-Control-Allow-Origin', '*')
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({'status': 'error', 'message': 'Huella no reconocida'}).encode())

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 3000))
    server = HTTPServer(('0.0.0.0', port), QRHandler)
    print(f'Servidor corriendo en puerto {port}')
    server.serve_forever()