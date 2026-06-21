import os
import time
from flask import Flask, jsonify, request, render_template
import mysql.connector

app = Flask(__name__, template_folder='templates')

def get_db_connection():
    # Retry logic to wait for MySQL to start up
    retries = 10
    while retries > 0:
        try:
            conn = mysql.connector.connect(
                host=os.environ.get('DB_HOST', 'db'),
                user=os.environ.get('DB_USER', 'herouser'),
                password=os.environ.get('DB_PASSWORD', 'heropassword'),
                database=os.environ.get('DB_NAME', 'herodb')
            )
            return conn
        except mysql.connector.Error as err:
            print(f"Database connection error: {err}. Retrying in 2 seconds...")
            retries -= 1
            time.sleep(2)
    return None

def init_db():
    conn = get_db_connection()
    if conn is not None:
        try:
            cursor = conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS tasks (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    title VARCHAR(255) NOT NULL,
                    description TEXT,
                    completed BOOLEAN DEFAULT FALSE,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            conn.commit()
            cursor.close()
            conn.close()
            print("Database initialized successfully.")
        except Exception as e:
            print(f"Failed to initialize database: {e}")

# Initialize the database table when the application starts
init_db()

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/api/tasks', methods=['GET'])
def get_tasks():
    conn = get_db_connection()
    if conn is None:
        return jsonify({"status": "error", "message": "Database connection failed"}), 500
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT id, title, description, completed, DATE_FORMAT(created_at, '%Y-%m-%d %H:%i:%S') as created_at FROM tasks ORDER BY id DESC")
        tasks = cursor.fetchall()
        cursor.close()
        conn.close()
        return jsonify({"status": "success", "data": tasks})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/api/tasks', methods=['POST'])
def create_task():
    data = request.get_json()
    if not data or 'title' not in data:
        return jsonify({"status": "error", "message": "Title is required"}), 400
    
    conn = get_db_connection()
    if conn is None:
        return jsonify({"status": "error", "message": "Database connection failed"}), 500
    
    try:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO tasks (title, description, completed) VALUES (%s, %s, %s)",
            (data['title'], data.get('description', ''), data.get('completed', False))
        )
        conn.commit()
        task_id = cursor.lastrowid
        cursor.close()
        conn.close()
        return jsonify({
            "status": "success",
            "message": "Task created successfully",
            "data": {
                "id": task_id,
                "title": data['title'],
                "description": data.get('description', ''),
                "completed": data.get('completed', False)
            }
        }), 201
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/api/tasks/<int:task_id>', methods=['PUT'])
def update_task(task_id):
    data = request.get_json()
    if not data:
        return jsonify({"status": "error", "message": "Invalid payload"}), 400
    
    conn = get_db_connection()
    if conn is None:
        return jsonify({"status": "error", "message": "Database connection failed"}), 500
    
    try:
        cursor = conn.cursor()
        # Build update query dynamically based on parameters sent
        update_fields = []
        params = []
        if 'title' in data:
            update_fields.append("title = %s")
            params.append(data['title'])
        if 'description' in data:
            update_fields.append("description = %s")
            params.append(data['description'])
        if 'completed' in data:
            update_fields.append("completed = %s")
            params.append(data['completed'])
        
        if not update_fields:
            return jsonify({"status": "error", "message": "No fields to update"}), 400
        
        params.append(task_id)
        query = f"UPDATE tasks SET {', '.join(update_fields)} WHERE id = %s"
        cursor.execute(query, tuple(params))
        conn.commit()
        cursor.close()
        conn.close()
        return jsonify({"status": "success", "message": "Task updated successfully"})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/api/tasks/<int:task_id>', methods=['DELETE'])
def delete_task(task_id):
    conn = get_db_connection()
    if conn is None:
        return jsonify({"status": "error", "message": "Database connection failed"}), 500
    
    try:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM tasks WHERE id = %s", (task_id,))
        conn.commit()
        cursor.close()
        conn.close()
        return jsonify({"status": "success", "message": "Task deleted successfully"})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
