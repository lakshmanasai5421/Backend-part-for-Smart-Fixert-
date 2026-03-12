-- ============================================================
-- Smart Fixers — Azure SQL Database Schema
-- Run this on your Azure SQL database manually if needed
-- (The app auto-creates tables on first run via init_db())
-- ============================================================

-- Users table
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

-- Car brands
CREATE TABLE CarBrands (
    id         INT IDENTITY(1,1) PRIMARY KEY,
    brand_name NVARCHAR(100) NOT NULL
);

-- Car models
CREATE TABLE CarModels (
    id         INT IDENTITY(1,1) PRIMARY KEY,
    brand_id   INT REFERENCES CarBrands(id),
    model_name NVARCHAR(100) NOT NULL
);

-- Bike brands
CREATE TABLE BikeBrands (
    id         INT IDENTITY(1,1) PRIMARY KEY,
    brand_name NVARCHAR(100) NOT NULL
);

-- Bike models
CREATE TABLE BikeModels (
    id         INT IDENTITY(1,1) PRIMARY KEY,
    brand_id   INT REFERENCES BikeBrands(id),
    model_name NVARCHAR(100) NOT NULL
);

-- Services (car + bike)
CREATE TABLE Services (
    id           INT IDENTITY(1,1) PRIMARY KEY,
    vehicle_type NVARCHAR(20) NOT NULL,
    service_name NVARCHAR(150) NOT NULL,
    price        DECIMAL(10,2) NOT NULL
);

-- Mechanics
CREATE TABLE Mechanics (
    id             INT IDENTITY(1,1) PRIMARY KEY,
    name           NVARCHAR(100) NOT NULL,
    specialization NVARCHAR(100),
    rating         DECIMAL(3,1) DEFAULT 4.5,
    availability   BIT DEFAULT 1,
    phone          NVARCHAR(20),
    experience     INT DEFAULT 1
);

-- Drivers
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

-- Bookings
CREATE TABLE Bookings (
    id              INT IDENTITY(1,1) PRIMARY KEY,
    user_id         INT REFERENCES Users(id),
    service_type    NVARCHAR(50) NOT NULL,
    vehicle_brand   NVARCHAR(100),
    vehicle_model   NVARCHAR(100),
    service_name    NVARCHAR(150),
    booking_date    DATE,
    booking_time    TIME,
    visit_type      NVARCHAR(50),
    pickup_location NVARCHAR(255),
    drop_location   NVARCHAR(255),
    status          NVARCHAR(30) DEFAULT 'pending',
    price           DECIMAL(10,2),
    mechanic_id     INT,
    driver_id       INT,
    created         DATETIME DEFAULT GETDATE(),
    notes           NVARCHAR(500)
);
