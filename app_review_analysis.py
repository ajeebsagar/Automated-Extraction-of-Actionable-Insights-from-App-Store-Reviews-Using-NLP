"""
App Store Reviews Analysis System
Solves: "How can a small software company identify specific reasons for user frustration?"

Problem Statement Implementation:
- Phase A: Data Collection (Google Play Store)
- Phase B: Text Pre-processing (Lowercasing, Noise Removal, Tokenization)
- Phase C: Sentiment & Frequency Analysis (Sentiment, Bigrams, Rating Correlation)
- Phase D: Insights & Visualization (Trend Lines, Word Clouds, Distribution)
"""

import pandas as pd
import numpy as np
from datetime import datetime
from pathlib import Path
import re
from collections import Counter

# NLP Libraries
import nltk
from nltk.corpus import stopwords
from textblob import TextBlob

# Visualization
import matplotlib.pyplot as plt
import seaborn as sns
from wordcloud import WordCloud

# Scraping
from google_play_scraper import app, reviews_all, Sort

# Setup
sns.set_style("whitegrid")
plt.rcParams['figure.figsize'] = (12, 6)


class AppReviewAnalyzer:
    """Main class for analyzing app store reviews"""

    def __init__(self, app_id, max_reviews=1000):
        self.app_id = app_id
        self.max_reviews = max_reviews
        self.df = None

        # Download NLTK data
        try:
            nltk.data.find('corpora/stopwords')
        except LookupError:
            print("Downloading NLTK stopwords...")
            nltk.download('stopwords', quiet=True)

        self.stop_words = set(stopwords.words('english'))

        # Create directories
        Path("output/data").mkdir(parents=True, exist_ok=True)
        Path("output/visualizations").mkdir(parents=True, exist_ok=True)

    # ========================================================================
    # PHASE A: DATA COLLECTION
    # ========================================================================

    def collect_reviews(self):
        """
        Phase A: Data Collection from Google Play Store
        Captures: Review Text, Star Rating, Date
        """
        print("\n" + "="*80)
        print("PHASE A: DATA COLLECTION")
        print("="*80)

        try:
            # Get app information
            print(f"Fetching app info for: {self.app_id}")
            app_info = app(self.app_id, lang='en', country='us')
            print(f"✓ Found: {app_info['title']}")

            # Collect reviews with timeout protection
            print(f"Collecting {self.max_reviews} reviews...")
            print("Note: This may take 2-3 minutes for Google Play API...")

            try:
                from func_timeout import func_timeout, FunctionTimedOut
                # Try with 2 minute timeout
                reviews_data = func_timeout(120, reviews_all,
                    args=(self.app_id,),
                    kwargs={'sleep_milliseconds': 0, 'lang': 'en', 'country': 'us', 'sort': Sort.NEWEST}
                )
            except:
                # Fallback without timeout if func_timeout not installed
                reviews_data = reviews_all(
                    self.app_id,
                    sleep_milliseconds=0,
                    lang='en',
                    country='us',
                    sort=Sort.NEWEST
                )

            # Limit to max_reviews
            if len(reviews_data) > self.max_reviews:
                reviews_data = reviews_data[:self.max_reviews]

            print(f"✓ Collected {len(reviews_data)} reviews")

            # Convert to DataFrame
            self.df = pd.DataFrame(reviews_data)

            # Rename and select required columns
            self.df = self.df.rename(columns={
                'content': 'review_text',
                'score': 'rating',
                'at': 'date'
            })

            # Keep only required columns
            self.df = self.df[['review_text', 'rating', 'date']].copy()

            # Save raw data
            self.df.to_csv('output/data/raw_reviews.csv', index=False)
            print(f"✓ Saved raw data: output/data/raw_reviews.csv")

            print(f"\n📊 Data Summary:")
            print(f"   Total Reviews: {len(self.df)}")
            print(f"   Date Range: {self.df['date'].min()} to {self.df['date'].max()}")
            print(f"   Average Rating: {self.df['rating'].mean():.2f}")

            return True

        except Exception as e:
            print(f"❌ Error collecting reviews: {str(e)}")
            return False

    # ========================================================================
    # PHASE B: TEXT PRE-PROCESSING
    # ========================================================================

    def preprocess_text(self, text):
        """
        Phase B: Text Pre-processing
        - Lowercasing
        - Noise Removal (emojis, special characters, stop words)
        - Tokenization
        """
        if not isinstance(text, str):
            return ""

        # Lowercasing
        text = text.lower()

        # Remove URLs
        text = re.sub(r'http\S+|www\S+|https\S+', '', text)

        # Remove emojis and special characters
        text = re.sub(r'[^\w\s]', ' ', text)

        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text).strip()

        # Tokenization and stop word removal
        tokens = text.split()
        tokens = [word for word in tokens if word not in self.stop_words and len(word) > 2]

        return ' '.join(tokens)

    def preprocess_reviews(self):
        """Apply preprocessing to all reviews"""
        print("\n" + "="*80)
        print("PHASE B: TEXT PRE-PROCESSING")
        print("="*80)

        print("Applying preprocessing...")
        print("  • Lowercasing")
        print("  • Noise Removal")
        print("  • Stop Word Removal")
        print("  • Tokenization")

        self.df['processed_text'] = self.df['review_text'].apply(self.preprocess_text)

        # Save processed data
        self.df.to_csv('output/data/processed_reviews.csv', index=False)
        print(f"\n✓ Processed {len(self.df)} reviews")
        print(f"✓ Saved: output/data/processed_reviews.csv")

    # ========================================================================
    # PHASE C: SENTIMENT & FREQUENCY ANALYSIS
    # ========================================================================

    def analyze_sentiment(self):
        """Sentiment Analysis: Categorize into Positive, Neutral, Negative"""
        print("\n1. Sentiment Analysis...")

        def get_sentiment(text):
            if not text:
                return 'neutral'
            polarity = TextBlob(text).sentiment.polarity
            if polarity > 0.1:
                return 'positive'
            elif polarity < -0.1:
                return 'negative'
            else:
                return 'neutral'

        self.df['sentiment'] = self.df['processed_text'].apply(get_sentiment)
        print("   ✓ Categorized reviews into Positive, Neutral, Negative")

    def extract_bigrams(self):
        """N-Gram Analysis: Extract bigrams (two-word phrases)"""
        print("\n2. Bigram Analysis...")

        bigrams = []
        for text in self.df['processed_text']:
            words = text.split()
            for i in range(len(words) - 1):
                bigrams.append(f"{words[i]} {words[i+1]}")

        bigram_counts = Counter(bigrams)
        self.top_bigrams = bigram_counts.most_common(30)

        print(f"   ✓ Extracted {len(bigram_counts)} unique bigrams")
        print(f"   Top 5 bigrams:")
        for bigram, count in self.top_bigrams[:5]:
            print(f"      • '{bigram}': {count} times")

    def rating_correlation(self):
        """Rating Correlation: Words in 1-star vs 5-star reviews"""
        print("\n3. Rating Correlation Analysis...")

        # 1-star reviews
        one_star = self.df[self.df['rating'] == 1]['processed_text']
        one_star_words = []
        for text in one_star:
            one_star_words.extend(text.split())
        self.one_star_common = Counter(one_star_words).most_common(30)

        # 5-star reviews
        five_star = self.df[self.df['rating'] == 5]['processed_text']
        five_star_words = []
        for text in five_star:
            five_star_words.extend(text.split())
        self.five_star_common = Counter(five_star_words).most_common(30)

        print(f"   ✓ Top words in 1-star reviews: {len(self.one_star_common)}")
        print(f"   ✓ Top words in 5-star reviews: {len(self.five_star_common)}")

    def analyze(self):
        """
        Phase C: Complete Analysis
        - Sentiment Scoring
        - N-Gram Analysis (Bigrams)
        - Rating Correlation
        """
        print("\n" + "="*80)
        print("PHASE C: SENTIMENT & FREQUENCY ANALYSIS")
        print("="*80)

        self.analyze_sentiment()
        self.extract_bigrams()
        self.rating_correlation()

        # Save analyzed data
        self.df.to_csv('output/data/analyzed_reviews.csv', index=False)
        print(f"\n✓ Analysis complete!")
        print(f"✓ Saved: output/data/analyzed_reviews.csv")

    # ========================================================================
    # PHASE D: INSIGHTS & VISUALIZATION
    # ========================================================================

    def create_trend_line(self):
        """Trend Line: Sentiment over time"""
        print("\n1. Creating Trend Line (Sentiment over Time)...")

        # Group by date and sentiment
        self.df['date'] = pd.to_datetime(self.df['date'])
        daily_sentiment = self.df.groupby([pd.Grouper(key='date', freq='D'), 'sentiment']).size().unstack(fill_value=0)

        # Plot
        plt.figure(figsize=(14, 6))
        if 'negative' in daily_sentiment.columns:
            plt.plot(daily_sentiment.index, daily_sentiment['negative'],
                    label='Negative', color='#e74c3c', linewidth=2, marker='o')
        if 'neutral' in daily_sentiment.columns:
            plt.plot(daily_sentiment.index, daily_sentiment['neutral'],
                    label='Neutral', color='#95a5a6', linewidth=2, marker='s')
        if 'positive' in daily_sentiment.columns:
            plt.plot(daily_sentiment.index, daily_sentiment['positive'],
                    label='Positive', color='#27ae60', linewidth=2, marker='^')

        plt.xlabel('Date', fontsize=12, fontweight='bold')
        plt.ylabel('Number of Reviews', fontsize=12, fontweight='bold')
        plt.title('Sentiment Trend Over Time', fontsize=14, fontweight='bold')
        plt.legend()
        plt.grid(True, alpha=0.3)
        plt.xticks(rotation=45)
        plt.tight_layout()
        plt.savefig('output/visualizations/1_sentiment_trend.png', dpi=300)
        plt.close()
        print("   ✓ Saved: 1_sentiment_trend.png")

    def create_word_cloud_pain(self):
        """Word Cloud of Pain: Common words in 1-2 star reviews"""
        print("\n2. Creating Word Cloud (1-2 Star Reviews - Pain Points)...")

        # Get 1-2 star reviews
        negative_reviews = self.df[self.df['rating'] <= 2]['processed_text']
        negative_text = ' '.join(negative_reviews)

        if negative_text:
            # Create word cloud
            wordcloud = WordCloud(
                width=1600, height=800,
                background_color='white',
                colormap='Reds',
                max_words=100
            ).generate(negative_text)

            plt.figure(figsize=(16, 8))
            plt.imshow(wordcloud, interpolation='bilinear')
            plt.axis('off')
            plt.title('Word Cloud of Pain: Common Words in 1-2 Star Reviews',
                     fontsize=16, fontweight='bold', pad=20)
            plt.tight_layout(pad=0)
            plt.savefig('output/visualizations/2_wordcloud_pain.png', dpi=300)
            plt.close()
            print("   ✓ Saved: 2_wordcloud_pain.png")
        else:
            print("   ⚠ No negative reviews found")

    def create_distribution_plot(self):
        """Distribution Plot: Satisfied vs Unsatisfied users"""
        print("\n3. Creating Distribution Plot (Satisfied vs Unsatisfied)...")

        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 6))

        # Rating distribution
        rating_counts = self.df['rating'].value_counts().sort_index()
        colors = ['#e74c3c', '#e67e22', '#f39c12', '#3498db', '#27ae60']
        bars = ax1.bar(rating_counts.index, rating_counts.values,
                      color=colors[:len(rating_counts)], edgecolor='black')

        for bar in bars:
            height = bar.get_height()
            ax1.text(bar.get_x() + bar.get_width()/2., height,
                    f'{int(height)}', ha='center', va='bottom', fontweight='bold')

        ax1.set_xlabel('Star Rating', fontsize=12, fontweight='bold')
        ax1.set_ylabel('Number of Reviews', fontsize=12, fontweight='bold')
        ax1.set_title('Rating Distribution', fontsize=14, fontweight='bold')
        ax1.set_xticks(range(1, 6))
        ax1.grid(True, alpha=0.3, axis='y')

        # Sentiment distribution
        sentiment_counts = self.df['sentiment'].value_counts()
        colors_sent = {'negative': '#e74c3c', 'neutral': '#95a5a6', 'positive': '#27ae60'}
        colors_list = [colors_sent[s] for s in sentiment_counts.index]

        wedges, texts, autotexts = ax2.pie(
            sentiment_counts.values,
            labels=[s.title() for s in sentiment_counts.index],
            colors=colors_list,
            autopct='%1.1f%%',
            startangle=90,
            textprops={'fontsize': 11, 'fontweight': 'bold'}
        )

        ax2.set_title('Sentiment Distribution: Satisfied vs Unsatisfied',
                     fontsize=14, fontweight='bold')

        plt.tight_layout()
        plt.savefig('output/visualizations/3_distribution_plot.png', dpi=300)
        plt.close()
        print("   ✓ Saved: 3_distribution_plot.png")

    def create_bigrams_chart(self):
        """Additional: Top Bigrams visualization"""
        print("\n4. Creating Top Bigrams Chart...")

        if self.top_bigrams:
            bigrams_df = pd.DataFrame(self.top_bigrams[:15], columns=['bigram', 'count'])

            plt.figure(figsize=(12, 8))
            plt.barh(bigrams_df['bigram'], bigrams_df['count'], color='#e74c3c', edgecolor='black')
            plt.xlabel('Frequency', fontsize=12, fontweight='bold')
            plt.ylabel('Bigrams', fontsize=12, fontweight='bold')
            plt.title('Top 15 Bigrams (Two-Word Phrases)', fontsize=14, fontweight='bold')
            plt.gca().invert_yaxis()
            plt.grid(True, alpha=0.3, axis='x')
            plt.tight_layout()
            plt.savefig('output/visualizations/4_top_bigrams.png', dpi=300)
            plt.close()
            print("   ✓ Saved: 4_top_bigrams.png")

    def visualize(self):
        """
        Phase D: Insights & Visualization
        - Trend Line
        - Word Cloud of Pain
        - Distribution Plot
        """
        print("\n" + "="*80)
        print("PHASE D: INSIGHTS & VISUALIZATION")
        print("="*80)

        self.create_trend_line()
        self.create_word_cloud_pain()
        self.create_distribution_plot()
        self.create_bigrams_chart()

        print("\n✓ All visualizations created!")
        print("✓ Location: output/visualizations/")

    # ========================================================================
    # MANAGEMENT SUMMARY
    # ========================================================================

    def generate_summary(self):
        """Generate Management Summary Report"""
        print("\n" + "="*80)
        print("GENERATING MANAGEMENT SUMMARY")
        print("="*80)

        summary_path = f'output/MANAGEMENT_SUMMARY_{datetime.now().strftime("%Y%m%d_%H%M%S")}.txt'

        with open(summary_path, 'w', encoding='utf-8') as f:
            f.write("="*80 + "\n")
            f.write("APP STORE REVIEWS ANALYSIS - MANAGEMENT SUMMARY\n")
            f.write("="*80 + "\n\n")
            f.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"App ID: {self.app_id}\n\n")

            # Overall Statistics
            f.write("OVERALL STATISTICS\n")
            f.write("-" * 80 + "\n")
            f.write(f"Total Reviews Analyzed: {len(self.df):,}\n")
            f.write(f"Average Rating: {self.df['rating'].mean():.2f} / 5.0\n")
            f.write(f"Date Range: {self.df['date'].min()} to {self.df['date'].max()}\n\n")

            # Rating Distribution
            f.write("RATING DISTRIBUTION\n")
            f.write("-" * 80 + "\n")
            for rating in sorted(self.df['rating'].unique(), reverse=True):
                count = len(self.df[self.df['rating'] == rating])
                pct = (count / len(self.df)) * 100
                stars = '★' * int(rating)
                f.write(f"{stars} ({rating}-star): {count:,} reviews ({pct:.1f}%)\n")

            # Sentiment Distribution
            f.write("\nSENTIMENT ANALYSIS\n")
            f.write("-" * 80 + "\n")
            sentiment_counts = self.df['sentiment'].value_counts()
            for sentiment in ['positive', 'neutral', 'negative']:
                if sentiment in sentiment_counts:
                    count = sentiment_counts[sentiment]
                    pct = (count / len(self.df)) * 100
                    f.write(f"{sentiment.title()}: {count:,} reviews ({pct:.1f}%)\n")

            # Top Pain Points (1-star reviews)
            f.write("\nTOP PAIN POINTS (Most Common Words in 1-Star Reviews)\n")
            f.write("-" * 80 + "\n")
            for i, (word, count) in enumerate(self.one_star_common[:15], 1):
                f.write(f"{i:2}. {word:20} - {count:3} mentions\n")

            # Top Praises (5-star reviews)
            f.write("\nTOP PRAISES (Most Common Words in 5-Star Reviews)\n")
            f.write("-" * 80 + "\n")
            for i, (word, count) in enumerate(self.five_star_common[:15], 1):
                f.write(f"{i:2}. {word:20} - {count:3} mentions\n")

            # Common Phrases (Bigrams)
            f.write("\nCOMMON PHRASES (Top Bigrams)\n")
            f.write("-" * 80 + "\n")
            for i, (bigram, count) in enumerate(self.top_bigrams[:15], 1):
                f.write(f"{i:2}. '{bigram:30}' - {count:3} times\n")

            # Actionable Insights
            f.write("\nACTIONABLE INSIGHTS\n")
            f.write("-" * 80 + "\n")

            negative_pct = (sentiment_counts.get('negative', 0) / len(self.df)) * 100
            if negative_pct > 30:
                f.write("⚠ ALERT: High negative sentiment ({:.1f}%) - Immediate action required!\n".format(negative_pct))

            if self.one_star_common:
                top_complaint = self.one_star_common[0][0]
                f.write(f"🔍 PRIMARY COMPLAINT: '{top_complaint}' appears most in 1-star reviews\n")

            if self.df['rating'].mean() < 3.5:
                f.write("📉 CRITICAL: Average rating below 3.5 - Address major issues promptly\n")

            f.write("\n" + "="*80 + "\n")
            f.write("END OF SUMMARY\n")
            f.write("="*80 + "\n")

        print(f"✓ Management Summary saved: {summary_path}")

        # Print to console
        print("\n" + "="*80)
        print("📊 KEY FINDINGS")
        print("="*80)
        print(f"\nTotal Reviews: {len(self.df):,}")
        print(f"Average Rating: {self.df['rating'].mean():.2f} ⭐")

        print(f"\n💭 Sentiment:")
        for sentiment in ['positive', 'neutral', 'negative']:
            if sentiment in sentiment_counts:
                count = sentiment_counts[sentiment]
                pct = (count / len(self.df)) * 100
                print(f"   {sentiment.title()}: {count:,} ({pct:.1f}%)")

        print(f"\n📉 Top 5 Pain Points (1-star reviews):")
        for i, (word, count) in enumerate(self.one_star_common[:5], 1):
            print(f"   {i}. {word} ({count} mentions)")

        print(f"\n✅ Top 5 Praises (5-star reviews):")
        for i, (word, count) in enumerate(self.five_star_common[:5], 1):
            print(f"   {i}. {word} ({count} mentions)")

    # ========================================================================
    # MAIN EXECUTION
    # ========================================================================

    def run_full_analysis(self):
        """Execute complete analysis pipeline"""
        print("\n" + "="*80)
        print("APP STORE REVIEWS ANALYSIS")
        print("Solving: How to identify specific reasons for user frustration")
        print("="*80)

        # Phase A: Data Collection
        if not self.collect_reviews():
            return False

        # Phase B: Text Pre-processing
        self.preprocess_reviews()

        # Phase C: Sentiment & Frequency Analysis
        self.analyze()

        # Phase D: Insights & Visualization
        self.visualize()

        # Generate Summary
        self.generate_summary()

        print("\n" + "="*80)
        print("✅ ANALYSIS COMPLETE!")
        print("="*80)
        print("\n📁 Output Files:")
        print("   • Data: output/data/")
        print("   • Visualizations: output/visualizations/")
        print("   • Summary: output/MANAGEMENT_SUMMARY_*.txt")
        print("\n🎉 SUCCESS!")

        return True


# ============================================================================
# MAIN EXECUTION
# ============================================================================

if __name__ == "__main__":
    print("""
╔══════════════════════════════════════════════════════════════════════╗
║                                                                      ║
║   APP STORE REVIEWS ANALYSIS - PROBLEM STATEMENT SOLUTION          ║
║                                                                      ║
║   Extracts "Actionable Complaints" from app store reviews          ║
║                                                                      ║
╚══════════════════════════════════════════════════════════════════════╝
    """)

    # Configuration
    APP_ID = "com.whatsapp"  # Change this to your app
    MAX_REVIEWS = 50         # Start with 50 for FAST testing (change to 1000 later)

    print(f"\nConfiguration:")
    print(f"  App ID: {APP_ID}")
    print(f"  Max Reviews: {MAX_REVIEWS}")

    proceed = input("\nProceed with analysis? (y/n): ").strip().lower()

    if proceed == 'y':
        # Create analyzer and run
        analyzer = AppReviewAnalyzer(APP_ID, MAX_REVIEWS)
        success = analyzer.run_full_analysis()

        if success:
            print("\n" + "="*80)
            print("✨ Next Steps:")
            print("   1. Open 'output/visualizations/' folder")
            print("   2. Read 'output/MANAGEMENT_SUMMARY_*.txt'")
            print("   3. Review 'output/data/' for detailed data")
            print("="*80)
    else:
        print("\nAnalysis cancelled.")

    input("\nPress Enter to exit...")
