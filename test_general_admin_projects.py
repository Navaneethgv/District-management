#!/usr/bin/env python3

import sys
sys.path.append('.')

from app import create_app, db
from app.models.models import Project, Department, User

app = create_app()

print("🎯 TESTING GENERAL ADMINISTRATION PROJECT VISIBILITY")
print("=" * 60)

with app.app_context():
    # Get General Administration user
    general_admin_user = User.query.filter_by(username='lasksh_General_admin').first()
    
    if general_admin_user:
        print(f"👤 General Admin User: {general_admin_user.username}")
        print(f"   Department ID: {general_admin_user.department_id}")
        
        # Get their department
        department = Department.query.get(general_admin_user.department_id)
        if department:
            print(f"🏢 Department: {department.name}")
            print(f"   District: {department.district.name if department.district else 'N/A'}")
            
            # Get projects in their department
            projects = Project.query.filter_by(department_id=general_admin_user.department_id).all()
            print(f"\n📁 Projects in {department.name}:")
            print(f"   Total: {len(projects)}")
            
            for project in projects:
                print(f"   • {project.name} (ID: {project.id})")
                print(f"     Status: {project.status}")
                print(f"     Budget: ₹{project.budget_allocated or 0:,}")
                print(f"     Progress: {project.progress_percentage or 0}%")
                print(f"     Created: {project.created_at}")
                print()
            
            if len(projects) > 0:
                print("✅ PROJECTS ARE PROPERLY ASSIGNED TO GENERAL ADMINISTRATION")
                print("   The user should be able to see these projects when logged in.")
            else:
                print("❌ NO PROJECTS FOUND IN GENERAL ADMINISTRATION DEPARTMENT")
                
        else:
            print("❌ DEPARTMENT NOT FOUND")
    else:
        print("❌ GENERAL ADMINISTRATION USER NOT FOUND")
        
    # Also check all General Administration departments
    print("\n🔍 ALL GENERAL ADMINISTRATION DEPARTMENTS:")
    all_general_depts = Department.query.filter(Department.name.like('%General Administration%')).all()
    
    for dept in all_general_depts:
        projects_count = Project.query.filter_by(department_id=dept.id).count()
        print(f"   • {dept.name} (ID: {dept.id}): {projects_count} projects")
        
        if projects_count > 0:
            projects = Project.query.filter_by(department_id=dept.id).all()
            for project in projects:
                print(f"     - {project.name}")
