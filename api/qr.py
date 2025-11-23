from http.server import BaseHTTPRequestHandler
import json
import os
import mysql.connector

class handler(BaseHTTPRequestHandler):
    def do_POST(self):
        try:
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            data = json.loads(post_data.decode('utf-8'))
            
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
            user_id = data.get('user_id', 1)
            cursor.execute('INSERT INTO qr_scans (user_id, qr_data, timestamp, latitude, longitude) VALUES (%s, %s, %s, %s, %s)',
                          (user_id, data['qr'], data['timestamp'], data.get('latitude'), data.get('longitude')))
            conn.commit()
            conn.close()
            
            self.send_response(200)
            self.send_header('Access-Control-Allow-Origin', '*')
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({'status': 'success'}).encode())
            
        except Exception as e:
            self.send_response(500)
            self.send_header('Access-Control-Allow-Origin', '*')
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({'status': 'error', 'message': str(e)}).encode())
    
    def do_GET(self):
        try:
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
            
        except Exception as e:
            self.send_response(500)
            self.send_header('Access-Control-Allow-Origin', '*')
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({'status': 'error', 'message': str(e)}).encode())
    
    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'POST, GET, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()