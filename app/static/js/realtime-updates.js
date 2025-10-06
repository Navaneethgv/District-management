// Real-time dashboard updates
class DashboardUpdater {
    constructor() {
        this.updateInterval = 30000; // Update every 30 seconds
        this.isUpdating = false;
        this.init();
    }

    init() {
        // Start automatic updates
        this.startAutoUpdate();
        
        // Add manual refresh button
        this.addRefreshButton();
        
        // Update timestamps
        this.updateTimestamps();
    }

    startAutoUpdate() {
        setInterval(() => {
            this.updateDashboardData();
        }, this.updateInterval);
    }

    async updateDashboardData() {
        if (this.isUpdating) return;
        
        this.isUpdating = true;
        
        try {
            // Update statistics
            await this.updateStats();
            
            // Update recent activities
            await this.updateRecentActivities();
            
            // Project status updates removed for super admin
            // await this.updateProjectStatus();
            
            // Update last refresh time
            this.updateLastRefreshTime();
            
        } catch (error) {
            console.error('Failed to update dashboard:', error);
        } finally {
            this.isUpdating = false;
        }
    }

    async updateStats() {
        try {
            const response = await fetch('/api/dashboard/stats', {
                method: 'GET',
                headers: {
                    'Content-Type': 'application/json',
                }
            });
            
            if (response.ok) {
                const data = await response.json();
                this.updateStatElements(data);
            }
        } catch (error) {
            console.error('Failed to update stats:', error);
        }
    }

    async updateRecentActivities() {
        try {
            const response = await fetch('/api/dashboard/activities', {
                method: 'GET',
                headers: {
                    'Content-Type': 'application/json',
                }
            });
            
            if (response.ok) {
                const data = await response.json();
                this.updateActivitiesSection(data);
            }
        } catch (error) {
            console.error('Failed to update activities:', error);
        }
    }

    // Project status update disabled for super admin
    // async updateProjectStatus() {
    //     try {
    //         const response = await fetch('/api/dashboard/projects', {
    //             method: 'GET',
    //             headers: {
    //                 'Content-Type': 'application/json',
    //             }
    //         });
    //         
    //         if (response.ok) {
    //             const data = await response.json();
    //             this.updateProjectElements(data);
    //         }
    //     } catch (error) {
    //         console.error('Failed to update projects:', error);
    //     }
    // }

    updateStatElements(data) {
        // Update various stat elements if they exist
        const elements = {
            'total-users': data.total_users,
            'total-departments': data.total_departments,
            'total-districts': data.total_districts,
            'active-sessions': data.active_sessions
            // Project-related stats removed for super admin
            // 'total-projects': data.total_projects,
            // 'ongoing-projects': data.ongoing_projects,
            // 'completed-projects': data.completed_projects,
            // 'delayed-projects': data.delayed_projects,
            // 'budget-utilization': data.budget_utilization
        };

        Object.entries(elements).forEach(([id, value]) => {
            const element = document.getElementById(id);
            if (element && value !== undefined) {
                // Animate number change
                this.animateNumber(element, value);
            }
        });
    }

    updateActivitiesSection(data) {
        const activitiesContainer = document.getElementById('recent-activities');
        if (activitiesContainer && data.activities) {
            let html = '';
            data.activities.forEach(activity => {
                const iconClass = this.getActivityIcon(activity.action);
                const colorClass = this.getActivityColor(activity.action);
                
                html += `
                    <div class="activity-item ${colorClass}">
                        <div class="activity-icon">
                            <i class="${iconClass}"></i>
                        </div>
                        <div class="activity-content">
                            <p class="activity-title">${activity.action.replace('_', ' ')}</p>
                            <p class="activity-details">${activity.details || 'No details available'}</p>
                            <p class="activity-time">${this.formatTime(activity.timestamp)}</p>
                        </div>
                    </div>
                `;
            });
            
            activitiesContainer.innerHTML = html;
        }
    }

    updateProjectElements(data) {
        // Update project-related elements
        if (data.departments) {
            this.updateDepartmentStats(data.departments);
        }
        
        if (data.recent_updates) {
            this.updateProjectUpdates(data.recent_updates);
        }
    }

    animateNumber(element, newValue) {
        const currentValue = parseInt(element.textContent) || 0;
        const difference = newValue - currentValue;
        const steps = 10;
        const increment = difference / steps;
        let current = currentValue;

        const timer = setInterval(() => {
            current += increment;
            element.textContent = Math.round(current);
            
            if (Math.abs(current - newValue) < Math.abs(increment)) {
                element.textContent = newValue;
                clearInterval(timer);
            }
        }, 50);
    }

    getActivityIcon(action) {
        const icons = {
            'district_setup': 'fas fa-plus',
            'create_user': 'fas fa-user-plus',
            'login': 'fas fa-sign-in-alt',
            'project_update': 'fas fa-project-diagram',
            'system_maintenance': 'fas fa-tools',
            'default': 'fas fa-circle'
        };
        return icons[action] || icons.default;
    }

    getActivityColor(action) {
        const colors = {
            'district_setup': 'activity-blue',
            'create_user': 'activity-green',
            'login': 'activity-purple',
            'project_update': 'activity-orange',
            'system_maintenance': 'activity-red',
            'default': 'activity-gray'
        };
        return colors[action] || colors.default;
    }

    formatTime(timestamp) {
        const now = new Date();
        const time = new Date(timestamp);
        const diffInSeconds = Math.floor((now - time) / 1000);
        
        if (diffInSeconds < 60) return `${diffInSeconds} seconds ago`;
        if (diffInSeconds < 3600) return `${Math.floor(diffInSeconds / 60)} minutes ago`;
        if (diffInSeconds < 86400) return `${Math.floor(diffInSeconds / 3600)} hours ago`;
        return `${Math.floor(diffInSeconds / 86400)} days ago`;
    }

    addRefreshButton() {
        const headerActions = document.querySelector('.header-actions');
        if (headerActions) {
            const refreshButton = document.createElement('button');
            refreshButton.className = 'refresh-btn';
            refreshButton.innerHTML = '<i class="fas fa-sync-alt"></i> Refresh';
            refreshButton.addEventListener('click', () => {
                this.updateDashboardData();
                this.showRefreshIndicator();
            });
            headerActions.appendChild(refreshButton);
        }
    }

    showRefreshIndicator() {
        const refreshBtn = document.querySelector('.refresh-btn');
        if (refreshBtn) {
            refreshBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Updating...';
            refreshBtn.disabled = true;
            
            setTimeout(() => {
                refreshBtn.innerHTML = '<i class="fas fa-sync-alt"></i> Refresh';
                refreshBtn.disabled = false;
            }, 2000);
        }
    }

    updateLastRefreshTime() {
        const timeElement = document.getElementById('last-refresh-time');
        if (timeElement) {
            timeElement.textContent = new Date().toLocaleTimeString();
        }
    }

    updateTimestamps() {
        setInterval(() => {
            document.querySelectorAll('.timestamp').forEach(element => {
                const timestamp = element.getAttribute('data-timestamp');
                if (timestamp) {
                    element.textContent = this.formatTime(timestamp);
                }
            });
        }, 60000); // Update every minute
    }
}

// Initialize real-time updates when DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    new DashboardUpdater();
});

// Add CSS for activity colors and animations
const style = document.createElement('style');
style.textContent = `
    .activity-blue { border-left: 4px solid #3b82f6; background: #eff6ff; }
    .activity-green { border-left: 4px solid #10b981; background: #ecfdf5; }
    .activity-purple { border-left: 4px solid #8b5cf6; background: #f3e8ff; }
    .activity-orange { border-left: 4px solid #f59e0b; background: #fffbeb; }
    .activity-red { border-left: 4px solid #ef4444; background: #fef2f2; }
    .activity-gray { border-left: 4px solid #6b7280; background: #f9fafb; }
    
    .refresh-btn {
        background: #3b82f6;
        color: white;
        border: none;
        padding: 8px 16px;
        border-radius: 6px;
        cursor: pointer;
        font-size: 14px;
        transition: all 0.2s;
    }
    
    .refresh-btn:hover:not(:disabled) {
        background: #2563eb;
        transform: translateY(-1px);
    }
    
    .refresh-btn:disabled {
        opacity: 0.6;
        cursor: not-allowed;
    }
    
    .activity-item {
        padding: 12px;
        margin: 8px 0;
        border-radius: 6px;
        display: flex;
        align-items: flex-start;
        gap: 12px;
        transition: all 0.3s ease;
    }
    
    .activity-icon {
        width: 32px;
        height: 32px;
        border-radius: 50%;
        display: flex;
        align-items: center;
        justify-content: center;
        background: rgba(255, 255, 255, 0.8);
    }
    
    .activity-content {
        flex: 1;
    }
    
    .activity-title {
        font-weight: 600;
        margin: 0 0 4px 0;
        color: #1f2937;
    }
    
    .activity-details {
        margin: 0 0 4px 0;
        color: #6b7280;
        font-size: 14px;
    }
    
    .activity-time {
        margin: 0;
        color: #9ca3af;
        font-size: 12px;
    }
`;
document.head.appendChild(style);
