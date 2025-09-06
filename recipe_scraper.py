#!/usr/bin/env python3
"""
Recipe Content Scraper
Enhanced scraper for extracting structured recipe data from various recipe websites
"""

import requests
from bs4 import BeautifulSoup
import json
import re
import time
from typing import Optional, Dict, Any, List
from urllib.parse import urlparse
import logging
from dataclasses import dataclass
from recipe_aggregator import Recipe

class RecipeScraper:
    """Enhanced scraper for recipe websites with structured data extraction"""
    
    def __init__(self, delay_between_requests: float = 1.0):
        self.delay = delay_between_requests
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
        })
        
        # Setup logging
        self.logger = logging.getLogger(__name__)
        if not self.logger.handlers:
            handler = logging.StreamHandler()
            handler.setLevel(logging.INFO)
            formatter = logging.Formatter('%(levelname)s - %(message)s')
            handler.setFormatter(formatter)
            self.logger.addHandler(handler)
            self.logger.setLevel(logging.INFO)
    
    def extract_json_ld_recipe(self, soup: BeautifulSoup) -> Optional[Dict]:
        """Extract recipe from JSON-LD structured data"""
        try:
            # Find all JSON-LD scripts
            json_scripts = soup.find_all('script', type='application/ld+json')
            
            for script in json_scripts:
                try:
                    data = json.loads(script.string)
                    
                    # Handle single object or array
                    items = [data] if isinstance(data, dict) else data
                    
                    for item in items:
                        # Look for Recipe type
                        if self._is_recipe_type(item):
                            return item
                        
                        # Check nested graph structure
                        if '@graph' in item:
                            for graph_item in item['@graph']:
                                if self._is_recipe_type(graph_item):
                                    return graph_item
                                    
                except json.JSONDecodeError:
                    continue
            
            return None
            
        except Exception as e:
            self.logger.error(f"Error extracting JSON-LD recipe: {e}")
            return None
    
    def _is_recipe_type(self, item: Dict) -> bool:
        """Check if item is a Recipe type"""
        if not isinstance(item, dict):
            return False
        
        item_type = item.get('@type', '')
        return item_type == 'Recipe' or (isinstance(item_type, list) and 'Recipe' in item_type)
    
    def extract_microdata_recipe(self, soup: BeautifulSoup) -> Optional[Dict]:
        """Extract recipe from microdata markup"""
        try:
            # Look for recipe microdata
            recipe_elem = soup.find(attrs={'itemtype': re.compile(r'.*Recipe')})
            if not recipe_elem:
                return None
            
            recipe_data = {}
            
            # Extract basic fields
            title_elem = recipe_elem.find(attrs={'itemprop': 'name'})
            if title_elem:
                recipe_data['name'] = title_elem.get_text(strip=True)
            
            desc_elem = recipe_elem.find(attrs={'itemprop': 'description'})
            if desc_elem:
                recipe_data['description'] = desc_elem.get_text(strip=True)
            
            # Extract ingredients
            ingredients = []
            for ing_elem in recipe_elem.find_all(attrs={'itemprop': 'recipeIngredient'}):
                ingredients.append(ing_elem.get_text(strip=True))
            if ingredients:
                recipe_data['recipeIngredient'] = ingredients
            
            # Extract instructions
            instructions = []
            # First try standard microdata
            for inst_elem in recipe_elem.find_all(attrs={'itemprop': 'recipeInstructions'}):
                instructions.append(inst_elem.get_text(strip=True))
            
            # If no microdata instructions, look for common patterns within recipe element
            if not instructions:
                instruction_selectors = [
                    'div[class*="instruction"]',
                    'div[class*="direction"]', 
                    'div[class*="method"]',
                    '.instructions li',
                    '.directions li',
                    '.method li'
                ]
                
                for selector in instruction_selectors:
                    inst_elems = recipe_elem.select(selector)
                    if inst_elems:
                        instructions = [elem.get_text(strip=True) for elem in inst_elems if elem.get_text(strip=True)]
                        break
            
            if instructions:
                recipe_data['recipeInstructions'] = instructions
            
            return recipe_data if recipe_data else None
            
        except Exception as e:
            self.logger.error(f"Error extracting microdata recipe: {e}")
            return None
    
    def extract_fallback_recipe(self, soup: BeautifulSoup, url: str) -> Optional[Dict]:
        """Fallback extraction using common HTML patterns"""
        try:
            recipe_data = {}
            
            # Extract title
            title = None
            title_selectors = [
                'h1.recipe-title',
                'h1.entry-title', 
                '.recipe-header h1',
                '.recipe-title',
                'h1'
            ]
            
            for selector in title_selectors:
                title_elem = soup.select_one(selector)
                if title_elem:
                    title = title_elem.get_text(strip=True)
                    break
            
            if title:
                recipe_data['name'] = title
            
            # Extract ingredients using common patterns
            ingredients = []
            ingredient_selectors = [
                '.recipe-ingredient',
                '.ingredient',
                '.ingredients li',
                'ul.ingredients li',
                '.recipe-ingredients li'
            ]
            
            for selector in ingredient_selectors:
                ing_elems = soup.select(selector)
                if ing_elems:
                    ingredients = [elem.get_text(strip=True) for elem in ing_elems]
                    break
            
            if ingredients:
                recipe_data['recipeIngredient'] = ingredients
            
            # Extract instructions  
            instructions = []
            instruction_selectors = [
                '.recipe-instruction',
                '.instruction',
                '.instructions li',
                '.recipe-instructions li',
                '.directions li',
                # Enhanced selectors for different recipe sites
                'div[class*="instruction"]',  # Smitten Kitchen style
                'div[class*="direction"]',    # Alternative format
                'div[class*="method"]',       # Method-based sites
                '.recipe-method li',          # Method list items
                '.method li',                 # Simple method lists
                'ol.instructions li',         # Ordered list instructions
                '.recipe-card__instructions li'  # Recipe card format
            ]
            
            for selector in instruction_selectors:
                inst_elems = soup.select(selector)
                if inst_elems:
                    instructions = [elem.get_text(strip=True) for elem in inst_elems]
                    break
            
            if instructions:
                recipe_data['recipeInstructions'] = instructions
            
            return recipe_data if len(recipe_data) > 1 else None
            
        except Exception as e:
            self.logger.error(f"Error in fallback extraction: {e}")
            return None
    
    def parse_time_to_minutes(self, time_str: str) -> Optional[int]:
        """Parse time string to minutes"""
        if not time_str:
            return None
        
        try:
            # Handle ISO 8601 duration format (PT30M, PT1H30M)
            if time_str.startswith('PT'):
                match = re.search(r'PT(?:(\d+)H)?(?:(\d+)M)?', time_str)
                if match:
                    hours = int(match.group(1) or 0)
                    minutes = int(match.group(2) or 0)
                    return hours * 60 + minutes
            
            # Handle common text patterns
            time_str = time_str.lower()
            total_minutes = 0
            
            # Extract hours
            hour_match = re.search(r'(\d+)\s*(?:hour|hr)s?', time_str)
            if hour_match:
                total_minutes += int(hour_match.group(1)) * 60
            
            # Extract minutes
            min_match = re.search(r'(\d+)\s*(?:minute|min)s?', time_str)
            if min_match:
                total_minutes += int(min_match.group(1))
            
            return total_minutes if total_minutes > 0 else None
            
        except:
            return None
    
    def normalize_recipe_data(self, raw_data: Dict, url: str) -> Recipe:
        """Convert raw scraped data to Recipe object"""
        try:
            # Extract basic info
            title = raw_data.get('name', '').strip()
            description = raw_data.get('description', '').strip()
            
            # Extract ingredients
            ingredients = []
            ingredient_data = raw_data.get('recipeIngredient', [])
            if isinstance(ingredient_data, list):
                ingredients = [str(ing).strip() for ing in ingredient_data if ing]
            elif isinstance(ingredient_data, str):
                ingredients = [ingredient_data.strip()]
            
            # Extract instructions
            instructions = []
            instruction_data = raw_data.get('recipeInstructions', [])
            if isinstance(instruction_data, list):
                for inst in instruction_data:
                    if isinstance(inst, dict):
                        text = inst.get('text', '') or inst.get('name', '')
                    else:
                        text = str(inst)
                    if text.strip():
                        instructions.append(text.strip())
            elif isinstance(instruction_data, str):
                instructions = [instruction_data.strip()]
            
            instructions_text = "\n".join(instructions)
            
            # Extract timing info
            prep_time = self.parse_time_to_minutes(raw_data.get('prepTime', ''))
            cook_time = self.parse_time_to_minutes(raw_data.get('cookTime', ''))
            total_time = self.parse_time_to_minutes(raw_data.get('totalTime', ''))
            
            # Calculate total if not provided
            if not total_time and prep_time and cook_time:
                total_time = prep_time + cook_time
            
            # Extract other fields
            servings = None
            yield_data = raw_data.get('recipeYield') or raw_data.get('yield')
            if yield_data:
                if isinstance(yield_data, list):
                    yield_data = yield_data[0]
                # Extract number from string
                servings_match = re.search(r'(\d+)', str(yield_data))
                if servings_match:
                    servings = int(servings_match.group(1))
            
            # Extract rating
            rating = None
            rating_data = raw_data.get('aggregateRating', {})
            if isinstance(rating_data, dict):
                rating_value = rating_data.get('ratingValue')
                if rating_value:
                    try:
                        rating = float(rating_value)
                    except:
                        pass
            
            # Extract cuisine and dietary tags
            cuisine = raw_data.get('recipeCuisine', '')
            if isinstance(cuisine, list):
                cuisine = ', '.join(cuisine)
            
            dietary_tags = []
            suitable_diet = raw_data.get('suitableForDiet', [])
            if isinstance(suitable_diet, str):
                suitable_diet = [suitable_diet]
            for diet in suitable_diet:
                if 'vegetarian' in diet.lower():
                    dietary_tags.append('vegetarian')
                elif 'vegan' in diet.lower():
                    dietary_tags.append('vegan')
                elif 'gluten' in diet.lower():
                    dietary_tags.append('gluten-free')
            
            # Parse source info
            source_name = urlparse(url).netloc.replace('www.', '') if url else ''
            
            # Extract author
            author = ''
            author_data = raw_data.get('author', {})
            if isinstance(author_data, dict):
                author = author_data.get('name', '')
            elif isinstance(author_data, str):
                author = author_data
            elif isinstance(author_data, list) and author_data:
                first_author = author_data[0]
                if isinstance(first_author, dict):
                    author = first_author.get('name', '')
                else:
                    author = str(first_author)
            
            return Recipe(
                title=title,
                ingredients=ingredients,
                instructions=instructions_text,
                description=description,
                cuisine_type=cuisine,
                prep_time=prep_time,
                cook_time=cook_time,
                total_time=total_time,
                servings=servings,
                source_url=url,
                source_name=source_name,
                author=author,
                rating=rating,
                dietary_tags=dietary_tags
            )
            
        except Exception as e:
            self.logger.error(f"Error normalizing recipe data: {e}")
            # Return minimal recipe
            return Recipe(
                title=raw_data.get('name', 'Unknown Recipe'),
                ingredients=[],
                instructions='',
                description=raw_data.get('description', ''),
                source_url=url
            )
    
    def scrape_recipe(self, url: str) -> Optional[Recipe]:
        """Scrape recipe from URL using multiple extraction methods"""
        try:
            self.logger.info(f"Scraping recipe from: {url}")
            
            # Rate limiting
            time.sleep(self.delay)
            
            # Fetch page
            response = self.session.get(url, timeout=30)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Try different extraction methods in order of preference
            recipe_data = None
            
            # 1. Try JSON-LD structured data (most reliable)
            recipe_data = self.extract_json_ld_recipe(soup)
            if recipe_data:
                self.logger.info("Extracted recipe using JSON-LD")
            
            # 2. Try microdata
            if not recipe_data:
                recipe_data = self.extract_microdata_recipe(soup)
                if recipe_data:
                    self.logger.info("Extracted recipe using microdata")
            
            # 3. Fallback to HTML parsing
            if not recipe_data:
                recipe_data = self.extract_fallback_recipe(soup, url)
                if recipe_data:
                    self.logger.info("Extracted recipe using fallback method")
            
            if not recipe_data:
                self.logger.warning(f"Could not extract recipe data from: {url}")
                return None
            
            # Normalize and return recipe
            recipe = self.normalize_recipe_data(recipe_data, url)
            
            if not recipe.title or not recipe.ingredients:
                self.logger.warning(f"Incomplete recipe data from: {url}")
                return None
            
            self.logger.info(f"Successfully scraped recipe: {recipe.title}")
            return recipe
            
        except requests.exceptions.RequestException as e:
            self.logger.error(f"Request failed for {url}: {e}")
            return None
        except Exception as e:
            self.logger.error(f"Error scraping recipe from {url}: {e}")
            return None

if __name__ == "__main__":
    # Test scraper
    scraper = RecipeScraper()
    
    # Test URLs
    test_urls = [
        "https://www.allrecipes.com/recipe/213742/cheesy-chicken-broccoli-casserole/",
        "https://www.foodnetwork.com/recipes/alton-brown/baked-macaroni-and-cheese-recipe-1939524"
    ]
    
    for url in test_urls:
        recipe = scraper.scrape_recipe(url)
        if recipe:
            print(f"\n=== {recipe.title} ===")
            print(f"Ingredients: {len(recipe.ingredients)}")
            print(f"Prep Time: {recipe.prep_time} min")
            print(f"Description: {recipe.description[:100]}...")
        else:
            print(f"Failed to scrape: {url}")