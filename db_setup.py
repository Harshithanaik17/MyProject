import sqlite3

# ✅ Connect to SQLite database (Creates if it doesn’t exist)
conn = sqlite3.connect("carbon_footprint.db")
cursor = conn.cursor()

# ✅ Create Users table
cursor.execute("""
CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE NOT NULL,
    email TEXT UNIQUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
""")

# ✅ Create Trips table (To track CO₂ emissions for each trip)
cursor.execute("""
CREATE TABLE IF NOT EXISTS trips (
    trip_id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    start_location TEXT,
    end_location TEXT,
    distance_km REAL,
    co2_emission REAL,
    eco_mode_used TEXT,
    date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(user_id)
)
""")

# ✅ Create Green Points table (To store eco-friendly points)
cursor.execute("""
CREATE TABLE IF NOT EXISTS green_points (
    point_id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    points_earned INTEGER,
    reason TEXT,
    date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(user_id)
)
""")

# ✅ Create Leaderboard table (For ranking users by green points)
cursor.execute("""
CREATE TABLE IF NOT EXISTS leaderboard (
    user_id INTEGER PRIMARY KEY,
    username TEXT,
    total_points INTEGER DEFAULT 0,
    rank INTEGER,
    FOREIGN KEY (user_id) REFERENCES users(user_id)
)
""")

# ✅ Commit changes & close connection
conn.commit()
conn.close()

print("✅ Database setup completed! Tables created successfully.")
