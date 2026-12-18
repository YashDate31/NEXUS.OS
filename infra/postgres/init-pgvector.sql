-- Ensure pgvector and UUID extensions are available in NEXUS.OS database
CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
