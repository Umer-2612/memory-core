-- MemoryCore Database Initialization
-- This script runs when the PostgreSQL container is first created

-- Enable pgvector extension
CREATE EXTENSION IF NOT EXISTS vector;

-- Create initial schema (tables will be created by SQLAlchemy)
-- This is just to ensure the extension is ready

-- Log initialization
DO $$
BEGIN
    RAISE NOTICE 'MemoryCore database initialized with pgvector extension';
END $$;
