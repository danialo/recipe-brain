#!/usr/bin/env python3
"""
Enhanced Recipe Aggregator with Full Content Scraping
Combines RSS feed monitoring with detailed recipe scraping
"""

from recipe_aggregator import RecipeAggregator, Recipe
from recipe_scraper import RecipeScraper
from typing import List, Dict, Any, Optional
import time
from datetime import datetime
import logging

class EnhancedRecipeAggregator(RecipeAggregator):
    """Enhanced aggregator that scrapes full recipe content"""
    
    def __init__(self, openai_api_key: str, qdrant_host: str = "localhost", qdrant_port: int = 6333, 
                 scraping_enabled: bool = True, scraping_delay: float = 2.0):
        super().__init__(openai_api_key, qdrant_host, qdrant_port)
        
        # Enhanced RSS feeds optimized for scraping (verified working 2024-2025)
        self.rss_feeds = [
            # Original working feeds
            "https://spendwithpennies.com/feed",
            "https://therecipecritic.com/feed", 
            "https://skinnytaste.com/feed",
            "https://smittenkitchen.com/feed",
            # Additional verified working feeds (Dec 2024)
            "https://pinchofyum.com/feed",          # 6 entries - popular food blog
            "https://minimalistbaker.com/feed",     # 4 entries - simple plant-based recipes  
            "https://wellplated.com/feed",          # 8 entries - healthy wholesome recipes
            "https://loveandlemons.com/feed",       # 10 entries - vegetarian & vegan focused
        ]
        
        self.scraping_enabled = scraping_enabled
        self.scraper = RecipeScraper(delay_between_requests=scraping_delay) if scraping_enabled else None
        
        # Override collection name for enhanced version
        self.collection_name = "recipe_brain_enhanced"
        self.setup_enhanced_collection()
    
    def setup_enhanced_collection(self):
        """Create enhanced collection for full recipe content"""
        if not self.scraping_enabled:
            return
            
        try:
            # Check if enhanced collection exists
            collections = self.qdrant_client.get_collections()
            collection_names = [col.name for col in collections.collections]
            
            if self.collection_name not in collection_names:
                # Use the same vector config as the base aggregator
                from qdrant_client.http import models
                self.qdrant_client.create_collection(
                    collection_name=self.collection_name,
                    vectors_config=models.VectorParams(
                        size=1536,  # text-embedding-3-small dimensions
                        distance=models.Distance.COSINE
                    )
                )
                self.logger.info(f"Created enhanced collection '{self.collection_name}'")
            else:
                self.logger.info(f"Enhanced collection '{self.collection_name}' already exists")
                
        except Exception as e:
            self.logger.error(f"Failed to setup enhanced collection: {e}")
            # Fall back to basic collection
            self.collection_name = "recipe_brain"
    
    def process_feed_with_scraping(self, feed_url: str) -> Dict[str, int]:
        """Process RSS feed with full content scraping"""
        try:
            self.logger.info(f"Processing feed with scraping: {feed_url}")
            
            # Parse RSS feed
            import feedparser
            feed = feedparser.parse(feed_url)
            
            if not feed.entries:
                self.logger.warning(f"No entries found in feed: {feed_url}")
                return {"processed": 0, "scraped": 0, "stored": 0, "errors": 0}
            
            stats = {"processed": 0, "scraped": 0, "stored": 0, "errors": 0}
            
            for entry in feed.entries:
                stats["processed"] += 1
                
                try:
                    # Extract URL from RSS entry
                    recipe_url = entry.get('link', '').strip()
                    if not recipe_url:
                        continue
                    
                    # Check if we already have this recipe
                    basic_recipe = self.extract_recipe_from_feed_item(entry)
                    if not basic_recipe:
                        continue
                    
                    if self.recipe_exists(basic_recipe.content_hash):
                        self.logger.info(f"Recipe already exists: {basic_recipe.title}")
                        continue
                    
                    # Scrape full recipe content if scraping enabled
                    if self.scraping_enabled and self.scraper:
                        self.logger.info(f"Scraping full content for: {basic_recipe.title}")
                        
                        scraped_recipe = self.scraper.scrape_recipe(recipe_url)
                        if scraped_recipe:
                            # Use scraped content, fall back to RSS data
                            enhanced_recipe = self.merge_recipe_data(basic_recipe, scraped_recipe)
                            stats["scraped"] += 1
                        else:
                            # Use basic RSS data if scraping fails
                            enhanced_recipe = basic_recipe
                            self.logger.warning(f"Scraping failed, using RSS data for: {basic_recipe.title}")
                    else:
                        enhanced_recipe = basic_recipe
                    
                    # Auto-categorize new recipes using AI
                    if not enhanced_recipe.recipe_category:
                        enhanced_recipe.recipe_category = self.categorize_recipe(enhanced_recipe)
                    
                    # Store enhanced recipe
                    if self.store_recipe(enhanced_recipe):
                        stats["stored"] += 1
                        self.logger.info(f"Stored enhanced recipe: {enhanced_recipe.title}")
                    
                    # Rate limiting
                    time.sleep(0.5)
                    
                except Exception as e:
                    stats["errors"] += 1
                    self.logger.error(f"Error processing entry: {e}")
                    continue
            
            self.logger.info(f"Feed processing complete: {stats}")
            return stats
            
        except Exception as e:
            self.logger.error(f"Failed to process feed {feed_url}: {e}")
            return {"processed": 0, "scraped": 0, "stored": 0, "errors": 1}
    
    def merge_recipe_data(self, rss_recipe: Recipe, scraped_recipe: Recipe) -> Recipe:
        """Merge RSS and scraped recipe data, preferring scraped content"""
        try:
            # Start with scraped recipe (more complete)
            merged = scraped_recipe
            
            # Fill in missing fields from RSS data
            if not merged.description and rss_recipe.description:
                merged.description = rss_recipe.description
            
            if not merged.source_name and rss_recipe.source_name:
                merged.source_name = rss_recipe.source_name
            
            # Ensure we have a title
            if not merged.title and rss_recipe.title:
                merged.title = rss_recipe.title
            
            # Keep RSS URL if different from scraped URL
            if rss_recipe.source_url and rss_recipe.source_url != scraped_recipe.source_url:
                merged.source_url = scraped_recipe.source_url
            
            return merged
            
        except Exception as e:
            self.logger.error(f"Error merging recipe data: {e}")
            return scraped_recipe or rss_recipe
    
    def aggregate_recipes_enhanced(self) -> Dict[str, Any]:
        """Enhanced recipe aggregation with scraping"""
        self.logger.info("Starting enhanced recipe aggregation with scraping")
        
        total_stats = {
            "total_feeds": len(self.rss_feeds),
            "total_processed": 0,
            "total_scraped": 0,
            "total_stored": 0,
            "total_errors": 0,
            "feed_results": []
        }
        
        for feed_url in self.rss_feeds:
            try:
                self.logger.info(f"Processing feed: {feed_url}")
                feed_stats = self.process_feed_with_scraping(feed_url)
                
                # Update totals
                total_stats["total_processed"] += feed_stats["processed"]
                total_stats["total_scraped"] += feed_stats["scraped"]
                total_stats["total_stored"] += feed_stats["stored"]
                total_stats["total_errors"] += feed_stats["errors"]
                
                # Record feed-specific stats
                feed_stats["feed_url"] = feed_url
                total_stats["feed_results"].append(feed_stats)
                
                # Rate limiting between feeds
                time.sleep(2)
                
            except Exception as e:
                self.logger.error(f"Error processing feed {feed_url}: {e}")
                total_stats["total_errors"] += 1
                continue
        
        # Log summary
        self.logger.info("Enhanced recipe aggregation complete!")
        self.logger.info(f"Summary: {total_stats['total_stored']} recipes stored from {total_stats['total_processed']} processed")
        self.logger.info(f"Scraping success rate: {total_stats['total_scraped']}/{total_stats['total_processed']} ({(total_stats['total_scraped']/max(total_stats['total_processed'], 1)*100):.1f}%)")
        
        return total_stats
    
    def get_collection_stats(self) -> Dict[str, Any]:
        """Get detailed collection statistics with Pydantic compatibility"""
        try:
            # Use a more robust approach that handles Pydantic validation issues
            from qdrant_client.http.models import Filter, FieldCondition, MatchValue
            
            # Get basic collection info using scroll to count points
            count_result = self.qdrant_client.scroll(
                collection_name=self.collection_name,
                limit=1,
                with_payload=False,
                with_vectors=False
            )
            
            # Count all points by scrolling through collection
            total_count = 0
            offset = None
            while True:
                result = self.qdrant_client.scroll(
                    collection_name=self.collection_name,
                    limit=100,
                    offset=offset,
                    with_payload=False,
                    with_vectors=False
                )
                points, next_offset = result
                total_count += len(points)
                if next_offset is None:
                    break
                offset = next_offset
            
            # Sample some recipes to analyze content quality
            sample_results = self.qdrant_client.scroll(
                collection_name=self.collection_name,
                limit=10,
                with_payload=True
            )
            
            # Analyze sample
            with_ingredients = 0
            with_instructions = 0
            with_timing = 0
            
            for point in sample_results[0]:
                payload = point.payload
                if payload.get('ingredients'):
                    with_ingredients += 1
                if payload.get('instructions'):
                    with_instructions += 1
                if payload.get('total_time') or payload.get('prep_time'):
                    with_timing += 1
            
            sample_size = len(sample_results[0])
            
            return {
                "total_recipes": total_count,
                "collection_name": self.collection_name,
                "vector_size": 1536,  # Known size for text-embedding-3-small
                "content_quality": {
                    "sample_size": sample_size,
                    "with_ingredients": f"{with_ingredients}/{sample_size} ({(with_ingredients/max(sample_size, 1)*100):.0f}%)",
                    "with_instructions": f"{with_instructions}/{sample_size} ({(with_instructions/max(sample_size, 1)*100):.0f}%)",
                    "with_timing": f"{with_timing}/{sample_size} ({(with_timing/max(sample_size, 1)*100):.0f}%)"
                }
            }
            
        except Exception as e:
            self.logger.error(f"Error getting collection stats: {e}")
            return {"error": str(e)}

if __name__ == "__main__":
    import os
    from dotenv import load_dotenv
    
    # Load environment variables (force reload)
    load_dotenv(override=True)
    
    openai_key = os.getenv("OPENAI_API_KEY")
    if not openai_key:
        print("Error: OPENAI_API_KEY environment variable required")
        exit(1)
    
    # Initialize enhanced aggregator
    aggregator = EnhancedRecipeAggregator(openai_key, scraping_enabled=True)
    
    # Run enhanced aggregation
    print("Starting enhanced recipe aggregation...")
    stats = aggregator.aggregate_recipes_enhanced()
    
    print("\n" + "="*50)
    print("AGGREGATION COMPLETE")
    print("="*50)
    print(f"Total recipes stored: {stats['total_stored']}")
    print(f"Scraping success rate: {stats['total_scraped']}/{stats['total_processed']} ({(stats['total_scraped']/max(stats['total_processed'], 1)*100):.1f}%)")
    
    # Show collection stats
    collection_stats = aggregator.get_collection_stats()
    if "error" not in collection_stats:
        print(f"\nCollection: {collection_stats['collection_name']}")
        print(f"Total recipes in database: {collection_stats['total_recipes']}")
        print(f"Content quality analysis:")
        for key, value in collection_stats['content_quality'].items():
            if key != 'sample_size':
                print(f"  {key.replace('_', ' ').title()}: {value}")