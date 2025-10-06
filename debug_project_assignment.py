#!/usr/bin/env python3

import sys
sys.path.append('.')

from app import create_app, db
from app.models.models import Project, Department, User, District

app = create_app()

with app.app_context():
    print("🔍 DEBUGGING PROJECT ASSIGNMENT ISSUE")
    print("=" * 60)
    
    # Find users related to General Administration and Navaneeth
    print("\n👤 USERS:")
    users = User.query.all()
    for user in users:
        dept = Department.query.get(user.department_id) if user.department_id else None
        print(f"  - {user.username} (ID: {user.id})")
        print(f"    Role: {user.role}")
        print(f"    Department: {dept.name if dept else 'None'} (ID: {user.department_id})")
        if dept and dept.district:
            print(f"    District: {dept.district.name}")
        print()
    
    print("\n🏢 GENERAL ADMINISTRATION DEPARTMENTS:")
    general_admin_depts = Department.query.filter(Department.name.like('%General Administration%')).all()
    for dept in general_admin_depts:
        print(f"  - {dept.name} (ID: {dept.id})")
        print(f"    District: {dept.district.name if dept.district else 'N/A'}")
        
        # Check projects in this department
        projects = Project.query.filter_by(department_id=dept.id).all()
        print(f"    Projects: {len(projects)}")
        for project in projects:
            print(f"      * {project.name} (ID: {project.id}) - Status: {project.status}")
        print()
    
    print("\n📁 ALL PROJECTS:")
    projects = Project.query.all()
    for project in projects:
        dept = Department.query.get(project.department_id) if project.department_id else None
        district = dept.district if dept else None
        print(f"  - {project.name} (ID: {project.id})")
        print(f"    Department: {dept.name if dept else 'None'} (ID: {project.department_id})")
        print(f"    District: {district.name if district else 'N/A'}")
        print(f"    Status: {project.status}")
        print(f"    Created: {project.created_at}")
        print()
    
    print("\n🔍 CHECKING FOR NAVANEETH USER:")
    navaneeth_users = User.query.filter(User.username.like('%navaneeth%')).all()
    if navaneeth_users:
        for user in navaneeth_users:
            dept = Department.query.get(user.department_id) if user.department_id else None
            print(f"  - Found: {user.username} (ID: {user.id})")
            print(f"    Role: {user.role}")
            print(f"    Department: {dept.name if dept else 'None'}")
            
            # Check projects created by this user or in their department
            if dept:
                projects = Project.query.filter_by(department_id=dept.id).all()
                print(f"    Projects in their department: {len(projects)}")
                for project in projects:
                    print(f"      * {project.name}")
    else:
        print("  - No user with 'navaneeth' found")
    
    print("\n🎯 RECOMMENDATION:")
    print("1. Check if project was assigned to correct department")
    print("2. Verify General Administration user is looking at right department")
    print("3. Check if there's a department ID mismatch")
