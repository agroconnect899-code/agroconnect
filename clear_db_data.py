import os
import django
from django.db import connection

# Set up Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'agroconnect.settings')
django.setup()

def clear_data():
    with connection.cursor() as cursor:
        # Get all tables
        cursor.execute("SHOW TABLES")
        tables = [row[0] for row in cursor.fetchall()]
        
        # Tables to skip
        # Users specifically asked to keep 'admin'
        # We also keep Django internal tables to maintain system integrity
        skip_tables = [
            'admin', 
            'django_migrations', 
            'django_content_type', 
            'auth_permission'
        ]
        
        print(f"Total tables found: {len(tables)}")
        
        # Disable foreign key checks
        cursor.execute("SET FOREIGN_KEY_CHECKS = 0")
        
        cleared_tables = []
        for table in tables:
            if table not in skip_tables:
                print(f"Clearing data from table: {table}")
                cursor.execute(f"DELETE FROM `{table}`")
                cleared_tables.append(table)
        
        # Re-enable foreign key checks
        cursor.execute("SET FOREIGN_KEY_CHECKS = 1")
        
        print("\nCleanup Summary:")
        print(f"Tables cleared: {len(cleared_tables)}")
        print(f"Tables skipped: {len(skip_tables)}")

if __name__ == "__main__":
    clear_data()
