"""Add district_id to Department

Revision ID: 4f29a4e26a1c
Revises: previous_revision
Create Date: 2023-09-02 10:00:00

"""
from alembic import op
import sqlalchemy as sa

# revision identifiers
revision = '4f29a4e26a1c'
down_revision = None  # Replace with your previous migration revision ID
branch_labels = None
depends_on = None

def upgrade():
    # Create districts table if it doesn't exist
    op.create_table('district',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(length=100), nullable=False),
        sa.Column('code', sa.String(length=10), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('code')
    )

    # Add district_id column to department table
    op.add_column('department',
        sa.Column('district_id', sa.Integer(), nullable=True)
    )
    
    # Add foreign key constraint
    op.create_foreign_key(
        'fk_department_district',
        'department', 'district',
        ['district_id'], ['id']
    )

def downgrade():
    # Remove foreign key first
    op.drop_constraint('fk_department_district', 'department', type_='foreignkey')
    
    # Remove district_id column
    op.drop_column('department', 'district_id')
    
    # Drop districts table
    op.drop_table('district')
