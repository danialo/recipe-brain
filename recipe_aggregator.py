#!/usr/bin/env python3
"""
Recipe Brain Aggregator
Adapts PFAS news aggregator for recipe collection and semantic search
"""

import feedparser
import requests
from typing import List, Dict, Any, Optional
from qdrant_client import QdrantClient
from qdrant_client.http import models
from openai import OpenAI
import hashlib
import time
from datetime import datetime
import re
import json
from bs4 import BeautifulSoup
from urllib.parse import urlparse
import logging
from dataclasses import dataclass, asdict

@dataclass
class Recipe:
    """Container for structured recipe data"""
    title: str
    ingredients: List[str]
    instructions: str
    description: str
    cuisine_type: str = ""
    meal_type: str = ""
    recipe_category: str = ""  # AI-generated category: main_dish, dessert, etc.
    prep_time: Optional[int] = None
    cook_time: Optional[int] = None
    total_time: Optional[int] = None
    servings: Optional[int] = None
    difficulty: str = ""
    dietary_tags: List[str] = None
    source_url: str = ""
    source_name: str = ""
    author: str = ""
    rating: Optional[float] = None
    review_count: Optional[int] = None
    scraped_at: str = ""
    content_hash: str = ""

    def __post_init__(self):
        if self.dietary_tags is None:
            self.dietary_tags = []
        if not self.scraped_at:
            self.scraped_at = datetime.now().isoformat()
        if not self.content_hash:
            self.content_hash = self._generate_hash()
    
    def _generate_hash(self) -> str:
        """Generate consistent hash for deduplication"""
        content = f"{self.title}{self.source_url}"
        return hashlib.md5(content.encode()).hexdigest()

class RecipeAggregator:
    """Recipe collection and semantic search system"""
    
    def __init__(self, openai_api_key: str, qdrant_host: str = "localhost", qdrant_port: int = 6333):
        self.openai_client = OpenAI(api_key=openai_api_key)
        self.qdrant_client = QdrantClient(host=qdrant_host, port=qdrant_port)
        self.collection_name = "recipe_brain"
        self.embedding_model = "text-embedding-3-small"
        
        # Recipe-focused RSS feeds (verified working 2024-2025)
        self.rss_feeds = [
            # Start with reliable, tested sources
            "https://spendwithpennies.com/feed",
            "https://therecipecritic.com/feed", 
            "https://skinnytaste.com/feed",
            "https://smittenkitchen.com/feed",
            # Add more as we test scraping success
        ]
        
        self.setup_logging()
        self.setup_collection()
    
    def setup_logging(self):
        """Configure logging for recipe aggregation"""
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s'
        )
        self.logger = logging.getLogger(__name__)
    
    def setup_collection(self):
        """Create Qdrant collection for recipes"""
        try:
            # Check if collection exists
            collections = self.qdrant_client.get_collections()
            collection_names = [col.name for col in collections.collections]
            
            if self.collection_name not in collection_names:
                self.qdrant_client.create_collection(
                    collection_name=self.collection_name,
                    vectors_config=models.VectorParams(
                        size=1536,  # text-embedding-3-small dimensions
                        distance=models.Distance.COSINE
                    )
                )
                self.logger.info(f"Created collection '{self.collection_name}'")
            else:
                self.logger.info(f"Collection '{self.collection_name}' already exists")
                
        except Exception as e:
            self.logger.error(f"Failed to setup collection: {e}")
            raise
    
    def generate_embedding(self, text: str) -> List[float]:
        """Generate embedding for recipe text using OpenAI"""
        try:
            response = self.openai_client.embeddings.create(
                model=self.embedding_model,
                input=text
            )
            return response.data[0].embedding
        except Exception as e:
            self.logger.error(f"Failed to generate embedding: {e}")
            return []
    
    def categorize_recipe(self, recipe: Recipe) -> str:
        """Categorize recipe using AI based on title and ingredients"""
        try:
            # Create context for categorization
            context = f"Title: {recipe.title}\n"
            if recipe.ingredients:
                # Use first 5 ingredients to avoid token limits
                ingredients_sample = recipe.ingredients[:5]
                context += f"Ingredients: {', '.join(ingredients_sample)}"
            
            # Use the most cost-effective model
            response = self.openai_client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {
                        "role": "system", 
                        "content": "Categorize this recipe into exactly one category. Respond with only the category name: main_dish, side_dish, appetizer, dessert, beverage, condiment, snack, breakfast, or soup"
                    },
                    {
                        "role": "user",
                        "content": context
                    }
                ],
                max_tokens=10,
                temperature=0  # Consistent results
            )
            
            category = response.choices[0].message.content.strip().lower()
            
            # Validate category
            valid_categories = {
                'main_dish', 'side_dish', 'appetizer', 'dessert', 'beverage', 
                'condiment', 'snack', 'breakfast', 'soup'
            }
            
            if category in valid_categories:
                self.logger.info(f"Categorized '{recipe.title}' as '{category}'")
                return category
            else:
                self.logger.warning(f"Invalid category '{category}' for '{recipe.title}', defaulting to 'other'")
                return 'other'
                
        except Exception as e:
            self.logger.error(f"Failed to categorize recipe '{recipe.title}': {e}")
            return 'other'
    
    def create_search_text(self, recipe: Recipe) -> str:
        """Create searchable text from recipe data"""
        parts = [
            recipe.title,
            recipe.description,
            " ".join(recipe.ingredients),
            recipe.instructions,
            recipe.cuisine_type,
            recipe.meal_type,
            " ".join(recipe.dietary_tags)
        ]
        return " ".join(filter(None, parts))
    
    def extract_recipe_from_feed_item(self, item: Dict[str, Any]) -> Optional[Recipe]:
        """Extract basic recipe info from RSS feed item"""
        try:
            # Basic extraction from RSS feed
            title = item.get('title', '').strip()
            description = item.get('summary', '').strip()
            link = item.get('link', '').strip()
            
            # Parse source name from URL
            source_name = urlparse(link).netloc.replace('www.', '') if link else ''
            
            # Create basic recipe structure - will be enhanced by scraper
            recipe = Recipe(
                title=title,
                description=description,
                source_url=link,
                source_name=source_name,
                ingredients=[],  # Will be filled by scraper
                instructions=""  # Will be filled by scraper
            )
            
            return recipe
            
        except Exception as e:
            self.logger.error(f"Failed to extract recipe from feed item: {e}")
            return None
    
    def recipe_exists(self, content_hash: str) -> bool:
        """Check if recipe already exists in collection"""
        try:
            search_result = self.qdrant_client.scroll(
                collection_name=self.collection_name,
                scroll_filter=models.Filter(
                    must=[
                        models.FieldCondition(
                            key="content_hash",
                            match=models.MatchValue(value=content_hash)
                        )
                    ]
                ),
                limit=1
            )
            return len(search_result[0]) > 0
        except Exception as e:
            self.logger.error(f"Error checking recipe existence: {e}")
            return False
    
    def store_recipe(self, recipe: Recipe) -> bool:
        """Store recipe in Qdrant with embedding"""
        try:
            # Check for duplicates
            if self.recipe_exists(recipe.content_hash):
                self.logger.info(f"Recipe already exists: {recipe.title}")
                return False
            
            # Generate embedding from searchable text
            search_text = self.create_search_text(recipe)
            if not search_text.strip():
                self.logger.warning(f"No searchable text for recipe: {recipe.title}")
                return False
                
            embedding = self.generate_embedding(search_text)
            if not embedding:
                self.logger.error(f"Failed to generate embedding for: {recipe.title}")
                return False
            
            # Store in Qdrant
            point_id = int(hashlib.md5(recipe.content_hash.encode()).hexdigest()[:8], 16)
            
            self.qdrant_client.upsert(
                collection_name=self.collection_name,
                points=[
                    models.PointStruct(
                        id=point_id,
                        vector=embedding,
                        payload=asdict(recipe)
                    )
                ]
            )
            
            self.logger.info(f"Stored recipe: {recipe.title}")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to store recipe {recipe.title}: {e}")
            return False
    
    def process_feed(self, feed_url: str) -> int:
        """Process single RSS feed and extract recipes"""
        try:
            self.logger.info(f"Processing feed: {feed_url}")
            
            # Parse RSS feed
            feed = feedparser.parse(feed_url)
            if not feed.entries:
                self.logger.warning(f"No entries found in feed: {feed_url}")
                return 0
            
            stored_count = 0
            
            for entry in feed.entries:
                try:
                    # Extract basic recipe info
                    recipe = self.extract_recipe_from_feed_item(entry)
                    if not recipe:
                        continue
                    
                    # Store recipe (will be enhanced by scraper later)
                    if self.store_recipe(recipe):
                        stored_count += 1
                    
                    # Rate limiting
                    time.sleep(0.5)
                    
                except Exception as e:
                    self.logger.error(f"Error processing entry: {e}")
                    continue
            
            self.logger.info(f"Processed {len(feed.entries)} entries from {feed_url}, stored {stored_count} new recipes")
            return stored_count
            
        except Exception as e:
            self.logger.error(f"Failed to process feed {feed_url}: {e}")
            return 0
    
    def aggregate_recipes(self) -> Dict[str, int]:
        """Process all RSS feeds and collect recipes"""
        self.logger.info("Starting recipe aggregation")
        stats = {"total_feeds": len(self.rss_feeds), "total_stored": 0}
        
        for feed_url in self.rss_feeds:
            try:
                stored = self.process_feed(feed_url)
                stats["total_stored"] += stored
                
                # Rate limiting between feeds
                time.sleep(1)
                
            except Exception as e:
                self.logger.error(f"Error processing feed {feed_url}: {e}")
                continue
        
        self.logger.info(f"Recipe aggregation complete. Total stored: {stats['total_stored']}")
        return stats
    
    def search_recipes(self, query: str, limit: int = 10, filters: Optional[Dict] = None) -> List[Dict]:
        """Search recipes using semantic similarity"""
        try:
            # Generate embedding for query
            query_embedding = self.generate_embedding(query)
            if not query_embedding:
                return []
            
            # Build filter if provided
            search_filter = None
            if filters:
                conditions = []
                for key, value in filters.items():
                    if isinstance(value, list):
                        conditions.append(
                            models.FieldCondition(
                                key=key,
                                match=models.MatchAny(any=value)
                            )
                        )
                    else:
                        conditions.append(
                            models.FieldCondition(
                                key=key,
                                match=models.MatchValue(value=value)
                            )
                        )
                
                if conditions:
                    search_filter = models.Filter(must=conditions)
            
            # Perform semantic search
            search_results = self.qdrant_client.search(
                collection_name=self.collection_name,
                query_vector=query_embedding,
                query_filter=search_filter,
                limit=limit
            )
            
            # Format results
            results = []
            for result in search_results:
                recipe_data = result.payload
                recipe_data['similarity_score'] = result.score
                results.append(recipe_data)
            
            return results
            
        except Exception as e:
            self.logger.error(f"Search failed: {e}")
            return []

if __name__ == "__main__":
    import os
    from dotenv import load_dotenv
    
    # Load environment variables
    load_dotenv()
    
    openai_key = os.getenv("OPENAI_API_KEY")
    if not openai_key:
        print("Error: OPENAI_API_KEY environment variable required")
        exit(1)
    
    # Initialize aggregator
    aggregator = RecipeAggregator(openai_key)
    
    # Run aggregation
    stats = aggregator.aggregate_recipes()
    print(f"Aggregation complete: {stats}")