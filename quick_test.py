"""
INSTANT TEST VERSION - Uses sample data (0 seconds)
Tests all features immediately without waiting for data collection
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import random
import sys
from pathlib import Path

# Add current directory to path
sys.path.insert(0, str(Path(__file__).parent))

# Import from main file
from app_review_analysis import AppReviewAnalyzer


def create_realistic_sample_data(num_reviews=100):
    """Create realistic sample data instantly"""
    print("\n📝 Creating sample data for instant testing...")

    # Realistic review templates
    negative_templates = [
        "app crashes constantly", "login not working", "too many bugs",
        "very slow loading", "terrible update ruined everything",
        "lost all my data", "cannot send messages", "app keeps freezing",
        "battery drain issue", "interface confusing", "ads everywhere",
        "subscription too expensive", "features removed", "privacy concerns"
    ]

    neutral_templates = [
        "its okay", "average app", "nothing special", "could be better",
        "decent features", "works fine sometimes", "needs improvement"
    ]

    positive_templates = [
        "love this app", "great features", "very easy to use",
        "fast and reliable", "best app ever", "highly recommended",
        "perfect for my needs", "excellent design", "works perfectly",
        "amazing experience", "smooth performance", "intuitive interface"
    ]

    reviews = []
    base_date = datetime.now() - timedelta(days=60)

    for i in range(num_reviews):
        # Realistic rating distribution
        rand = random.random()
        if rand < 0.25:  # 25% negative (1-2 stars)
            rating = random.choice([1, 1, 2])
            template = random.choice(negative_templates)
        elif rand < 0.40:  # 15% neutral (3 stars)
            rating = 3
            template = random.choice(neutral_templates)
        else:  # 60% positive (4-5 stars)
            rating = random.choice([4, 5, 5])
            template = random.choice(positive_templates)

        # Add variation to text
        variations = [
            template,
            template.capitalize(),
            f"{template}. would not recommend" if rating <= 2 else f"{template}. highly recommended",
            f"{template}! " + random.choice(["please fix", "keep it up", "thanks"]),
        ]

        reviews.append({
            'review_text': random.choice(variations),
            'rating': rating,
            'date': base_date + timedelta(days=random.randint(0, 60))
        })

    df = pd.DataFrame(reviews)
    print(f"✓ Created {len(df)} realistic sample reviews")
    return df


def run_instant_test():
    """Run analysis with sample data - completes in 5 seconds!"""
    print("""
╔══════════════════════════════════════════════════════════════════════╗
║                                                                      ║
║   INSTANT TEST MODE - Uses Sample Data                             ║
║   Completes in 5 seconds!                                           ║
║                                                                      ║
╚══════════════════════════════════════════════════════════════════════╝
    """)

    # Create analyzer
    analyzer = AppReviewAnalyzer("sample.app", max_reviews=100)

    print("\n" + "="*80)
    print("APP STORE REVIEWS ANALYSIS - INSTANT TEST")
    print("="*80)

    # Create sample data instead of collecting
    print("\n" + "="*80)
    print("PHASE A: DATA COLLECTION (Using Sample Data)")
    print("="*80)
    analyzer.df = create_realistic_sample_data(100)
    analyzer.df.to_csv('output/data/raw_reviews.csv', index=False)
    print(f"✓ Saved: output/data/raw_reviews.csv")

    # Phase B: Preprocessing
    analyzer.preprocess_reviews()

    # Phase C: Analysis
    analyzer.analyze()

    # Phase D: Visualization
    analyzer.visualize()

    # Summary
    analyzer.generate_summary()

    print("\n" + "="*80)
    print("✅ INSTANT TEST COMPLETE!")
    print("="*80)
    print("\n📁 Output Files:")
    print("   • Data: output/data/")
    print("   • Visualizations: output/visualizations/")
    print("   • Summary: output/MANAGEMENT_SUMMARY_*.txt")
    print("\n🎉 All features tested successfully!")
    print("\nNext: Edit app_review_analysis.py and change to real app + 1000 reviews")


if __name__ == "__main__":
    run_instant_test()
    input("\nPress Enter to exit...")
