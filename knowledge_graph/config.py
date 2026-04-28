import os

NEO4J_URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "MySecurePass123")

# Path to trained Siamese model for entity resolution
RESOLUTION_MODEL_PATH = os.getenv("RESOLUTION_MODEL_PATH", "data/models/siamese_company_matcher")

# Similarity threshold to consider two companies the same
MERGE_THRESHOLD = 0.92