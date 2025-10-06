#!/usr/bin/env python3
"""Update database schema to add description column to Project table"""

from app import create_app, db
from app.models.models import Project
from sqlalchemy import text

def update_database():
    app = create_app()
    with app.app_context():
        try:
            # Check if description column exists
            inspector = db.inspect(db.engine)
            columns = inspector.get_columns('project')
            column_names = [col['name'] for col in columns]
            
            if 'description' not in column_names:
                # Add description column to existing Project table
                with db.engine.connect() as connection:
                    connection.execute(text('ALTER TABLE project ADD COLUMN description TEXT'))
                    connection.commit()
                print("✅ Added 'description' column to Project table")
            else:
                print("✅ 'description' column already exists in Project table")
                
            # Create all tables (in case any new ones are defined)
            db.create_all()
            print("✅ Database schema updated successfully")
            
        except Exception as e:
            print(f"❌ Error updating database: {e}")

if __name__ == '__main__':
    update_database()
