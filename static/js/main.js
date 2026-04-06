// Initialize tooltips
var tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'))
var tooltipList = tooltipTriggerList.map(function (tooltipTriggerEl) {
    return new bootstrap.Tooltip(tooltipTriggerEl)
})

// Confirm delete actions
function confirmDelete(message) {
    return confirm(message || 'Are you sure you want to delete this item?')
}

// Format date for display
function formatDate(dateString) {
    if (!dateString) return 'N/A'
    const date = new Date(dateString)
    return date.toLocaleDateString()
}

// Format time for display
function formatTime(timeString) {
    if (!timeString) return 'N/A'
    const [hours, minutes] = timeString.split(':')
    const hour = parseInt(hours)
    const ampm = hour >= 12 ? 'PM' : 'AM'
    const displayHour = hour % 12 || 12
    return `${displayHour}:${minutes} ${ampm}`
}

// Initialize FullCalendar if present
document.addEventListener('DOMContentLoaded', function() {
    var calendarEl = document.getElementById('calendar')
    if (calendarEl) {
        var calendar = new FullCalendar.Calendar(calendarEl, {
            initialView: 'dayGridMonth',
            headerToolbar: {
                left: 'prev,next today',
                center: 'title',
                right: 'dayGridMonth,timeGridWeek,timeGridDay'
            },
            events: '/api/calendar-events',
            eventClick: function(info) {
                window.location.href = '/training/' + info.event.id
            },
            height: 'auto',
            eventColor: '#1a472a',
            eventTextColor: '#ffffff'
        })
        calendar.render()
    }
    
    // Initialize progress bars with custom width
    const progressBars = document.querySelectorAll('.progress-bar-custom')
    progressBars.forEach(bar => {
        const width = bar.getAttribute('data-width')
        if (width) {
            setTimeout(() => {
                bar.style.width = width
                bar.style.transition = 'width 1s ease-in-out'
            }, 100)
        }
    })
})

// Form validation helper
function validateForm(formId) {
    const form = document.getElementById(formId)
    if (!form) return true
    
    let isValid = true
    const requiredFields = form.querySelectorAll('[required]')
    
    requiredFields.forEach(field => {
        if (!field.value.trim()) {
            field.classList.add('is-invalid')
            isValid = false
        } else {
            field.classList.remove('is-invalid')
        }
    })
    
    return isValid
}

// Check availability for scheduling
async function checkAvailability(date, time, location) {
    try {
        const response = await fetch(`/api/check-availability?date=${date}&time=${time}&location=${location}`)
        const data = await response.json()
        return data.available
    } catch (error) {
        console.error('Error checking availability:', error)
        return false
    }
}

// Update dashboard charts if present
function initPerformanceChart(ctx, labels, data) {
    if (!ctx) return
    new Chart(ctx, {
        type: 'line',
        data: {
            labels: labels,
            datasets: [{
                label: 'Performance Score',
                data: data,
                borderColor: '#1a472a',
                backgroundColor: 'rgba(26, 71, 42, 0.1)',
                tension: 0.4,
                fill: true
            }]
        },
        options: {
            responsive: true,
            scales: {
                y: {
                    min: 0,
                    max: 10,
                    title: {
                        display: true,
                        text: 'Score (1-10)'
                    }
                }
            }
        }
    })
}

// Utility function to show loading state
function showLoading(element) {
    if (element) {
        element.disabled = true
        element.innerHTML = '<span class="spinner"></span> Loading...'
    }
}

// Utility function to hide loading state
function hideLoading(element, originalText) {
    if (element) {
        element.disabled = false
        element.innerHTML = originalText
    }
}

// Auto-hide alerts after 5 seconds
document.addEventListener('DOMContentLoaded', function() {
    const alerts = document.querySelectorAll('.alert')
    alerts.forEach(alert => {
        setTimeout(() => {
            alert.style.opacity = '0'
            setTimeout(() => alert.remove(), 300)
        }, 5000)
    })
})

// Smooth scroll for anchor links
document.querySelectorAll('a[href^="#"]').forEach(anchor => {
    anchor.addEventListener('click', function (e) {
        e.preventDefault()
        const target = document.querySelector(this.getAttribute('href'))
        if (target) {
            target.scrollIntoView({
                behavior: 'smooth',
                block: 'start'
            })
        }
    })
})