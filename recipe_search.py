#!/usr/bin/env python3
"""
Recipe Search Interface
Interactive command-line interface for searching recipes
"""

import os
import sys
from typing import Dict, List, Any
from dotenv import load_dotenv
from recipe_aggregator import RecipeAggregator

class RecipeSearchInterface:
    """Interactive search interface for recipe database"""
    
    def __init__(self, aggregator: RecipeAggregator):
        self.aggregator = aggregator
    
    def display_recipe(self, recipe: Dict[str, Any], show_full: bool = False):
        """Display a single recipe with formatting"""
        print(f"\n{'='*60}")
        print(f"📗 {recipe.get('title', 'Unknown Recipe')}")
        print(f"{'='*60}")
        
        # Basic info
        if recipe.get('author'):
            print(f"👨‍🍳 Author: {recipe['author']}")
        
        if recipe.get('source_name'):
            print(f"🌐 Source: {recipe['source_name']}")
        
        # Times and servings
        info_line = []
        if recipe.get('prep_time'):
            info_line.append(f"⏱️ Prep: {recipe['prep_time']}min")
        if recipe.get('cook_time'):
            info_line.append(f"🔥 Cook: {recipe['cook_time']}min")
        if recipe.get('total_time'):
            info_line.append(f"⏰ Total: {recipe['total_time']}min")
        if recipe.get('servings'):
            info_line.append(f"👥 Serves: {recipe['servings']}")
        
        if info_line:
            print(" | ".join(info_line))
        
        # Rating and difficulty
        rating_line = []
        if recipe.get('rating'):
            stars = "⭐" * int(recipe['rating'])
            rating_line.append(f"Rating: {stars} ({recipe['rating']:.1f})")
        if recipe.get('difficulty'):
            rating_line.append(f"Difficulty: {recipe['difficulty']}")
        
        if rating_line:
            print(" | ".join(rating_line))
        
        # Cuisine and dietary tags
        tags = []
        if recipe.get('cuisine_type'):
            tags.append(f"🍽️ {recipe['cuisine_type']}")
        if recipe.get('meal_type'):
            tags.append(f"🕐 {recipe['meal_type']}")
        if recipe.get('dietary_tags'):
            for tag in recipe['dietary_tags']:
                if tag == 'vegetarian':
                    tags.append("🥬 Vegetarian")
                elif tag == 'vegan':
                    tags.append("🌱 Vegan")
                elif tag == 'gluten-free':
                    tags.append("🌾 Gluten-Free")
                else:
                    tags.append(f"🏷️ {tag}")
        
        if tags:
            print(" ".join(tags))
        
        # Description
        if recipe.get('description'):
            print(f"\n📝 Description:")
            print(recipe['description'])
        
        # Similarity score (if present)
        if 'similarity_score' in recipe:
            print(f"\n🎯 Match Score: {recipe['similarity_score']:.3f}")
        
        if show_full:
            # Ingredients
            if recipe.get('ingredients'):
                print(f"\n🛒 Ingredients ({len(recipe['ingredients'])}):")
                for i, ingredient in enumerate(recipe['ingredients'], 1):
                    print(f"  {i:2d}. {ingredient}")
            
            # Instructions
            if recipe.get('instructions'):
                print(f"\n👩‍🍳 Instructions:")
                instructions = recipe['instructions'].split('\n') if isinstance(recipe['instructions'], str) else recipe['instructions']
                for i, instruction in enumerate(instructions, 1):
                    if instruction.strip():
                        print(f"  {i:2d}. {instruction.strip()}")
            
            # URL
            if recipe.get('source_url'):
                print(f"\n🔗 URL: {recipe['source_url']}")
        
        print(f"{'='*60}")
    
    def display_search_results(self, results: List[Dict[str, Any]], query: str):
        """Display search results with summary"""
        if not results:
            print(f"\n❌ No recipes found for: '{query}'")
            return
        
        print(f"\n🔍 Found {len(results)} recipe(s) for: '{query}'")
        print(f"{'='*60}")
        
        for i, recipe in enumerate(results, 1):
            print(f"\n{i}. {recipe.get('title', 'Unknown Recipe')}")
            
            # Brief info
            info_parts = []
            if recipe.get('total_time'):
                info_parts.append(f"{recipe['total_time']}min")
            if recipe.get('servings'):
                info_parts.append(f"serves {recipe['servings']}")
            if recipe.get('rating'):
                info_parts.append(f"⭐{recipe['rating']:.1f}")
            
            if info_parts:
                print(f"   {' • '.join(info_parts)}")
            
            if recipe.get('description'):
                desc = recipe['description']
                if len(desc) > 100:
                    desc = desc[:100] + "..."
                print(f"   {desc}")
            
            if 'similarity_score' in recipe:
                print(f"   🎯 Match: {recipe['similarity_score']:.3f}")
    
    def parse_filters(self, filter_str: str) -> Dict[str, Any]:
        """Parse filter string into filter dictionary"""
        filters = {}
        
        if not filter_str.strip():
            return filters
        
        # Simple filter parsing: key:value, key:value1,value2
        parts = filter_str.split(',')
        
        for part in parts:
            part = part.strip()
            if ':' not in part:
                continue
            
            key, value = part.split(':', 1)
            key = key.strip()
            value = value.strip()
            
            # Handle multiple values
            if ',' in value:
                filters[key] = [v.strip() for v in value.split(',')]
            else:
                filters[key] = value
        
        return filters
    
    def run_interactive_search(self):
        """Run interactive search session"""
        print("🍳 Recipe Brain - Semantic Recipe Search")
        print("=" * 50)
        print("Search for recipes using natural language!")
        print("Examples:")
        print("  - 'quick weeknight pasta dishes'")
        print("  - 'healthy breakfast with protein'") 
        print("  - 'chocolate desserts for parties'")
        print("  - 'vegetarian comfort food'")
        print("\nCommands:")
        print("  /help    - Show this help")
        print("  /quit    - Exit")
        print("  /stats   - Show collection stats")
        print("  /filters - Show available filter values")
        print("=" * 50)
        
        while True:
            try:
                # Get search query
                query = input("\n🔍 Search: ").strip()
                
                if not query:
                    continue
                
                # Handle commands
                if query.startswith('/'):
                    if query == '/quit' or query == '/q':
                        print("👋 Goodbye!")
                        break
                    elif query == '/help' or query == '/h':
                        print("\n📖 Help:")
                        print("Enter natural language queries to search for recipes")
                        print("You can also use filters: cuisine_type:italian, recipe_category:dessert")
                        continue
                    elif query == '/stats':
                        self.show_stats()
                        continue
                    
                    elif query == '/filters':
                        self.show_available_filters()
                        continue
                    else:
                        print(f"❌ Unknown command: {query}")
                        continue
                
                # Parse filters if present
                filters = {}
                if '|' in query:
                    query, filter_str = query.split('|', 1)
                    query = query.strip()
                    filters = self.parse_filters(filter_str)
                
                # Get search preferences
                try:
                    limit_str = input("📊 Number of results (default 5): ").strip()
                    limit = int(limit_str) if limit_str else 5
                    limit = max(1, min(limit, 20))  # Limit between 1-20
                except ValueError:
                    limit = 5
                
                # Perform search
                print(f"\n⏳ Searching for '{query}'...")
                results = self.aggregator.search_recipes(query, limit=limit, filters=filters)
                
                if not results:
                    print(f"❌ No recipes found for: '{query}'")
                    continue
                
                # Display results
                self.display_search_results(results, query)
                
                # Ask if user wants to see detailed recipe
                while True:
                    detail_input = input(f"\n📖 View recipe details (1-{len(results)}) or Enter to search again: ").strip()
                    
                    if not detail_input:
                        break
                    
                    try:
                        recipe_num = int(detail_input)
                        if 1 <= recipe_num <= len(results):
                            self.display_recipe(results[recipe_num - 1], show_full=True)
                        else:
                            print(f"❌ Please enter a number between 1 and {len(results)}")
                    except ValueError:
                        print("❌ Please enter a valid number")
                        continue
                    
                    break
                
            except KeyboardInterrupt:
                print("\n\n👋 Goodbye!")
                break
            except EOFError:
                print("\n\n👋 Goodbye!")
                break
            except Exception as e:
                print(f"❌ Error: {e}")
                continue
    
    def show_stats(self):
        """Show collection statistics"""
        try:
            # Check both collections - enhanced and base
            collections = self.aggregator.qdrant_client.get_collections()
            collection_names = [col.name for col in collections.collections]
            
            # Try enhanced collection first (where recipes are actually stored)
            if "recipe_brain_enhanced" in collection_names:
                collection_name = "recipe_brain_enhanced"
            else:
                collection_name = self.aggregator.collection_name
            
            # Use the same robust method as enhanced aggregator
            from qdrant_client.http.models import Filter, FieldCondition, MatchValue
            
            # Count all points by scrolling through collection
            total_count = 0
            offset = None
            while True:
                result = self.aggregator.qdrant_client.scroll(
                    collection_name=collection_name,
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
            
            print(f"\n📊 Recipe Collection Stats:")
            print(f"   Total Recipes: {total_count}")
            print(f"   Collection: {collection_name}")
            print(f"   Vector Size: 1536 (OpenAI text-embedding-3-small)")
            
        except Exception as e:
            print(f"❌ Could not retrieve stats: {e}")
    
    def show_available_filters(self):
        """Show available filter values by analyzing recipe data"""
        try:
            # Get collection name (same logic as stats)
            collections = self.aggregator.qdrant_client.get_collections()
            collection_names = [col.name for col in collections.collections]
            
            if "recipe_brain_enhanced" in collection_names:
                collection_name = "recipe_brain_enhanced"
            else:
                collection_name = self.aggregator.collection_name
            
            print(f"\n🎯 Available Filters:")
            print("=" * 40)
            
            # Sample recipes to analyze available filter values
            result = self.aggregator.qdrant_client.scroll(
                collection_name=collection_name,
                limit=50,  # Sample more recipes for better coverage
                with_payload=True
            )
            
            if not result[0]:
                print("❌ No recipes found in collection")
                return
            
            # Analyze filter fields (only include fields that might have data)
            filter_analysis = {
                'cuisine_type': set(),
                'source_name': set(),
                'recipe_category': set(),  # AI-generated categories
            }
            
            # Special handling for timing ranges
            timing_ranges = {
                'prep_time': {'quick': [], 'medium': [], 'long': []},
                'total_time': {'quick': [], 'medium': [], 'long': []}
            }
            
            for recipe in result[0]:
                payload = recipe.payload
                
                # Collect unique values for each filterable field
                for field in filter_analysis:
                    value = payload.get(field)
                    if value and value.strip():
                        filter_analysis[field].add(value.strip())
                
                # Analyze timing data
                for time_field in timing_ranges:
                    time_value = payload.get(time_field)
                    if time_value and isinstance(time_value, (int, float)):
                        if time_value <= 15:
                            timing_ranges[time_field]['quick'].append(payload.get('title', 'Unknown'))
                        elif time_value <= 45:
                            timing_ranges[time_field]['medium'].append(payload.get('title', 'Unknown'))
                        else:
                            timing_ranges[time_field]['long'].append(payload.get('title', 'Unknown'))
            
            # Display available filters
            for field, values in filter_analysis.items():
                if values:
                    print(f"\n📝 {field}:")
                    for value in sorted(values):
                        print(f"   • {value}")
                    print(f"   Usage: {field}:{list(values)[0]}")
                else:
                    print(f"\n📝 {field}: (no values found)")
            
            # Display timing filters
            for time_field, ranges in timing_ranges.items():
                if any(ranges.values()):
                    print(f"\n⏱️  {time_field} (minutes):")
                    for range_name, recipes in ranges.items():
                        count = len(recipes)
                        if count > 0:
                            if range_name == 'quick':
                                print(f"   • quick (≤15 min): {count} recipes")
                            elif range_name == 'medium':
                                print(f"   • medium (16-45 min): {count} recipes") 
                            else:
                                print(f"   • long (>45 min): {count} recipes")
                    
                    # Show usage for numeric filtering
                    print(f"   Usage: {time_field}:<=15 or {time_field}:>30")
            
            print(f"\n💡 Usage Examples:")
            print(f"   • pasta dishes cuisine_type:italian")
            print(f"   • dessert recipes recipe_category:dessert")
            print(f"   • quick condiments recipe_category:condiment prep_time:<=15")
            print(f"   • spendwithpennies recipes source_name:spendwithpennies.com")
            
            print(f"\n⚠️  Note: meal_type, dietary_tags, and difficulty are not currently")
            print(f"   populated by the recipe scraper. Available filters are cuisine_type,")
            print(f"   source_name, recipe_category, prep_time, and total_time.")
            
        except Exception as e:
            print(f"❌ Could not retrieve filters: {e}")

def main():
    # Load environment variables
    load_dotenv()
    
    openai_key = os.getenv("OPENAI_API_KEY")
    if not openai_key:
        print("❌ Error: OPENAI_API_KEY environment variable required")
        print("Create a .env file with your OpenAI API key:")
        print("OPENAI_API_KEY=your-key-here")
        sys.exit(1)
    
    try:
        # Initialize aggregator
        print("🔄 Initializing Recipe Brain...")
        aggregator = RecipeAggregator(openai_key)
        
        # Check if enhanced collection exists and use it
        collections = aggregator.qdrant_client.get_collections()
        collection_names = [col.name for col in collections.collections]
        if "recipe_brain_enhanced" in collection_names:
            aggregator.collection_name = "recipe_brain_enhanced"
            print("✅ Using enhanced recipe collection")
        else:
            print("✅ Using base recipe collection")
        
        # Create search interface
        search_interface = RecipeSearchInterface(aggregator)
        
        # Run interactive search
        search_interface.run_interactive_search()
        
    except Exception as e:
        print(f"❌ Error initializing Recipe Brain: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()