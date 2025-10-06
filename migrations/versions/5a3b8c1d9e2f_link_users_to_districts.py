"""Link users to districts through departments

Revision ID: 5a3b8c1d9e2f
Revises: 4f29a4e26a1c
Create Date: 2023-09-02 10:15:00

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.sql import table, column
from sqlalchemy import Integer, String, ForeignKey

# revision identifiers
revision = '5a3b8c1d9e2f'
down_revision = '4f29a4e26a1c'
branch_labels = None
depends_on = None

def upgrade():
    # Add district_id column to users table
    op.add_column('user',
        sa.Column('district_id', sa.Integer(), sa.ForeignKey('district.id'), nullable=True)
    )
    
    # Create temporary table references
    district = table('district',
        column('id', Integer),
        column('name', String),
        column('code', String)
    )
    
    # Insert default district if not exists
    op.execute(
        district.insert().values([
            {'name': 'Default District', 'code': 'DEFAULT'}
        ])
    )
    
    # Update existing departments to link to the default district
    op.execute('''
        UPDATE department
        SET district_id = (SELECT id FROM district WHERE code = 'DEFAULT')
        WHERE district_id IS NULL
    ''')

def downgrade():
    op.drop_column('user', 'district_id')
