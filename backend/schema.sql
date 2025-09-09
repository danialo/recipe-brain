-- Recipe Brain Database Schema
-- SQLite database schema for user management and recipe storage

-- Users table with PII encryption support
CREATE TABLE users (
    uid TEXT PRIMARY KEY,
    email TEXT NOT NULL UNIQUE,
    display_name TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    preferences TEXT,  -- JSON string for dietary preferences, etc.
    is_active BOOLEAN DEFAULT 1,
    -- Encrypted PII fields
    email_encrypted TEXT,
    email_domain TEXT,  -- For search indexing without exposing email
    display_name_encrypted TEXT,
    preferences_encrypted TEXT
);

-- User's favorite recipes
CREATE TABLE user_favorites (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    uid TEXT NOT NULL,
    recipe_id TEXT NOT NULL,  -- Hash of recipe title + source_url
    recipe_data TEXT NOT NULL,  -- JSON string of recipe details
    added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    -- Encrypted recipe data
    recipe_data_encrypted TEXT,
    FOREIGN KEY (uid) REFERENCES users(uid),
    UNIQUE(uid, recipe_id)
);

-- User-created recipe collections
CREATE TABLE user_collections (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    uid TEXT NOT NULL,
    collection_name TEXT NOT NULL,
    description TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (uid) REFERENCES users(uid),
    UNIQUE(uid, collection_name)
);

-- Recipes within collections
CREATE TABLE collection_recipes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    collection_id INTEGER NOT NULL,
    recipe_id TEXT NOT NULL,
    added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (collection_id) REFERENCES user_collections(id),
    UNIQUE(collection_id, recipe_id)
);

-- User's cooking history and ratings
CREATE TABLE cooking_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    uid TEXT NOT NULL,
    recipe_id TEXT NOT NULL,
    cooked_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    rating INTEGER,  -- 1-5 stars
    notes TEXT,
    FOREIGN KEY (uid) REFERENCES users(uid)
);