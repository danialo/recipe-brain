# Recipe Brain 🍳

An intelligent recipe aggregation and semantic search system that collects recipes from RSS feeds, scrapes full content, and enables natural language search using vector embeddings.

## Features

- **RSS Feed Monitoring**: Automatically monitors popular recipe blogs
- **Smart Recipe Scraping**: Extracts structured recipe data using JSON-LD, microdata, and fallback parsing
- **Semantic Search**: Uses OpenAI embeddings for natural language recipe queries
- **Vector Database**: Stores recipes in Qdrant for fast similarity search
- **AI Recipe Categorization**: Automatically categorizes recipes (main_dish, dessert, condiment, etc.)
- **High Success Rate**: 85% scraping success rate with detailed ingredient and instruction extraction

## Architecture

- **Enhanced Recipe Aggregator**: Main collection system with full content scraping
- **Recipe Scraper**: Multi-method extraction (JSON-LD → microdata → fallback HTML parsing)
- **Vector Search**: OpenAI embeddings + Qdrant for semantic recipe search
- **Deduplication**: Content-based hashing to avoid duplicate recipes

## Quick Start

### Prerequisites

- Python 3.12+
- Qdrant vector database running on localhost:6333
- OpenAI API key

### Installation

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd recipe-brain
   ```

2. **Set up environment**
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   ```

3. **Configure environment variables**
   ```bash
   cp .env.example .env
   # Edit .env with your OpenAI API key
   ```

4. **Start Qdrant** (if not running)
   ```bash
   docker run -p 6333:6333 qdrant/qdrant
   ```

### Usage

**Run the recipe aggregator:**
```bash
./run_aggregator.sh
```

**Search recipes:**
```bash
python recipe_search.py "chicken pasta with herbs"
# Or search by category:
# "dessert recipes recipe_category:dessert"
# "quick condiments recipe_category:condiment prep_time:<=15"
```

## Current Data Sources

- **Spend with Pennies** (`spendwithpennies.com`) - Easy tested recipes
- **The Recipe Critic** (`therecipecritic.com`) - Family-friendly recipes  
- **Skinnytaste** (`skinnytaste.com`) - Healthy delicious recipes
- **Smitten Kitchen** (`smittenkitchen.com`) - Unfussy cooking recipes
- **Pinch of Yum** (`pinchofyum.com`) - Popular food blog with tested recipes
- **Minimalist Baker** (`minimalistbaker.com`) - Simple plant-based & gluten-free
- **Well Plated** (`wellplated.com`) - Healthy wholesome recipes
- **Love and Lemons** (`loveandlemons.com`) - Vegetarian & vegan focused

## Performance

- **Recipe Collection**: ~70+ recipes from 8 feeds
- **Scraping Success**: 85% success rate
- **AI Categorization**: Auto-categorizes into 9 categories (main_dish, dessert, condiment, etc.)
- **Data Quality**:
  - 100% have ingredients
  - 83% have detailed instructions  
  - 60% have timing information
  - 100% have AI-generated categories
- **Search**: Semantic similarity using 1536-dimension embeddings with category filtering

## Files

### Core Components
- `enhanced_recipe_aggregator.py` - Main aggregation system
- `recipe_aggregator.py` - Base aggregator class
- `recipe_scraper.py` - Multi-method recipe extraction
- `recipe_search.py` - Semantic search interface

### Configuration
- `.env.example` - Environment variable template
- `requirements.txt` - Python dependencies
- `run_aggregator.sh` - Automated setup and execution script

### Data Models
- Recipe dataclass with comprehensive fields (ingredients, instructions, timing, metadata)
- Content-based deduplication using MD5 hashing
- Structured payload storage in Qdrant

## Recipe Extraction Methods

1. **JSON-LD Structured Data** (Preferred)
   - Most reliable, used by modern recipe sites
   - Extracts complete recipe with metadata

2. **Microdata Extraction**
   - Fallback for sites using schema.org microdata
   - Enhanced with custom selectors for instruction patterns

3. **HTML Fallback Parsing**
   - Last resort using common CSS selectors
   - Handles various recipe site layouts

## AI Recipe Categorization

The system automatically categorizes recipes using OpenAI's GPT-4o-mini model:

**Available Categories:**
- `main_dish` - Complete meals, entrees
- `dessert` - Sweets, cakes, cookies
- `condiment` - Sauces, dressings, marinades
- `appetizer` - Starters, dips, small plates
- `side_dish` - Accompaniments, salads
- `breakfast` - Morning meals, overnight oats
- `beverage` - Drinks, smoothies
- `snack` - Quick bites, finger foods
- `soup` - Broths, bisques, stews

**Cost-Effective:** Uses minimal tokens (~$0.01 for 40 recipes) with consistent categorization.

## Development

### Adding New RSS Feeds

Edit the `rss_feeds` list in `enhanced_recipe_aggregator.py`:
```python
self.rss_feeds = [
    "https://newsite.com/feed",
    # ... existing feeds
]
```

### Testing Single Recipes

```python
from recipe_scraper import RecipeScraper
scraper = RecipeScraper()
recipe = scraper.scrape_recipe("https://example.com/recipe")
```

### Debugging Scraping Issues

Run the debug script on failing URLs:
```python
from debug_scraper import debug_recipe_scraping
debug_recipe_scraping()  # Edit URLs in the function
```

## Environment Variables

```env
OPENAI_API_KEY=your-openai-api-key-here
QDRANT_HOST=localhost
QDRANT_PORT=6333
```

## Contributing

1. Test new recipe sites with the scraper
2. Add enhanced CSS selectors for instruction extraction
3. Improve timing information extraction
4. Add new RSS feeds from popular recipe blogs

## License

MIT License - see LICENSE file for details