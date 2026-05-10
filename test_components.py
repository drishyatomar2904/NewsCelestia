"""
Test script to verify the news intelligence platform components
"""
import sys
import os

# Add backend to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'backend'))

def test_imports():
    """Test that all modules can be imported"""
    try:
        from app.models import Article
        from app.schemas import ArticleBase, ArticleCreate, Article
        from app.main import app
        from news_fetcher import fetch_news_from_api, store_articles
        from ai_processor import process_article, generate_mock_summary, generate_mock_sentiment, generate_mock_insights
        from database import engine, SessionLocal, Base
        
        print("✓ All imports successful")
        return True
    except Exception as e:
        print(f"✗ Import error: {e}")
        return False

def test_database_creation():
    """Test that database tables can be created"""
    try:
        from database import engine
        from app.models import Base
        
        Base.metadata.create_all(bind=engine)
        print("✓ Database tables created successfully")
        return True
    except Exception as e:
        print(f"✗ Database creation error: {e}")
        return False

def test_ai_processor():
    """Test AI processing functions"""
    try:
        from ai_processor import generate_mock_summary, generate_mock_sentiment, generate_mock_insights
        
        # Test summary generation
        summary = generate_mock_summary("Test Article", "This is a test article content.")
        assert isinstance(summary, str) and len(summary) > 0
        
        # Test sentiment generation
        sentiment = generate_mock_sentiment("Test Article", "This is a test article content.")
        assert sentiment in ["positive", "negative", "neutral"]
        
        # Test insights generation
        insights = generate_mock_insights("Test Article", "This is a test article content.")
        assert isinstance(insights, list) and 3 <= len(insights) <= 5
        
        print("✓ AI processor tests passed")
        return True
    except Exception as e:
        print(f"✗ AI processor test error: {e}")
        return False

if __name__ == "__main__":
    print("Running component tests...")
    
    tests = [
        test_imports,
        test_database_creation,
        test_ai_processor
    ]
    
    passed = 0
    total = len(tests)
    
    for test in tests:
        if test():
            passed += 1
    
    print(f"\nResults: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All tests passed!")
        sys.exit(0)
    else:
        print("❌ Some tests failed")
        sys.exit(1)