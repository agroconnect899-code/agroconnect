import os
import django
from django.db import connection

# Set up Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'agroconnect.settings')
django.setup()

def verify():
    with connection.cursor() as cursor:
        cursor.execute("SHOW TABLES")
        tables = [row[0] for row in cursor.fetchall()]
        
        skip_tables = ['admin', 'django_migrations', 'django_content_type', 'auth_permission']
        
        print(f"{'Table Name':<30} | {'Status':<10} | {'Count':<5}")
        print("-" * 50)
        
        for table in tables:
            cursor.execute(f"SELECT COUNT(*) FROM `{table}`")
            count = cursor.fetchone()[0]
            status = "Preserved" if table in skip_tables else "Cleared"
            print(f"{table:<30} | {status:<10} | {count:<5}")

if __name__ == "__main__":
    verify()
