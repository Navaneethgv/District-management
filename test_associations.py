#!/usr/bin/env python3
"""Test script to verify project-department association"""

from app import create_app, db
from app.models.models import Project, Department, User

def test_project_department_association():
    app = create_app()
    with app.app_context():
        try:
            print("🔍 Testing Project-Department Association")
            print("=" * 50)
            
            # Check departments
            departments = Department.query.all()
            print(f"📋 Total Departments: {len(departments)}")
            for dept in departments:
                print(f"   - {dept.name} (ID: {dept.id}) - District: {dept.district.name if dept.district else 'No District'}")
                
            print()
            
            # Check projects
            projects = Project.query.all()
            print(f"📁 Total Projects: {len(projects)}")
            for project in projects:
                dept = Department.query.get(project.department_id)
                print(f"   - {project.name} (ID: {project.id})")
                print(f"     Department: {dept.name if dept else 'None'} (ID: {project.department_id})")
                print(f"     District: {dept.district.name if dept and dept.district else 'None'}")
                print()
                
            # Check department admin users
            dept_admins = User.query.filter_by(role='department_admin').all()
            print(f"👥 Department Admins: {len(dept_admins)}")
            for admin in dept_admins:
                dept = Department.query.get(admin.department_id) if admin.department_id else None
                print(f"   - {admin.username} (ID: {admin.id})")
                print(f"     Department: {dept.name if dept else 'None'} (ID: {admin.department_id})")
                print(f"     Projects in Department: {len(Project.query.filter_by(department_id=admin.department_id).all()) if admin.department_id else 0}")
                print()
                
        except Exception as e:
            print(f"❌ Error testing associations: {e}")

if __name__ == '__main__':
    test_project_department_association()
