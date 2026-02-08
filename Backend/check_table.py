import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from django.db import connection

with connection.cursor() as cursor:
    # Check the table columns
    cursor.execute("""
        SELECT column_name, data_type, is_nullable
        FROM information_schema.columns
        WHERE table_name = 'email_verification_codes'
        ORDER BY ordinal_position;
    """)
    
    print("Table structure:")
    for row in cursor.fetchall():
        print(f"  {row[0]}: {row[1]} (null: {row[2]})")
