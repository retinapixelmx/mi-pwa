@echo off
echo Instalando dependencias MySQL...
pip install mysql-connector-python

echo.
echo Configuracion MySQL:
echo 1. Instalar MySQL Server
echo 2. Ejecutar: mysql -u root -p < setup_mysql.sql
echo 3. Configurar credenciales en server.py
echo 4. Ejecutar: python server.py

pause