"""
database.py - Database connection manager and schema initializer
Handles all MSSQL/Azure SQL interactions via pyodbc
"""
import pyodbc
from config import Config
import hashlib
import os

def get_connection():
    """Return a live pyodbc connection to Azure SQL."""
    return pyodbc.connect(Config.CONNECTION_STRING)


def hash_password(password: str) -> str:
    """SHA-256 password hashing with a salt."""
    salt = "smartfixers_salt_2024"
    return hashlib.sha256((password + salt).encode()).hexdigest()


def init_db():
    """
    Creates all tables and seeds initial data if they do not exist.
    Safe to call on every startup (uses IF NOT EXISTS patterns).
    """
    conn = get_connection()
    cur  = conn.cursor()

    # ── Users ──────────────────────────────────────────────────────────────
    cur.execute("""
    IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='Users' AND xtype='U')
    CREATE TABLE Users (
        id       INT IDENTITY(1,1) PRIMARY KEY,
        name     NVARCHAR(100) NOT NULL,
        email    NVARCHAR(150) UNIQUE NOT NULL,
        password NVARCHAR(256) NOT NULL,
        phone    NVARCHAR(20),
        role     NVARCHAR(20) DEFAULT 'user',
        created  DATETIME DEFAULT GETDATE(),
        active   BIT DEFAULT 1
    )""")

    # ── Car Brands & Models ────────────────────────────────────────────────
    cur.execute("""
    IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='CarBrands' AND xtype='U')
    CREATE TABLE CarBrands (
        id         INT IDENTITY(1,1) PRIMARY KEY,
        brand_name NVARCHAR(100) NOT NULL
    )""")

    cur.execute("""
    IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='CarModels' AND xtype='U')
    CREATE TABLE CarModels (
        id         INT IDENTITY(1,1) PRIMARY KEY,
        brand_id   INT REFERENCES CarBrands(id),
        model_name NVARCHAR(100) NOT NULL
    )""")

    # ── Bike Brands & Models ───────────────────────────────────────────────
    cur.execute("""
    IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='BikeBrands' AND xtype='U')
    CREATE TABLE BikeBrands (
        id         INT IDENTITY(1,1) PRIMARY KEY,
        brand_name NVARCHAR(100) NOT NULL
    )""")

    cur.execute("""
    IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='BikeModels' AND xtype='U')
    CREATE TABLE BikeModels (
        id         INT IDENTITY(1,1) PRIMARY KEY,
        brand_id   INT REFERENCES BikeBrands(id),
        model_name NVARCHAR(100) NOT NULL
    )""")

    # ── Services ──────────────────────────────────────────────────────────
    cur.execute("""
    IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='Services' AND xtype='U')
    CREATE TABLE Services (
        id           INT IDENTITY(1,1) PRIMARY KEY,
        vehicle_type NVARCHAR(20) NOT NULL,  -- 'car' | 'bike'
        service_name NVARCHAR(150) NOT NULL,
        price        DECIMAL(10,2) NOT NULL
    )""")

    # ── Mechanics ─────────────────────────────────────────────────────────
    cur.execute("""
    IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='Mechanics' AND xtype='U')
    CREATE TABLE Mechanics (
        id             INT IDENTITY(1,1) PRIMARY KEY,
        name           NVARCHAR(100) NOT NULL,
        specialization NVARCHAR(100),
        rating         DECIMAL(3,1) DEFAULT 4.5,
        availability   BIT DEFAULT 1,
        phone          NVARCHAR(20),
        experience     INT DEFAULT 1
    )""")

    # ── Drivers ───────────────────────────────────────────────────────────
    cur.execute("""
    IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='Drivers' AND xtype='U')
    CREATE TABLE Drivers (
        id             INT IDENTITY(1,1) PRIMARY KEY,
        name           NVARCHAR(100) NOT NULL,
        experience     INT DEFAULT 1,
        rating         DECIMAL(3,1) DEFAULT 4.5,
        price_per_hour DECIMAL(10,2) DEFAULT 150.00,
        availability   BIT DEFAULT 1,
        phone          NVARCHAR(20),
        languages      NVARCHAR(200) DEFAULT 'English, Hindi'
    )""")

    # ── Bookings ──────────────────────────────────────────────────────────
    cur.execute("""
    IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='Bookings' AND xtype='U')
    CREATE TABLE Bookings (
        id             INT IDENTITY(1,1) PRIMARY KEY,
        user_id        INT REFERENCES Users(id),
        service_type   NVARCHAR(50) NOT NULL,   -- 'car'|'bike'|'driver'
        vehicle_brand  NVARCHAR(100),
        vehicle_model  NVARCHAR(100),
        service_name   NVARCHAR(150),
        booking_date   DATE,
        booking_time   TIME,
        visit_type     NVARCHAR(50),            -- 'home'|'workshop'
        pickup_location NVARCHAR(255),
        drop_location   NVARCHAR(255),
        status         NVARCHAR(30) DEFAULT 'pending',
        price          DECIMAL(10,2),
        mechanic_id    INT,
        driver_id      INT,
        created        DATETIME DEFAULT GETDATE(),
        notes          NVARCHAR(500)
    )""")

    conn.commit()

    # ── Seed data ──────────────────────────────────────────────────────────
    _seed_data(cur, conn)

    conn.close()
    print("✅  Database initialized successfully.")


def _seed_data(cur, conn):
    """Insert default rows only if tables are empty."""

    # Admin user
    cur.execute("SELECT COUNT(*) FROM Users")
    if cur.fetchone()[0] == 0:
        cur.execute("""
        INSERT INTO Users (name, email, password, phone, role)
        VALUES (?, ?, ?, ?, ?)""",
        ('Admin', 'admin@smartfixers.com', hash_password('admin123'), '9999999999', 'admin'))

        # Sample regular user
        cur.execute("""
        INSERT INTO Users (name, email, password, phone, role)
        VALUES (?, ?, ?, ?, ?)""",
        ('Ravi Kumar', 'ravi@example.com', hash_password('user123'), '9876543210', 'user'))

    # Car brands + models
    cur.execute("SELECT COUNT(*) FROM CarBrands")
    if cur.fetchone()[0] == 0:
        car_data = {
            'Toyota':   ['Corolla','Camry','Fortuner','Innova','Yaris','Glanza'],
            'Honda':    ['City','Civic','Amaze','Jazz','CR-V','WR-V'],
            'Hyundai':  ['i20','i10','Creta','Venue','Tucson','Elantra'],
            'BMW':      ['3 Series','5 Series','X1','X3','X5','7 Series'],
            'Audi':     ['A3','A4','A6','Q3','Q5','Q7'],
            'Mercedes': ['C-Class','E-Class','GLA','GLC','S-Class','A-Class'],
            'Tata':     ['Nexon','Harrier','Safari','Altroz','Punch','Tiago'],
            'Mahindra': ['Thar','Scorpio','XUV700','XUV300','Bolero','BE 6'],
        }
        for brand, models in car_data.items():
            cur.execute("INSERT INTO CarBrands (brand_name) VALUES (?)", (brand,))
            cur.execute("SELECT MAX(id) FROM CarBrands")
            bid = cur.fetchone()[0]
            for m in models:
                cur.execute("INSERT INTO CarModels (brand_id, model_name) VALUES (?,?)", (bid, m))

    # Bike brands + models
    cur.execute("SELECT COUNT(*) FROM BikeBrands")
    if cur.fetchone()[0] == 0:
        bike_data = {
            'Yamaha':        ['FZ-S','R15','MT-15','FZX','R3','Fascino'],
            'Honda':         ['CB Shine','Activa','Hornet','SP 125','CBR 300R','Dio'],
            'Suzuki':        ['Gixxer','Access 125','Hayabusa','Intruder','Burgman','GSX-R1000'],
            'KTM':           ['Duke 200','Duke 390','RC 390','Adventure 390','125 Duke','390 SMC'],
            'Royal Enfield': ['Classic 350','Meteor 350','Himalayan','Thunderbird','Bullet 350','Hunter 350'],
            'Bajaj':         ['Pulsar NS200','Pulsar 220F','Dominar 400','Avenger','CT100','Platina'],
            'TVS':           ['Apache RTR 200','Jupiter','Ntorq','Raider','XL100','Ronin'],
        }
        for brand, models in bike_data.items():
            cur.execute("INSERT INTO BikeBrands (brand_name) VALUES (?)", (brand,))
            cur.execute("SELECT MAX(id) FROM BikeBrands")
            bid = cur.fetchone()[0]
            for m in models:
                cur.execute("INSERT INTO BikeModels (brand_id, model_name) VALUES (?,?)", (bid, m))

    # Services
    cur.execute("SELECT COUNT(*) FROM Services")
    if cur.fetchone()[0] == 0:
        car_services = [
            ('car','Engine Repair', 2500.00),
            ('car','Oil Change', 800.00),
            ('car','Battery Replacement', 3500.00),
            ('car','Brake Service', 1200.00),
            ('car','AC Repair', 2000.00),
            ('car','General Inspection', 500.00),
            ('car','Tyre Replacement', 1800.00),
            ('car','Wheel Alignment', 700.00),
            ('car','Transmission Repair', 4000.00),
            ('car','Clutch Replacement', 3200.00),
        ]
        bike_services = [
            ('bike','Engine Repair', 1500.00),
            ('bike','Oil Change', 400.00),
            ('bike','Chain Adjustment', 300.00),
            ('bike','Brake Service', 600.00),
            ('bike','Battery Replacement', 1200.00),
            ('bike','Full Service', 1800.00),
            ('bike','Tyre Replacement', 900.00),
            ('bike','Carburetor Cleaning', 700.00),
        ]
        for s in car_services + bike_services:
            cur.execute("INSERT INTO Services (vehicle_type, service_name, price) VALUES (?,?,?)", s)

    # Mechanics
    cur.execute("SELECT COUNT(*) FROM Mechanics")
    if cur.fetchone()[0] == 0:
        mechanics = [
            ('Arjun Sharma', 'Engine & Transmission', 4.8, 1, '9811223344', 8),
            ('Vikram Patel', 'Electrical & AC',       4.7, 1, '9822334455', 6),
            ('Suresh Nair',  'Brakes & Suspension',   4.9, 1, '9833445566', 10),
            ('Deepak Singh', 'Bike Specialist',        4.6, 1, '9844556677', 5),
            ('Rajan Mehta',  'General Mechanic',       4.5, 0, '9855667788', 4),
        ]
        for m in mechanics:
            cur.execute("""INSERT INTO Mechanics (name,specialization,rating,availability,phone,experience)
                          VALUES (?,?,?,?,?,?)""", m)

    # Drivers
    cur.execute("SELECT COUNT(*) FROM Drivers")
    if cur.fetchone()[0] == 0:
        drivers = [
            ('Kiran Reddy',    7, 4.9, 180.00, 1, '9700112233', 'English, Hindi, Telugu'),
            ('Mohammed Ali',   5, 4.7, 150.00, 1, '9700223344', 'English, Hindi, Urdu'),
            ('Sanjay Gupta',   9, 4.8, 200.00, 1, '9700334455', 'English, Hindi'),
            ('Pradeep Kumar', 12, 5.0, 250.00, 1, '9700445566', 'English, Hindi, Tamil'),
            ('Ajay Verma',     3, 4.5, 130.00, 0, '9700556677', 'Hindi, Punjabi'),
        ]
        for d in drivers:
            cur.execute("""INSERT INTO Drivers (name,experience,rating,price_per_hour,availability,phone,languages)
                          VALUES (?,?,?,?,?,?,?)""", d)

    conn.commit()
