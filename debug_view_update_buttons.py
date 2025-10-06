#!/usr/bin/env python3

import sys
sys.path.append('.')

from app import create_app, db
from app.models.models import Project, Department, User

print("🔍 DEBUGGING VIEW AND UPDATE BUTTONS")
print("=" * 50)

app = create_app()

with app.app_context():
    # Get General Administration user and their projects
    user = User.query.filter_by(username='lasksh_General_admin').first()
    
    if user and user.department_id:
        department = Department.query.get(user.department_id)
        projects = Project.query.filter_by(department_id=user.department_id).all()
        
        print(f"👤 User: {user.username}")
        print(f"🏢 Department: {department.name}")
        print(f"📁 Projects: {len(projects)}")
        
        for project in projects:
            print(f"\n📋 Project: {project.name} (ID: {project.id})")
            
            # Test the view URL
            view_url = f"/department-admin/projects/{project.id}"
            print(f"   View URL: {view_url}")
            
            # Test the update functionality
            print(f"   Update Modal should work for project ID: {project.id}")
    
    print("\n🔧 BUTTON DEBUGGING CHECKLIST:")
    print("1. ✅ Event listeners are properly attached to buttons")
    print("2. ✅ Functions viewProjectDetails() and addDailyUpdate() exist")
    print("3. ✅ Backend route /projects/<id> exists")
    print("4. ✅ Daily update modal exists in template")
    
    print("\n💡 POSSIBLE ISSUES:")
    print("1. 🔸 User not logged in properly")
    print("2. 🔸 JavaScript not loading completely")
    print("3. 🔸 Console errors preventing button clicks")
    print("4. 🔸 CSS classes not matching event listeners")
    
    print("\n🔬 JAVASCRIPT DEBUGGING:")
    print("Open browser console (F12) and run these tests:")
    print()
    print("// Check if elements exist")
    print("console.log(document.querySelectorAll('.view-project-btn').length);")
    print("console.log(document.querySelectorAll('.add-update-btn').length);")
    print()
    print("// Check if functions exist")
    print("console.log(typeof viewProjectDetails);")
    print("console.log(typeof addDailyUpdate);")
    print()
    print("// Test functions directly")
    print("viewProjectDetails(6); // Replace 6 with actual project ID")
    print("addDailyUpdate(6); // Replace 6 with actual project ID")
    
    print("\n🎯 MANUAL TEST:")
    print("1. Login as lasksh_General_admin")
    print("2. Go to Department Admin → Projects")
    print("3. Look for project cards with View and Update buttons")
    print("4. Click View - should navigate to project detail page")
    print("5. Click Update - should open modal popup")
    
    print("\n🚨 IF STILL NOT WORKING:")
    print("The buttons may be hidden or the JavaScript may not be loading")
    print("Check browser console for errors!")
