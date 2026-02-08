import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from django.db import connection

with connection.cursor() as cursor:
    # Drop existing table
    print("Dropping existing table...")
    cursor.execute("DROP TABLE IF EXISTS email_verification_codes CASCADE;")
    connection.commit()
    
    # Create new table with timezone-aware timestamps
    print("Creating new table...")
    cursor.execute("""
    CREATE TABLE email_verification_codes (
        id SERIAL PRIMARY KEY,
        email VARCHAR(255) NOT NULL UNIQUE,
        code VARCHAR(6) NOT NULL,
        created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
        expires_at TIMESTAMP WITH TIME ZONE NOT NULL,
        is_verified BOOLEAN NOT NULL DEFAULT FALSE
    );
    """)
    connection.commit()
    
    # Create indexes
    print("Creating indexes...")
    cursor.execute("CREATE INDEX idx_email ON email_verification_codes(email);")
    cursor.execute("CREATE INDEX idx_expires ON email_verification_codes(expires_at);")
    connection.commit()
    
    print("✅ Table recreated successfully!")
