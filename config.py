"""
config.py - Application configuration
Loads environment variables for secure credential management
"""
import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    SECRET_KEY = os.getenv('SECRET_KEY', 'smartfixers_fallback_key_2024')
    SESSION_TYPE = 'filesystem'
    
    # Azure SQL Server connection details
    DB_SERVER = os.getenv('DB_SERVER', 'devanalytiq-sqlserver.database.windows.net')
    DB_NAME   = os.getenv('DB_NAME', 'SmartFixers')
    DB_USER   = os.getenv('DB_USER', 'sai5421')
    DB_PASS   = os.getenv('DB_PASSWORD', 'Lakshmana@123')

    # pyodbc connection string for Azure SQL
    CONNECTION_STRING = (
        f"DRIVER={{ODBC Driver 18 for SQL Server}};"
        f"SERVER={DB_SERVER};"
        f"DATABASE={DB_NAME};"
        f"UID={DB_USER};"
        f"PWD={DB_PASS};"
        f"Encrypt=yes;TrustServerCertificate=no;Connection Timeout=30;"
    )
