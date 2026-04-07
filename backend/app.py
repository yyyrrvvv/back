from flask import Flask, jsonify, request, render_template_string
from flask_cors import CORS
from datetime import datetime, timedelta
import json
import os

app = Flask(__name__)
CORS(app)

# In-memory storage (replace with database in production)
visits_db = {}
clients_db = {}
analytics_db = []

# HTML Templates
MASTER_INTERFACE_TEMPLATE = """
<!DOCTYPE html>
<html lang="ru">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Мобильный Детейлинг - Интерфейс Мастера</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; background: #f5f5f5; }
        .container { max-width: 1200px; margin: 0 auto; padding: 20px; }
        .header { background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 20px; border-radius: 10px; margin-bottom: 20px; }
        .card { background: white; border-radius: 10px; padding: 20px; margin-bottom: 20px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }
        .btn { padding: 12px 24px; border: none; border-radius: 5px; cursor: pointer; font-size: 16px; margin: 5px; }
        .btn-primary { background: #667eea; color: white; }
        .btn-success { background: #28a745; color: white; }
        .btn-warning { background: #ffc107; color: #333; }
        .timer { font-size: 48px; font-weight: bold; text-align: center; color: #667eea; margin: 20px 0; }
        .stage { border-left: 4px solid #667eea; padding-left: 15px; margin: 15px 0; }
        .stage.active { border-left-color: #28a745; }
        .photo-upload { border: 2px dashed #ccc; padding: 20px; text-align: center; margin: 10px 0; border-radius: 5px; }
        .progress-bar { width: 100%; height: 10px; background: #e0e0e0; border-radius: 5px; overflow: hidden; margin: 10px 0; }
        .progress-fill { height: 100%; background: linear-gradient(90deg, #667eea, #764ba2); transition: width 0.3s; }
        input, textarea, select { width: 100%; padding: 10px; margin: 10px 0; border: 1px solid #ddd; border-radius: 5px; }
        .hidden { display: none; }
        .checklist-item { display: flex; align-items: center; margin: 10px 0; }
        .checklist-item input[type="checkbox"] { width: auto; margin-right: 10px; }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🚗 Мобильный Детейлинг</h1>
            <p>Интерфейс мастера</p>
        </div>

        <!-- Client Card -->
        <div class="card" id="clientCard">
            <h2>📋 Карточка клиента</h2>
            <div id="clientInfo">
                <p><strong>Имя:</strong> <span id="clientName">Загрузка...</span></p>
                <p><strong>Телефон:</strong> <span id="clientPhone"></span></p>
                <p><strong>Автомобиль:</strong> <span id="carModel"></span></p>
                <p><strong>Адрес:</strong> <span id="address"></span></p>
                <p><strong>Услуга:</strong> <span id="service"></span></p>
            </div>
        </div>

        <!-- Timer & Stages -->
        <div class="card">
            <h2>⏱️ Таймер визита</h2>
            <div class="timer" id="mainTimer">00:00:00</div>
            
            <div class="stage" id="stage1">
                <h3>1️⃣ Предварительный этап</h3>
                <p>Отведено времени: <span id="preliminaryTime">30</span> мин</p>
                <div class="progress-bar"><div class="progress-fill" id="preliminaryProgress" style="width: 0%"></div></div>
                <div class="photo-upload">
                    <h4>📸 Загрузите фото автомобиля:</h4>
                    <input type="file" id="photoFront" accept="image/*" multiple>
                    <label>Передняя часть</label>
                    <input type="file" id="photoRear" accept="image/*" multiple>
                    <label>Задняя часть</label>
                    <input type="file" id="photoLeft" accept="image/*" multiple>
                    <label>Левая сторона</label>
                    <input type="file" id="photoRight" accept="image/*" multiple>
                    <label>Правая сторона</label>
                    <input type="file" id="photoInterior" accept="image/*" multiple>
                    <label>Салон</label>
                </div>
                <button class="btn btn-primary" onclick="completeStage('preliminary')">✅ Завершить предварительный этап</button>
            </div>

            <div class="stage hidden" id="stage2">
                <h3>2️⃣ Основной этап</h3>
                <div class="checklist-item">
                    <input type="checkbox" id="interiorCheck">
                    <label for="interiorCheck">🧹 Интерьер (чистка салона)</label>
                </div>
                <div class="checklist-item">
                    <input type="checkbox" id="exteriorCheck">
                    <label for="exteriorCheck">🚿 Экстерьер (мойка кузова)</label>
                </div>
                <textarea id="workNotes" placeholder="📝 Заметки о выполненной работе..."></textarea>
                <button class="btn btn-primary" onclick="completeStage('main')">✅ Завершить основной этап</button>
            </div>

            <div class="stage hidden" id="stage3">
                <h3>3️⃣ Этап приемки</h3>
                <p>🎉 Работа завершена! Проведите финальный осмотр с клиентом.</p>
                <textarea id="acceptanceNotes" placeholder="📝 Комментарии при приемке..."></textarea>
                <button class="btn btn-success" onclick="completeVisit()">✅ Завершить визит</button>
            </div>

            <button class="btn btn-warning" id="startBtn" onclick="startVisit()">🚀 Начать работу</button>
        </div>

        <!-- Generate Link -->
        <div class="card">
            <h3>🔗 Ссылка для клиента</h3>
            <p>Отправьте эту ссылку клиенту для просмотра работы и оставления отзыва:</p>
            <input type="text" id="clientLink" readonly value="">
            <button class="btn btn-primary" onclick="copyLink()">📋 Копировать ссылку</button>
        </div>
    </div>

    <script>
        let visitId = localStorage.getItem('currentVisitId') || 'visit_' + Date.now();
        let startTime = null;
        let timerInterval = null;
        let currentStage = 'not_started';

        // Load client data from YClients (simulated)
        async function loadClientData() {
            try {
                const response = await fetch('/api/yclients/client?visit_id=' + visitId);
                const data = await response.json();
                if (data.success) {
                    document.getElementById('clientName').textContent = data.client.name;
                    document.getElementById('clientPhone').textContent = data.client.phone;
                    document.getElementById('carModel').textContent = data.client.car_model;
                    document.getElementById('address').textContent = data.client.address;
                    document.getElementById('service').textContent = data.client.service;
                }
            } catch (e) {
                console.log('Using demo data');
                document.getElementById('clientName').textContent = 'Иван Петров';
                document.getElementById('clientPhone').textContent = '+7 (999) 123-45-67';
                document.getElementById('carModel').textContent = 'BMW X5';
                document.getElementById('address').textContent = 'ул. Примерная, д. 10';
                document.getElementById('service').textContent = 'Комплексный детейлинг';
            }
            
            // Generate client link
            const clientLink = window.location.origin + '/client/' + visitId;
            document.getElementById('clientLink').value = clientLink;
        }

        function startVisit() {
            startTime = new Date();
            currentStage = 'preliminary';
            document.getElementById('startBtn').classList.add('hidden');
            document.getElementById('stage1').classList.remove('hidden');
            document.getElementById('stage1').classList.add('active');
            
            timerInterval = setInterval(updateTimer, 1000);
            
            // Save visit start
            fetch('/api/visit/start', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({visit_id: visitId, start_time: startTime.toISOString()})
            });
        }

        function updateTimer() {
            if (!startTime) return;
            const now = new Date();
            const diff = Math.floor((now - startTime) / 1000);
            const hours = Math.floor(diff / 3600).toString().padStart(2, '0');
            const minutes = Math.floor((diff % 3600) / 60).toString().padStart(2, '0');
            const seconds = (diff % 60).toString().padStart(2, '0');
            document.getElementById('mainTimer').textContent = `${hours}:${minutes}:${seconds}`;
            
            // Update preliminary stage progress
            if (currentStage === 'preliminary') {
                const elapsed = diff / 60; // minutes
                const total = 30; // allocated time
                const progress = Math.min((elapsed / total) * 100, 100);
                document.getElementById('preliminaryProgress').style.width = progress + '%';
                
                if (elapsed > total) {
                    document.getElementById('preliminaryProgress').style.background = '#ffc107';
                }
            }
        }

        function completeStage(stage) {
            if (stage === 'preliminary') {
                document.getElementById('stage1').classList.remove('active');
                document.getElementById('stage1').classList.add('hidden');
                document.getElementById('stage2').classList.remove('hidden');
                document.getElementById('stage2').classList.add('active');
                currentStage = 'main';
            } else if (stage === 'main') {
                document.getElementById('stage2').classList.remove('active');
                document.getElementById('stage2').classList.add('hidden');
                document.getElementById('stage3').classList.remove('hidden');
                document.getElementById('stage3').classList.add('active');
                currentStage = 'acceptance';
            }
        }

        function completeVisit() {
            clearInterval(timerInterval);
            const endTime = new Date();
            
            const visitData = {
                visit_id: visitId,
                end_time: endTime.toISOString(),
                notes: document.getElementById('workNotes').value,
                acceptance_notes: document.getElementById('acceptanceNotes').value,
                interior_done: document.getElementById('interiorCheck').checked,
                exterior_done: document.getElementById('exteriorCheck').checked
            };
            
            fetch('/api/visit/complete', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify(visitData)
            }).then(() => {
                alert('✅ Визит завершен! Ссылка отправлена клиенту.');
            });
        }

        function copyLink() {
            const linkInput = document.getElementById('clientLink');
            linkInput.select();
            document.execCommand('copy');
            alert('📋 Ссылка скопирована!');
        }

        // Initialize
        loadClientData();
    </script>
</body>
</html>
"""

CLIENT_REVIEW_TEMPLATE = """
<!DOCTYPE html>
<html lang="ru">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Оценка качества работ</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); min-height: 100vh; display: flex; align-items: center; justify-content: center; }
        .container { background: white; border-radius: 20px; padding: 40px; max-width: 600px; width: 90%; box-shadow: 0 10px 40px rgba(0,0,0,0.2); }
        h1 { color: #667eea; margin-bottom: 20px; text-align: center; }
        .rating { display: flex; justify-content: center; gap: 10px; margin: 20px 0; }
        .star { font-size: 48px; cursor: pointer; color: #ddd; transition: color 0.3s; }
        .star.active { color: #ffc107; }
        textarea { width: 100%; padding: 15px; border: 2px solid #ddd; border-radius: 10px; margin: 20px 0; font-size: 16px; resize: vertical; }
        .btn { width: 100%; padding: 15px; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; border: none; border-radius: 10px; font-size: 18px; cursor: pointer; }
        .photos { display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 10px; margin: 20px 0; }
        .photo-card { border: 1px solid #ddd; border-radius: 10px; overflow: hidden; }
        .photo-card img { width: 100%; height: 150px; object-fit: cover; }
        .info { background: #f5f5f5; padding: 15px; border-radius: 10px; margin: 20px 0; }
    </style>
</head>
<body>
    <div class="container">
        <h1>⭐ Оцените качество работ</h1>
        
        <div class="info">
            <p><strong>Дата:</strong> <span id="visitDate"></span></p>
            <p><strong>Мастер:</strong> <span id="masterName"></span></p>
            <p><strong>Услуга:</strong> <span id="serviceName"></span></p>
        </div>

        <h3>📸 Фото выполненных работ:</h3>
        <div class="photos" id="workPhotos">
            <!-- Photos will be loaded here -->
        </div>

        <h3>Ваша оценка:</h3>
        <div class="rating" id="ratingStars">
            <span class="star" data-rating="1">★</span>
            <span class="star" data-rating="2">★</span>
            <span class="star" data-rating="3">★</span>
            <span class="star" data-rating="4">★</span>
            <span class="star" data-rating="5">★</span>
        </div>

        <textarea id="reviewText" rows="4" placeholder="Напишите ваш отзыв о качестве работ..."></textarea>
        
        <button class="btn" onclick="submitReview()">Отправить отзыв</button>
    </div>

    <script>
        const visitId = window.location.pathname.split('/').pop();
        let selectedRating = 0;

        // Load visit data
        async function loadVisitData() {
            try {
                const response = await fetch('/api/visit/' + visitId);
                const data = await response.json();
                if (data.success) {
                    document.getElementById('visitDate').textContent = new Date(data.visit.start_time).toLocaleDateString('ru-RU');
                    document.getElementById('masterName').textContent = data.visit.master_name || 'Мастер';
                    document.getElementById('serviceName').textContent = data.visit.service;
                    
                    // Load photos (simulated)
                    const photosContainer = document.getElementById('workPhotos');
                    for (let i = 1; i <= 5; i++) {
                        photosContainer.innerHTML += `
                            <div class="photo-card">
                                <img src="https://via.placeholder.com/150?text=Photo+${i}" alt="Work photo ${i}">
                            </div>
                        `;
                    }
                }
            } catch (e) {
                console.log('Demo mode');
                document.getElementById('visitDate').textContent = new Date().toLocaleDateString('ru-RU');
                document.getElementById('masterName').textContent = 'Алексей';
                document.getElementById('serviceName').textContent = 'Комплексный детейлинг';
            }
        }

        // Star rating
        document.querySelectorAll('.star').forEach(star => {
            star.addEventListener('click', () => {
                selectedRating = parseInt(star.dataset.rating);
                document.querySelectorAll('.star').forEach((s, index) => {
                    s.classList.toggle('active', index < selectedRating);
                });
            });
        });

        function submitReview() {
            if (selectedRating === 0) {
                alert('Пожалуйста, выберите оценку!');
                return;
            }

            const review = {
                visit_id: visitId,
                rating: selectedRating,
                comment: document.getElementById('reviewText').value,
                timestamp: new Date().toISOString()
            };

            fetch('/api/review/submit', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify(review)
            }).then(() => {
                alert('✅ Спасибо за ваш отзыв!');
                location.reload();
            });
        }

        loadVisitData();
    </script>
</body>
</html>
"""

ADMIN_DASHBOARD_TEMPLATE = """
<!DOCTYPE html>
<html lang="ru">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Админ-панель - Мобильный Детейлинг</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; background: #f5f5f5; }
        .container { max-width: 1400px; margin: 0 auto; padding: 20px; }
        .header { background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 30px; border-radius: 10px; margin-bottom: 20px; }
        .stats-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(250px, 1fr)); gap: 20px; margin-bottom: 20px; }
        .stat-card { background: white; padding: 25px; border-radius: 10px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }
        .stat-value { font-size: 36px; font-weight: bold; color: #667eea; }
        .stat-label { color: #666; margin-top: 5px; }
        .card { background: white; border-radius: 10px; padding: 20px; margin-bottom: 20px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }
        table { width: 100%; border-collapse: collapse; }
        th, td { padding: 15px; text-align: left; border-bottom: 1px solid #eee; }
        th { background: #f8f9fa; font-weight: 600; }
        .status { padding: 5px 15px; border-radius: 20px; font-size: 14px; }
        .status-active { background: #d4edda; color: #155724; }
        .status-completed { background: #cce5ff; color: #004085; }
        .status-pending { background: #fff3cd; color: #856404; }
        .chart-container { height: 300px; margin: 20px 0; }
        .btn { padding: 10px 20px; border: none; border-radius: 5px; cursor: pointer; }
        .btn-primary { background: #667eea; color: white; }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>📊 Админ-панель</h1>
            <p>Контроль и аналитика работы мастеров</p>
        </div>

        <!-- Key Metrics -->
        <div class="stats-grid">
            <div class="stat-card">
                <div class="stat-value" id="totalVisits">0</div>
                <div class="stat-label">Всего визитов</div>
            </div>
            <div class="stat-card">
                <div class="stat-value" id="avgRating">0.0</div>
                <div class="stat-label">Средний рейтинг</div>
            </div>
            <div class="stat-card">
                <div class="stat-value" id="todayVisits">0</div>
                <div class="stat-label">Визитов сегодня</div>
            </div>
            <div class="stat-card">
                <div class="stat-value" id="avgDuration">0</div>
                <div class="stat-label">Среднее время (мин)</div>
            </div>
        </div>

        <!-- Active Visits -->
        <div class="card">
            <h2>🔴 Активные визиты</h2>
            <table>
                <thead>
                    <tr>
                        <th>Клиент</th>
                        <th>Мастер</th>
                        <th>Начало</th>
                        <th>Этап</th>
                        <th>Статус</th>
                        <th>Действия</th>
                    </tr>
                </thead>
                <tbody id="activeVisitsTable">
                    <!-- Will be populated dynamically -->
                </tbody>
            </table>
        </div>

        <!-- Recent Reviews -->
        <div class="card">
            <h2>⭐ Последние отзывы</h2>
            <table>
                <thead>
                    <tr>
                        <th>Клиент</th>
                        <th>Рейтинг</th>
                        <th>Комментарий</th>
                        <th>Дата</th>
                    </tr>
                </thead>
                <tbody id="reviewsTable">
                    <!-- Will be populated dynamically -->
                </tbody>
            </table>
        </div>

        <!-- Analytics Chart -->
        <div class="card">
            <h2>📈 Статистика по дням</h2>
            <div class="chart-container">
                <canvas id="visitsChart"></canvas>
            </div>
        </div>
    </div>

    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <script>
        async function loadDashboard() {
            try {
                const response = await fetch('/api/admin/analytics');
                const data = await response.json();
                
                if (data.success) {
                    document.getElementById('totalVisits').textContent = data.analytics.total_visits;
                    document.getElementById('avgRating').textContent = data.analytics.avg_rating.toFixed(1);
                    document.getElementById('todayVisits').textContent = data.analytics.today_visits;
                    document.getElementById('avgDuration').textContent = data.analytics.avg_duration;
                    
                    // Populate active visits
                    const activeTable = document.getElementById('activeVisitsTable');
                    data.analytics.active_visits.forEach(visit => {
                        activeTable.innerHTML += `
                            <tr>
                                <td>${visit.client_name}</td>
                                <td>${visit.master_name}</td>
                                <td>${new Date(visit.start_time).toLocaleTimeString()}</td>
                                <td>${visit.current_stage}</td>
                                <td><span class="status status-active">В процессе</span></td>
                                <td><button class="btn btn-primary" onclick="viewVisit('${visit.id}')">Просмотр</button></td>
                            </tr>
                        `;
                    });
                    
                    // Populate reviews
                    const reviewsTable = document.getElementById('reviewsTable');
                    data.analytics.recent_reviews.forEach(review => {
                        const stars = '★'.repeat(review.rating) + '☆'.repeat(5 - review.rating);
                        reviewsTable.innerHTML += `
                            <tr>
                                <td>${review.client_name}</td>
                                <td style="color: #ffc107;">${stars}</td>
                                <td>${review.comment}</td>
                                <td>${new Date(review.timestamp).toLocaleDateString()}</td>
                            </tr>
                        `;
                    });
                    
                    // Create chart
                    const ctx = document.getElementById('visitsChart').getContext('2d');
                    new Chart(ctx, {
                        type: 'line',
                        data: {
                            labels: data.analytics.daily_stats.map(d => d.date),
                            datasets: [{
                                label: 'Количество визитов',
                                data: data.analytics.daily_stats.map(d => d.count),
                                borderColor: '#667eea',
                                backgroundColor: 'rgba(102, 126, 234, 0.1)',
                                fill: true,
                                tension: 0.4
                            }]
                        },
                        options: {
                            responsive: true,
                            maintainAspectRatio: false
                        }
                    });
                }
            } catch (e) {
                console.log('Demo mode - using sample data');
                // Demo data
                document.getElementById('totalVisits').textContent = '156';
                document.getElementById('avgRating').textContent = '4.7';
                document.getElementById('todayVisits').textContent = '8';
                document.getElementById('avgDuration').textContent = '145';
            }
        }

        function viewVisit(visitId) {
            window.open('/admin/visit/' + visitId, '_blank');
        }

        loadDashboard();
    </script>
</body>
</html>
"""

@app.route('/')
def master_interface():
    return render_template_string(MASTER_INTERFACE_TEMPLATE)

@app.route('/client/<visit_id>')
def client_review(visit_id):
    return render_template_string(CLIENT_REVIEW_TEMPLATE)

@app.route('/admin')
def admin_dashboard():
    return render_template_string(ADMIN_DASHBOARD_TEMPLATE)

@app.route('/api/yclients/client')
def get_yclients_client():
    # Simulate YClients API integration
    visit_id = request.args.get('visit_id')
    return jsonify({
        'success': True,
        'client': {
            'name': 'Иван Петров',
            'phone': '+7 (999) 123-45-67',
            'car_model': 'BMW X5',
            'address': 'ул. Примерная, д. 10',
            'service': 'Комплексный детейлинг'
        }
    })

@app.route('/api/visit/start', methods=['POST'])
def start_visit():
    data = request.json
    visit_id = data.get('visit_id')
    visits_db[visit_id] = {
        'id': visit_id,
        'start_time': data.get('start_time'),
        'status': 'in_progress',
        'current_stage': 'preliminary'
    }
    return jsonify({'success': True, 'visit_id': visit_id})

@app.route('/api/visit/complete', methods=['POST'])
def complete_visit():
    data = request.json
    visit_id = data.get('visit_id')
    if visit_id in visits_db:
        visits_db[visit_id].update({
            'end_time': data.get('end_time'),
            'status': 'completed',
            'notes': data.get('notes'),
            'acceptance_notes': data.get('acceptance_notes')
        })
    return jsonify({'success': True})

@app.route('/api/visit/<visit_id>')
def get_visit(visit_id):
    visit = visits_db.get(visit_id, {})
    return jsonify({
        'success': True,
        'visit': {
            'start_time': visit.get('start_time', datetime.now().isoformat()),
            'master_name': 'Алексей',
            'service': 'Комплексный детейлинг'
        }
    })

@app.route('/api/review/submit', methods=['POST'])
def submit_review():
    data = request.json
    analytics_db.append(data)
    return jsonify({'success': True})

@app.route('/api/admin/analytics')
def get_analytics():
    # Calculate analytics
    total_visits = len(visits_db)
    today_visits = sum(1 for v in visits_db.values() 
                      if datetime.fromisoformat(v.get('start_time', '2024-01-01')).date() == datetime.now().date())
    
    avg_rating = 0
    if analytics_db:
        avg_rating = sum(r.get('rating', 0) for r in analytics_db) / len(analytics_db)
    
    avg_duration = 145  # Demo value
    
    active_visits = [
        {
            'id': k,
            'client_name': 'Иван Петров',
            'master_name': 'Алексей',
            'start_time': v.get('start_time'),
            'current_stage': v.get('current_stage', 'preliminary')
        }
        for k, v in visits_db.items() if v.get('status') == 'in_progress'
    ]
    
    recent_reviews = [
        {
            'client_name': 'Клиент #' + str(i),
            'rating': r.get('rating', 5),
            'comment': r.get('comment', 'Отличная работа!'),
            'timestamp': r.get('timestamp', datetime.now().isoformat())
        }
        for i, r in enumerate(analytics_db[-5:], 1)
    ]
    
    daily_stats = [
        {'date': (datetime.now() - timedelta(days=i)).strftime('%d.%m'), 'count': 5 + i}
        for i in range(6, 0, -1)
    ]
    
    return jsonify({
        'success': True,
        'analytics': {
            'total_visits': total_visits,
            'avg_rating': avg_rating,
            'today_visits': today_visits,
            'avg_duration': avg_duration,
            'active_visits': active_visits or [{'id': 'demo', 'client_name': 'Демо клиент', 'master_name': 'Алексей', 'start_time': datetime.now().isoformat(), 'current_stage': 'main'}],
            'recent_reviews': recent_reviews or [{'client_name': 'Демо отзыв', 'rating': 5, 'comment': 'Всё понравилось!', 'timestamp': datetime.now().isoformat()}],
            'daily_stats': daily_stats
        }
    })

if __name__ == '__main__':
    print("🚀 Запуск сервера мобильного детейлинга...")
    print("📱 Мастер интерфейс: http://localhost:5000/")
    print("⭐ Клиентский отзыв: http://localhost:5000/client/visit_123")
    print("📊 Админ-панель: http://localhost:5000/admin")
    app.run(debug=False, host='0.0.0.0', port=5000, threaded=True)
