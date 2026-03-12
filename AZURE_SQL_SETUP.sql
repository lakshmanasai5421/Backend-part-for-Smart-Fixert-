-- ════════════════════════════════════════════════════════════════
--  SmartFixers — Azure SQL Database Setup
--  Run these queries in Azure SQL via:
--    Azure Portal > devanalytiq-sqlserver > Query Editor
--    OR Azure Data Studio / SSMS
-- ════════════════════════════════════════════════════════════════

-- STEP 1: Create the database (run on master)
-- CREATE DATABASE SmartFixers;
-- USE SmartFixers;

-- ── STEP 2: Create all tables ────────────────────────────────────

CREATE TABLE Users (
    id       INT IDENTITY(1,1) PRIMARY KEY,
    name     NVARCHAR(100) NOT NULL,
    email    NVARCHAR(150) UNIQUE NOT NULL,
    password NVARCHAR(256) NOT NULL,
    phone    NVARCHAR(20),
    role     NVARCHAR(20) DEFAULT 'user',
    created  DATETIME DEFAULT GETDATE(),
    active   BIT DEFAULT 1
);

CREATE TABLE CarBrands (
    id         INT IDENTITY(1,1) PRIMARY KEY,
    brand_name NVARCHAR(100) NOT NULL
);

CREATE TABLE CarModels (
    id         INT IDENTITY(1,1) PRIMARY KEY,
    brand_id   INT REFERENCES CarBrands(id) ON DELETE CASCADE,
    model_name NVARCHAR(100) NOT NULL
);

CREATE TABLE BikeBrands (
    id         INT IDENTITY(1,1) PRIMARY KEY,
    brand_name NVARCHAR(100) NOT NULL
);

CREATE TABLE BikeModels (
    id         INT IDENTITY(1,1) PRIMARY KEY,
    brand_id   INT REFERENCES BikeBrands(id) ON DELETE CASCADE,
    model_name NVARCHAR(100) NOT NULL
);

CREATE TABLE Services (
    id           INT IDENTITY(1,1) PRIMARY KEY,
    vehicle_type NVARCHAR(20) NOT NULL,  -- 'car' | 'bike'
    service_name NVARCHAR(150) NOT NULL,
    price        DECIMAL(10,2) NOT NULL
);

CREATE TABLE Mechanics (
    id             INT IDENTITY(1,1) PRIMARY KEY,
    name           NVARCHAR(100) NOT NULL,
    specialization NVARCHAR(100),
    rating         DECIMAL(3,1) DEFAULT 4.5,
    availability   BIT DEFAULT 1,
    phone          NVARCHAR(20),
    experience     INT DEFAULT 1
);

CREATE TABLE Drivers (
    id             INT IDENTITY(1,1) PRIMARY KEY,
    name           NVARCHAR(100) NOT NULL,
    experience     INT DEFAULT 1,
    rating         DECIMAL(3,1) DEFAULT 4.5,
    price_per_hour DECIMAL(10,2) DEFAULT 150.00,
    availability   BIT DEFAULT 1,
    phone          NVARCHAR(20),
    languages      NVARCHAR(200) DEFAULT 'English, Hindi'
);

CREATE TABLE Bookings (
    id              INT IDENTITY(1,1) PRIMARY KEY,
    user_id         INT REFERENCES Users(id),
    service_type    NVARCHAR(50) NOT NULL,   -- 'car' | 'bike' | 'driver'
    vehicle_brand   NVARCHAR(100),
    vehicle_model   NVARCHAR(100),
    service_name    NVARCHAR(150),
    booking_date    DATE,
    booking_time    TIME,
    visit_type      NVARCHAR(50),            -- 'home' | 'workshop'
    pickup_location NVARCHAR(255),
    drop_location   NVARCHAR(255),
    status          NVARCHAR(30) DEFAULT 'pending',
    price           DECIMAL(10,2),
    mechanic_id     INT,
    driver_id       INT,
    created         DATETIME DEFAULT GETDATE(),
    notes           NVARCHAR(500)
);

-- ── STEP 3: Seed admin user ───────────────────────────────────────
-- Password = SHA256('admin123' + 'smartfixers_salt_2024')
INSERT INTO Users (name, email, password, phone, role) VALUES
('Admin', 'admin@smartfixers.com',
 '3d2c9e14d5ea8e8e4d6c8c98dd9c9e52ff3b95d2e2e7f0c9e7b8a0a4b6d1c3a',
 '9999999999', 'admin');

-- NOTE: The backend auto-seeds all data on first run via init_db().
-- These manual queries are only needed if you want to set up the schema
-- BEFORE deploying the backend.

-- ── STEP 4: Verify tables created ────────────────────────────────
SELECT TABLE_NAME FROM INFORMATION_SCHEMA.TABLES
WHERE TABLE_TYPE = 'BASE TABLE'
ORDER BY TABLE_NAME;

-- ── STEP 5: Firewall — allow Azure services ────────────────────
-- In Azure Portal:
-- devanalytiq-sqlserver > Networking > Firewall rules
-- ✅ Enable "Allow Azure services and resources to access this server"
-- ✅ Add your client IP for local testing

-- ── STEP 6: Connection string used by the backend ─────────────
-- Driver:   ODBC Driver 18 for SQL Server
-- Server:   devanalytiq-sqlserver.database.windows.net
-- Database: SmartFixers
-- UID:      sai5421
-- PWD:      Lakshmana@123
-- Encrypt=yes; TrustServerCertificate=no; Connection Timeout=30
