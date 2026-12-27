-- Run as a PostgreSQL superuser, e.g.:  psql -U postgres -f deployment/create_database.sql
-- Replace the password BEFORE running, and use the same value in your .env (POSTGRES_PASSWORD).
CREATE USER yasosai WITH PASSWORD 'CHANGE_ME_BEFORE_RUNNING' CREATEDB;
CREATE DATABASE yasosai_hospital OWNER yasosai ENCODING 'UTF8';
-- CREATEDB lets `python manage.py test` create its temporary test database.
