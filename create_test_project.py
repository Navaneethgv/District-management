#!/usr/bin/env python3
"""Create a test project for department admin verification"""

from app import create_app, db
from app.models.models import Project, Department, User
from datetime import datetime, date
import uuid

def create_test_project():
    app = create_app()
    with app.app_context():
        try:
            print("🔧 Creating test project for department admin verification")
            print("=" * 60)
            
            # Get the dept_admin user
            dept_admin = User.query.filter_by(username='dept_admin').first()
            if not dept_admin:
                print("❌ dept_admin user not found")
                return
                
            print(f"👤 Found department admin: {dept_admin.username}")
            print(f"📍 Department ID: {dept_admin.department_id}")
            
            # Get the department
            department = Department.query.get(dept_admin.department_id)
            if not department:
                print("❌ Department not found")
                return
                
            print(f"🏢 Department: {department.name}")
            print(f"🌆 District: {department.district.name if department.district else 'None'}")
            
            # Check if there are already projects in this department
            existing_projects = Project.query.filter_by(department_id=department.id).all()
            print(f"📁 Existing projects in {department.name}: {len(existing_projects)}")
            
            # Create a test project
            test_project = Project(
                name=f"Test Education Infrastructure Project",
                description="Test project to verify department-project association for department admin dashboard",
                unique_id=f"PRJ-{uuid.uuid4().hex[:8].upper()}",
                department_id=department.id,
                start_date=date.today(),
                target_end_date=date(2025, 12, 31),
                budget_allocated=500000.0,
                status='Planning',
                progress_percentage=0.0
            )
            
            db.session.add(test_project)
            db.session.commit()
            
            print(f"✅ Created test project: {test_project.name}")
            print(f"🆔 Project ID: {test_project.id}")
            print(f"🔗 Unique ID: {test_project.unique_id}")
            print(f"💰 Budget: ₹{test_project.budget_allocated:,.2f}")
            
            # Verify the association
            projects_in_dept = Project.query.filter_by(department_id=department.id).all()
            print(f"📊 Total projects now in {department.name}: {len(projects_in_dept)}")
            
            print("\n✅ Test project created successfully!")
            print("🔍 Now the dept_admin user should see this project in their department dashboard.")
            
        except Exception as e:
            print(f"❌ Error creating test project: {e}")
            db.session.rollback()

if __name__ == '__main__':
    create_test_project()
