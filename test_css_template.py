# Test just the template syntax without full app
import jinja2

template_content = '''
<div class="dashboard-widgets" style="--budget-utilization: 75%">
    <div class="progress-fill" data-width="75"></div>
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
    template = jinja2.Template(template_content)
    result = template.render()
    print('Template syntax is valid!')
    print('Contains CSS variable:', '--budget-utilization' in result)
    print('Contains progress fill:', 'progress-fill' in result)
except Exception as e:
    print('Template syntax error:', e)
