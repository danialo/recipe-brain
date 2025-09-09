import { auth } from './firebase';

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

// Get auth token for API requests
async function getAuthToken(): Promise<string | null> {
  if (!auth.currentUser) {
    return null;
  }
  
  try {
    return await auth.currentUser.getIdToken();
  } catch (error) {
    console.error('Error getting auth token:', error);
    return null;
  }
}

class APIClient {
  private async makeRequest<T>(endpoint: string, options: RequestInit = {}): Promise<T> {
    const url = `${API_BASE_URL}${endpoint}`;
    
    const defaultHeaders: HeadersInit = {
      'Content-Type': 'application/json',
    };

    // Add auth token if available
    const token = await getAuthToken();
    if (token) {
      defaultHeaders['Authorization'] = `Bearer ${token}`;
    }

    const config: RequestInit = {
      ...options,
      headers: {
        ...defaultHeaders,
        ...options.headers,
      },
    };

    try {
      const response = await fetch(url, config);
      
      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }
      
      return await response.json();
    } catch (error) {
      console.error('API request failed:', error);
      throw error;
    }
  }

  // Recipe search - connects to your Python recipe_search.py
  async searchRecipes(query: string, filters: SearchFilters = {}): Promise<SearchResponse> {
    const searchParams = new URLSearchParams();
    searchParams.append('q', query);
    
    if (filters.category) {
      searchParams.append('category', filters.category);
    }
    
    if (filters.maxPrepTime) {
      searchParams.append('max_prep_time', filters.maxPrepTime.toString());
    }

    return this.makeRequest<SearchResponse>(`/api/search?${searchParams.toString()}`);
  }

  // Get recipe by ID or URL
  async getRecipe(id: string): Promise<Recipe> {
    return this.makeRequest<Recipe>(`/api/recipes/${id}`);
  }

  // User authentication
  async register(userData: { name: string; email: string; password: string }) {
    return this.makeRequest('/api/auth/register', {
      method: 'POST',
      body: JSON.stringify(userData),
    });
  }

  async login(credentials: { email: string; password: string }) {
    return this.makeRequest('/api/auth/login', {
      method: 'POST',
      body: JSON.stringify(credentials),
    });
  }

  async logout() {
    return this.makeRequest('/api/auth/logout', {
      method: 'POST',
    });
  }

  // User recipes
  async saveRecipe(recipeId: string) {
    return this.makeRequest('/api/user/recipes', {
      method: 'POST',
      body: JSON.stringify({ recipe_id: recipeId }),
    });
  }

  async getSavedRecipes(): Promise<Recipe[]> {
    return this.makeRequest<Recipe[]>('/api/user/recipes');
  }

  // User favorites (requires auth)
  async getFavorites() {
    return this.makeRequest('/api/user/favorites');
  }

  async addToFavorites(recipeData: any) {
    return this.makeRequest('/api/user/favorites', {
      method: 'POST',
      body: JSON.stringify(recipeData),
    });
  }

  async removeFromFavorites(recipeId: string) {
    return this.makeRequest(`/api/user/favorites/${recipeId}`, {
      method: 'DELETE',
    });
  }

  // User profile (requires auth)
  async getUserProfile() {
    return this.makeRequest('/api/user/profile');
  }

  // Token verification (requires auth)
  async verifyToken() {
    return this.makeRequest('/api/auth/verify');
  }

  // User collections (requires auth)
  async getCollections() {
    return this.makeRequest('/api/user/collections');
  }

  async createCollection(name: string, description: string = '') {
    return this.makeRequest('/api/user/collections', {
      method: 'POST',
      body: JSON.stringify({ name, description }),
    });
  }

  async addToCollection(collectionId: number, recipeId: string) {
    return this.makeRequest(`/api/user/collections/${collectionId}/recipes`, {
      method: 'POST',
      body: JSON.stringify({ recipe_id: recipeId }),
    });
  }

  // Health check - useful for testing connection
  async healthCheck() {
    return this.makeRequest('/api/health');
  }
}

// Export singleton instance
export const apiClient = new APIClient();

// Helper function to call your existing Python script directly (for development)
export async function searchRecipesDirect(query: string): Promise<Recipe[]> {
  try {
    // This would call your Python script via a simple HTTP server wrapper
    // For now, return mock data that matches your search results format
    return [
      {
        title: 'Chicken Pasta with Herbs',
        description: 'Delicious creamy pasta with fresh herbs and tender chicken',
        url: 'https://spendwithpennies.com/chicken-herb-pasta',
        prep_time: 15,
        cook_time: 20,
        category: 'main_dish',
        score: 0.95,
      },
    ];
  } catch (error) {
    console.error('Direct search failed:', error);
    return [];
  }
}