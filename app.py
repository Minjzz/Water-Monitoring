from flask import Flask, request, render_template, jsonify
import mysql.connector
from mysql.connector import Error
import serial
from serial.tools import list_ports
import threading
import time
from datetime import datetime, timedelta

app = Flask(__name__)

# ---------- DATABASE POOL ----------
db_config = {
    "host": "localhost",
    "user": "root",
    "password": "",
    "database": "water_monitoring"
}

def get_db_connection():
    """Get a fresh database connection"""
    return mysql.connector.connect(**db_config)

# Initialize connection for serial thread
db = get_db_connection()

# ---------- SERIAL ----------
SERIAL_PORT = "COM3"   # CHANGE THIS
BAUD_RATE = 9600

# ---------- READ SERIAL ----------
def read_serial():
    ser = None
    retry_count = 0
    max_retries = 10
    
    # Attempt to open serial port with retries
    while ser is None and retry_count < max_retries:
        try:
            ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=1)
            print(f"✓ Successfully opened {SERIAL_PORT}")
            time.sleep(2)
        except serial.SerialException as e:
            retry_count += 1
            print(f"[{retry_count}/{max_retries}] Could not open {SERIAL_PORT}: {e}")
            available = [p.device for p in list_ports.comports()]
            print(f"Available ports: {available}")
            print("Retrying in 5 seconds... (Close other serial apps or ensure USB is connected)")
            time.sleep(5)
    
    if ser is None:
        print(f"✗ Failed to open {SERIAL_PORT} after {max_retries} attempts. Serial thread stopping.")
        return
    
    # Read loop with error handling
    while True:
        try:
            raw = ser.readline()
            if not raw:
                continue
            line = raw.decode(errors='ignore').strip()
            
            # DEBUG: Print all lines received
            print(f"[DEBUG] Received: {repr(line)}")

            # Parse format: "Level: MEDIUM | 32%"
            if "Level:" in line and "|" in line:
                try:
                    # Extract level and percentage
                    parts = line.split("|")
                    level_part = parts[0].replace("Level:", "").strip()  # e.g., "MEDIUM"
                    percent_part = parts[1].strip().replace("%", "").strip()  # e.g., "32"
                    
                    print(f"[DEBUG] Parsed: level={level_part}, percent={percent_part}")

                    cursor = db.cursor()
                    sql = "INSERT INTO water_levels (sensor_value, water_level) VALUES (%s, %s)"
                    cursor.execute(sql, (percent_part, level_part))
                    db.commit()
                    cursor.close()

                    print(f"✓ Saved: {percent_part}%, {level_part}")
                except (IndexError, ValueError) as e:
                    print(f"[DEBUG] Failed to parse line: {e}")
            elif "," in line:
                # Fallback to original comma-separated format
                parts = line.split(",", 1)
                if len(parts) == 2:
                    value, level = parts
                    print(f"[DEBUG] Parsed (comma format): value={value}, level={level}")

                    cursor = db.cursor()
                    sql = "INSERT INTO water_levels (sensor_value, water_level) VALUES (%s, %s)"
                    cursor.execute(sql, (value, level))
                    db.commit()
                    cursor.close()

                    print(f"✓ Saved: {value}, {level}")
                else:
                    print(f"[DEBUG] Could not split into 2 parts: {parts}")
            else:
                print(f"[DEBUG] Line format not recognized: {repr(line)}")
        except serial.SerialException as e:
            print(f"Serial read error: {e}")
            time.sleep(1)
        except Exception as e:
            print(f"Unexpected error in read loop: {type(e).__name__}: {e}")
            import traceback
            traceback.print_exc()
            time.sleep(1)

# ---------- START SERIAL THREAD ----------
threading.Thread(target=read_serial, daemon=True).start()

# ---------- DASHBOARD ----------
@app.route("/")
def index():
    cursor = db.cursor(dictionary=True)
    cursor.execute("SELECT * FROM water_levels ORDER BY id DESC")
    data = cursor.fetchall()
    cursor.close()
    return render_template("index.html", data=data)

@app.route("/api/data")
def get_data():
    """Return latest water level data as JSON with pagination and delta support"""
    try:
        page = int(request.args.get('page', 1))
        limit = int(request.args.get('limit', 50))
        since_id = int(request.args.get('since_id', 0))  # For delta updates
        
        # Validate params
        page = max(1, page)
        limit = min(100, max(1, limit))  # Cap at 100 records
        
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        
        # Delta query: only fetch newer records
        if since_id > 0:
            cursor.execute(
                "SELECT * FROM water_levels WHERE id > %s ORDER BY id DESC LIMIT %s",
                (since_id, limit)
            )
        else:
            # Pagination
            offset = (page - 1) * limit
            cursor.execute(
                "SELECT * FROM water_levels ORDER BY id DESC LIMIT %s OFFSET %s",
                (limit, offset)
            )
        
        data = cursor.fetchall()
        
        # Get max ID for next delta
        cursor.execute("SELECT MAX(id) as max_id FROM water_levels")
        max_id = cursor.fetchone()['max_id'] or 0
        
        # Get total count
        cursor.execute("SELECT COUNT(*) as total FROM water_levels")
        total = cursor.fetchone()['total']
        
        cursor.close()
        conn.close()
        
        return {
            "data": data,
            "total": total,
            "page": page,
            "limit": limit,
            "max_id": max_id,
            "timestamp": time.time()
        }
    except Exception as e:
        print(f"[ERROR] API data fetch failed: {e}")
        return {"error": str(e), "data": []}, 500

@app.route("/api/stats")
def get_stats():
    """Return database statistics"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        
        cursor.execute("""
            SELECT 
                COUNT(*) as total_records,
                MIN(created_at) as oldest_record,
                MAX(created_at) as newest_record,
                AVG(CAST(sensor_value AS FLOAT)) as avg_level,
                MAX(CAST(sensor_value AS FLOAT)) as max_level,
                MIN(CAST(sensor_value AS FLOAT)) as min_level
            FROM water_levels
        """)
        stats = cursor.fetchone()
        
        cursor.close()
        conn.close()
        
        return {"stats": stats, "timestamp": time.time()}
    except Exception as e:
        return {"error": str(e)}, 500

@app.route("/api/cleanup", methods=["POST"])
def cleanup_old_data():
    """Delete records older than 30 days (optional manual cleanup)"""
    try:
        days_old = int(request.args.get('days', 30))
        
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute(
            "DELETE FROM water_levels WHERE created_at < DATE_SUB(NOW(), INTERVAL %s DAY)",
            (days_old,)
        )
        deleted = cursor.rowcount
        conn.commit()
        cursor.close()
        conn.close()
        
        print(f"[INFO] Deleted {deleted} records older than {days_old} days")
        return {"deleted": deleted, "message": f"Removed {deleted} old records"}
    except Exception as e:
        return {"error": str(e)}, 500

if __name__ == "__main__":
    import sys
    # Flush output immediately
    sys.stdout.flush()
    
    print("[INFO] Starting Water Monitoring System...")
    sys.stdout.flush()
    
    # Initialize database indexes on startup
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        # Add index on id for faster delta queries
        try:
            cursor.execute("ALTER TABLE water_levels ADD INDEX idx_id (id)")
            print("[INFO] Created index idx_id")
        except:
            pass
        
        # Add index on created_at for time-range queries
        try:
            cursor.execute("ALTER TABLE water_levels ADD INDEX idx_created_at (created_at)")
            print("[INFO] Created index idx_created_at")
        except:
            pass
        
        cursor.close()
        conn.close()
        print("[INFO] Database indexes ready")
        sys.stdout.flush()
    except Exception as e:
        print(f"[WARNING] Database setup: {e}")
        sys.stdout.flush()
    
    print("[INFO] Starting Flask server on http://127.0.0.1:5000")
    sys.stdout.flush()
    app.run(debug=False, use_reloader=False, host='127.0.0.1', port=5000)
