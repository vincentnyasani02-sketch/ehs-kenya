import os
from dotenv import load_dotenv

load_dotenv(override=True)

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'default-fallback-secret'
    ORACLE_HOST = os.environ.get('ORACLE_HOST', 'localhost')
    ORACLE_PORT = int(os.environ.get('ORACLE_PORT', 1521))
    ORACLE_SERVICE = os.environ.get('ORACLE_SERVICE', 'XEPDB1')
    ORACLE_USER = os.environ.get('ORACLE_USER', '')
    ORACLE_PASS = os.environ.get('ORACLE_PASS', '')
