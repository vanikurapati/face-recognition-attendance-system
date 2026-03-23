// Student Dashboard Charts
document.addEventListener('DOMContentLoaded', function() {
    // Set current date with a more attractive format
    const currentDate = new Date();
    const options = { weekday: 'long', year: 'numeric', month: 'long', day: 'numeric' };
    document.getElementById('current-date').textContent = currentDate.toLocaleDateString('en-US', options);
    
    // Get chart data from the data attributes
    const attendanceData = JSON.parse(document.getElementById('attendance-data').getAttribute('data-attendance'));
    const last7DaysData = JSON.parse(document.getElementById('last7days-data').getAttribute('data-last7days'));
    const attendancePercentage = parseFloat(document.getElementById('attendance-percentage').getAttribute('data-percentage'));
    
    // Chart.js Global Configuration
    Chart.defaults.font.family = "'Segoe UI', Arial, sans-serif";
    Chart.defaults.font.size = 14;
    Chart.defaults.color = '#6c757d';
    Chart.defaults.plugins.tooltip.padding = 12;
    Chart.defaults.plugins.tooltip.cornerRadius = 8;
    Chart.defaults.plugins.tooltip.backgroundColor = 'rgba(52, 58, 64, 0.9)';
    Chart.defaults.plugins.tooltip.titleFont = { weight: 'bold', size: 14 };
    Chart.defaults.plugins.tooltip.bodyFont = { size: 13 };
    Chart.defaults.plugins.tooltip.displayColors = true;
    Chart.defaults.plugins.tooltip.boxPadding = 6;
    
    // Define a gradient function for consistent styling
    function createGradient(ctx, colorStart, colorEnd) {
        const gradient = ctx.createLinearGradient(0, 0, 0, 400);
        gradient.addColorStop(0, colorStart);
        gradient.addColorStop(1, colorEnd);
        return gradient;
    }
    
    // 1. Enhanced 7-Day Attendance Bar Chart
    if (document.getElementById('attendanceBarChart')) {
        const barCtx = document.getElementById('attendanceBarChart').getContext('2d');
        
        // Extract data from the last7DaysData (reverse to show oldest to newest)
        const dateLabels = [...last7DaysData].reverse().map(day => day.day_name);
        const attendanceValues = [...last7DaysData].reverse().map(day => day.attended ? 1 : 0);
        
        // Create a gradient for the bars
        const barGradient = createGradient(barCtx, 'rgba(76, 201, 240, 0.9)', 'rgba(67, 97, 238, 0.7)');
        
        new Chart(barCtx, {
            type: 'bar',
            data: {
                labels: dateLabels,
                datasets: [{
                    label: 'Attendance Status',
                    data: attendanceValues,
                    backgroundColor: barGradient,
                    borderColor: 'rgba(67, 97, 238, 1)',
                    borderWidth: 1,
                    borderRadius: 6,
                    barPercentage: 0.6,
                    categoryPercentage: 0.8
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                scales: {
                    y: {
                        beginAtZero: true,
                        max: 1,
                        grid: {
                            display: true,
                            color: 'rgba(0, 0, 0, 0.05)'
                        },
                        ticks: {
                            stepSize: 1,
                            callback: function(value) {
                                return value === 0 ? 'Absent' : 'Present';
                            },
                            font: {
                                weight: 'bold'
                            }
                        }
                    },
                    x: {
                        grid: {
                            display: false
                        },
                        ticks: {
                            font: {
                                weight: 'bold'
                            }
                        }
                    }
                },
                plugins: {
                    legend: {
                        display: false
                    },
                    tooltip: {
                        callbacks: {
                            title: function(context) {
                                return context[0].label;
                            },
                            label: function(context) {
                                return context.parsed.y === 0 ? '😞 Absent' : '✅ Present';
                            }
                        }
                    }
                }
            }
        });
    }
    
    // 2. Enhanced Attendance Percentage Pie Chart
    if (document.getElementById('attendancePercentageChart')) {
        const pieCtx = document.getElementById('attendancePercentageChart').getContext('2d');
        
        new Chart(pieCtx, {
            type: 'doughnut',
            data: {
                labels: ['Present', 'Absent'],
                datasets: [{
                    data: [attendancePercentage, 100 - attendancePercentage],
                    backgroundColor: ['#4cc9f0', '#f72585'],
                    borderColor: 'rgba(255, 255, 255, 0.8)',
                    borderWidth: 2,
                    hoverOffset: 10
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                cutout: '65%',
                plugins: {
                    legend: {
                        position: 'bottom',
                        labels: {
                            padding: 20,
                            usePointStyle: true,
                            pointStyle: 'circle',
                            font: {
                                size: 14,
                                weight: 'bold'
                            }
                        }
                    },
                    tooltip: {
                        callbacks: {
                            label: function(context) {
                                return context.label + ': ' + context.parsed.toFixed(1) + '%';
                            }
                        }
                    }
                }
            }
        });
    }
    
    // 3. Monthly Attendance Trend Chart
    if (document.getElementById('monthlyTrendChart')) {
        const trendCtx = document.getElementById('monthlyTrendChart').getContext('2d');
        
        // Prepare data for Chart.js
        const labels = [];
        const data = [];
        
        // Sort by date (oldest to newest)
        attendanceData.sort((a, b) => new Date(a.date_str) - new Date(b.date_str));
        
        // Get the last 30 days of data (or less if not available)
        const lastMonthData = attendanceData.slice(-30);
        
        for (const item of lastMonthData) {
            // Format the date for display
            const date = new Date(item.date_str);
            const formattedDate = `${date.getDate()}/${date.getMonth() + 1}`;
            
            labels.push(formattedDate);
            data.push(item.count);
        }
        
        // Create gradient for the area
        const areaGradient = createGradient(trendCtx, 'rgba(67, 97, 238, 0.6)', 'rgba(67, 97, 238, 0.0)');
        
        new Chart(trendCtx, {
            type: 'line',
            data: {
                labels: labels,
                datasets: [{
                    label: 'Attendance Count',
                    data: data,
                    backgroundColor: areaGradient,
                    borderColor: '#4361ee',
                    borderWidth: 3,
                    tension: 0.4,
                    fill: true,
                    pointBackgroundColor: '#4361ee',
                    pointBorderColor: '#fff',
                    pointBorderWidth: 2,
                    pointRadius: 4,
                    pointHoverRadius: 6
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                scales: {
                    y: {
                        beginAtZero: true,
                        grid: {
                            color: 'rgba(0, 0, 0, 0.05)'
                        },
                        ticks: {
                            precision: 0,
                            font: {
                                weight: 'bold'
                            }
                        }
                    },
                    x: {
                        grid: {
                            display: false
                        },
                        ticks: {
                            maxTicksLimit: 10,
                            font: {
                                weight: 'bold'
                            }
                        }
                    }
                },
                plugins: {
                    legend: {
                        display: false
                    },
                    tooltip: {
                        callbacks: {
                            title: function(context) {
                                return 'Date: ' + context[0].label;
                            },
                            label: function(context) {
                                return 'Count: ' + context.parsed.y;
                            }
                        }
                    }
                }
            }
        });
    }
    
    // 4. Weekly Performance Chart (Radar Chart)
    if (document.getElementById('weeklyPerformanceChart')) {
        const radarCtx = document.getElementById('weeklyPerformanceChart').getContext('2d');
        
        // Create data for the radar chart based on the days of the week
        const daysOfWeek = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'];
        
        // Count attendance by day of week from all attendance data
        const dayCountMap = {};
        const dayTotalMap = {};
        
        // Initialize counters for each day
        daysOfWeek.forEach(day => {
            dayCountMap[day] = 0;
            dayTotalMap[day] = 0;
        });
        
        // Process all attendance data
        attendanceData.forEach(item => {
            const date = new Date(item.date_str);
            const dayName = date.toLocaleDateString('en-US', { weekday: 'long' });
            dayCountMap[dayName] += item.count;
            dayTotalMap[dayName] += 1; // Increment total days for this weekday
        });
        
        // Calculate percentage for each day (or 0 if no data)
        const dayPercentages = daysOfWeek.map(day => {
            if (dayTotalMap[day] === 0) return 0;
            return (dayCountMap[day] / dayTotalMap[day]) * 100;
        });
        
        new Chart(radarCtx, {
            type: 'radar',
            data: {
                labels: daysOfWeek,
                datasets: [{
                    label: 'Attendance Rate',
                    data: dayPercentages,
                    backgroundColor: 'rgba(76, 201, 240, 0.3)',
                    borderColor: '#4cc9f0',
                    borderWidth: 2,
                    pointBackgroundColor: '#4361ee',
                    pointBorderColor: '#fff',
                    pointHoverBackgroundColor: '#fff',
                    pointHoverBorderColor: '#4361ee',
                    pointRadius: 4
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                scales: {
                    r: {
                        beginAtZero: true,
                        max: 100,
                        ticks: {
                            display: false,
                            stepSize: 20
                        },
                        pointLabels: {
                            font: {
                                weight: 'bold'
                            }
                        },
                        grid: {
                            color: 'rgba(0, 0, 0, 0.1)'
                        },
                        angleLines: {
                            color: 'rgba(0, 0, 0, 0.1)'
                        }
                    }
                },
                plugins: {
                    legend: {
                        display: false
                    },
                    tooltip: {
                        callbacks: {
                            label: function(context) {
                                return context.label + ': ' + context.parsed.toFixed(1) + '%';
                            }
                        }
                    }
                }
            }
        });
    }
});
