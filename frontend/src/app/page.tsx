export default function Home() {
  return (
    <div className="min-h-screen bg-gradient-to-br from-orange-50 to-red-50">
      <div className="container mx-auto px-4 py-16">
        <div className="text-center">
          <h1 className="text-4xl font-bold text-gray-800 mb-4">
            🍳 Recipe Brain
          </h1>
          <p className="text-xl text-gray-600 mb-8">
            Intelligent Recipe Aggregation & Search
          </p>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            <div className="bg-white p-6 rounded-lg shadow-md">
              <h2 className="text-xl font-semibold mb-2">Smart Search</h2>
              <p>Find recipes using natural language queries</p>
            </div>
            <div className="bg-white p-6 rounded-lg shadow-md">
              <h2 className="text-xl font-semibold mb-2">Auto Collection</h2>
              <p>Aggregates from top recipe blogs automatically</p>
            </div>
            <div className="bg-white p-6 rounded-lg shadow-md">
              <h2 className="text-xl font-semibold mb-2">AI Categorization</h2>
              <p>Intelligent recipe classification and tagging</p>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}