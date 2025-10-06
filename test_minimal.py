# Test the dashboard template content directly
template_content = '''
<div class="dashboard-container">
    <div class="dashboard-header">
        <h1>Welcome to District Dashboard</h1>
        <p class="user-role">Role: Super Admin</p>
    </div>

    <div class="dashboard-widgets" style="--budget-utilization: 75%">
        <div class="widget">
            <h3>Budget Utilization</h3>
            <div class="progress-bar">
                <div class="progress-fill" data-width="75"></div>
            </div>
            <p class="progress-text">75% of annual budget used</p>
        </div>
    </div>
</div>

<style>
.progress-fill {
    height: 100%;
    background: linear-gradient(90deg, #4299e1, #63b3ed);
    border-radius: 0.5rem;
    transition: width 0.3s ease;
    width: var(--budget-utilization, 0%);
}
</style>
'''

try:
    from flask import render_template_string
    from flask import Flask
    
    app = Flask(__name__)
    with app.app_context():
        result = render_template_string(template_content)
        print('Template rendered successfully!')
        print('Content length:', len(result))
        print('Contains CSS variable:', '--budget-utilization' in result)
        print('Contains progress fill:', 'progress-fill' in result)
except Exception as e:
    print('Error rendering template:', str(e))
