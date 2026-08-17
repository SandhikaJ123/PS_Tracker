-- Create user and database for Windows PostgreSQL
CREATE USER consumption_user WITH PASSWORD 'consumption_pass';
CREATE DATABASE consumption_db OWNER consumption_user;

-- Connect to the new database
\c consumption_db

-- Grant privileges
GRANT ALL PRIVILEGES ON DATABASE consumption_db TO consumption_user;
GRANT ALL PRIVILEGES ON SCHEMA public TO consumption_user;

-- Create extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";

-- Grant privileges on all tables (for future tables)
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON TABLES TO consumption_user;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON SEQUENCES TO consumption_user;
