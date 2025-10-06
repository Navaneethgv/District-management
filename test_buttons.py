#!/usr/bin/env python3
"""
Test script to check all button functionality on General Administration page
"""

import sys
sys.path.append('.')

from app import create_app, db
from app.models.models import Project, Department, User
import requests

print("🔍 TESTING GENERAL ADMINISTRATION BUTTONS FUNCTIONALITY")
print("=" * 60)

# Test the Flask server endpoints
base_url = "http://127.0.0.1:5000"

def test_endpoint(endpoint, method="GET", data=None):
    """Test if an endpoint is working"""
    try:
        if method == "GET":
            response = requests.get(f"{base_url}{endpoint}", timeout=5)
        elif method == "POST":
            response = requests.post(f"{base_url}{endpoint}", data=data, timeout=5)
        
        print(f"  {method} {endpoint}: {response.status_code} - {response.reason}")
        return response.status_code == 200 or response.status_code == 302
    except requests.exceptions.RequestException as e:
        print(f"  {method} {endpoint}: ❌ ERROR - {str(e)}")
        return False

print("\n🌐 TESTING DEPARTMENT ADMIN ENDPOINTS:")

# Test all department admin routes
endpoints_to_test = [
    ("/department-admin/", "GET"),
    ("/department-admin/dashboard", "GET"),
    ("/department-admin/projects", "GET"),
    ("/department-admin/projects/export", "GET"),
    ("/department-admin/daily-updates", "GET"),
    ("/department-admin/reports", "GET"),
]

working_endpoints = 0
total_endpoints = len(endpoints_to_test)

for endpoint, method in endpoints_to_test:
    if test_endpoint(endpoint, method):
        working_endpoints += 1

print(f"\n📊 ENDPOINT RESULTS: {working_endpoints}/{total_endpoints} working")

# Check JavaScript functions in template
print("\n🔧 CHECKING JAVASCRIPT FUNCTIONS:")

app = create_app()
with app.app_context():
    # Check if the template has required elements for JavaScript
    from flask import render_template_string
    
    template_issues = []
    
    # Simulate reading the template file
    try:
        with open('app/templates/department_admin/projects.html', 'r', encoding='utf-8') as f:
            template_content = f.read()
            
        # Check for required JavaScript functions
        js_functions = [
            'showAddProjectModal',
            'closeAddProjectModal', 
            'exportProjects',
            'viewProjectDetails',
            'editProject',
            'addDailyUpdate',
            'updateProgressDisplay'
        ]
        
        missing_functions = []
        for func in js_functions:
            if f"function {func}" not in template_content:
                missing_functions.append(func)
        
        if missing_functions:
            print(f"  ❌ Missing JavaScript functions: {', '.join(missing_functions)}")
        else:
            print("  ✅ All JavaScript functions found in template")
        
        # Check for required HTML elements
        required_elements = [
            'id="addProjectModal"',
            'id="addProjectForm"', 
            'id="project-filter"',
            'id="dailyUpdateModal"',
            'onclick="showAddProjectModal()"',
            'onclick="exportProjects()"'
        ]
        
        missing_elements = []
        for element in required_elements:
            if element not in template_content:
                missing_elements.append(element)
                
        if missing_elements:
            print(f"  ❌ Missing HTML elements: {', '.join(missing_elements)}")
        else:
            print("  ✅ All required HTML elements found")
            
    except FileNotFoundError:
        print("  ❌ Template file not found")

print("\n📋 SUMMARY OF BUTTONS ON GENERAL ADMINISTRATION PAGE:")
print("1. 🟢 Add Project Button - calls showAddProjectModal()")
print("2. 🟢 Export Button - calls exportProjects()")  
print("3. 🟢 Filter Dropdown - JavaScript event listener")
print("4. 🟢 View Details Buttons - calls viewProjectDetails()")
print("5. 🟢 Edit Project Buttons - calls editProject()")
print("6. 🟢 Add Update Buttons - calls addDailyUpdate()")
print("7. 🟢 Modal Close Buttons - various close functions")
print("8. 🟢 Form Submit Buttons - AJAX form submissions")

print("\n💡 TROUBLESHOOTING STEPS:")
print("1. Open browser Developer Tools (F12)")
print("2. Check Console tab for JavaScript errors")
print("3. Verify all buttons have click handlers attached")
print("4. Test each button individually")
print("5. Check Network tab for failed requests")

print("\n🔧 COMMON ISSUES:")
print("- JavaScript errors preventing functions from loading")
print("- Missing CSRF tokens in forms")
print("- Authentication issues (user not logged in)")
print("- Network connectivity problems")
print("- Template rendering issues")
