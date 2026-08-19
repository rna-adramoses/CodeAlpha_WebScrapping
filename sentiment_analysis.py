import csv
import os
import re
from collections import Counter

POSITIVE_WORDS = {
    "amazing", "excellent", "great", "love", "happy", "fantastic", "good", "perfect",
    "awesome", "pleasant", "smooth", "reliable", "satisfied", "excited", "trust", "strong",
    "impressed", "useful", "easy", "fast", "quality", "beautiful", "delighted", "successful"
}

NEGATIVE_WORDS = {
    "bad", "terrible", "hate", "angry", "poor", "slow", "broken", "worst", "cheap", "weak",
    "frustrated", "disappointed", "hard", "confusing", "issue", "issues", "problem", "wrong", "annoying",
    "unhappy", "sad", "late", "damaged", "dangerous", "difficult", "worse", "negative"
}

EMOTION_LEXICON = {
    "joy": {"love", "happy", "amazing", "delighted", "excited", "great", "fantastic", "pleasant"},
    "anger": {"angry", "annoying", "frustrated", "hate", "bad", "worst"},
    "fear": {"dangerous", "scared", "afraid", "risk", "unsafe", "worried"},
    "sadness": {"sad", "disappointed", "unhappy", "poor", "broken"},
    "surprise": {"wow", "unexpected", "shock", "amazing", "surprised"},
    "trust": {"reliable", "trust", "secure", "strong", "quality"},
}

NEGATIONS = {"not", "never", "no", "none", "hardly", "barely", "isnt", "isn't", "dont", "don't", "wasnt", "wasn't"}
DISMISSALS = {"nothing", "nowhere", "nobody"}


def clean_text(text):
    text = text.lower()
    text = text.replace("&", " and ")
    return re.sub(r"[^a-z0-9\s']+", " ", text)


def tokenize(text):
    return re.findall(r"[a-z0-9']+", clean_text(text))


def detect_emotions(tokens):
    found = set()
    for token in tokens:
        for emotion, words in EMOTION_LEXICON.items():
            if token in words:
                found.add(emotion)
    return sorted(found) if found else ["neutral"]


def score_sentiment(text):
    tokens = tokenize(text)
    score = 0
    adjusted_tokens = []

    for i, token in enumerate(tokens):
        previous_tokens = tokens[max(0, i - 5):i]
        if token in POSITIVE_WORDS and any(word in DISMISSALS for word in previous_tokens):
            continue

        if token in POSITIVE_WORDS and any(word in NEGATIONS for word in previous_tokens):
            score -= 1
            adjusted_tokens.append(f"negated:{token}")
            continue
        if token in NEGATIVE_WORDS and any(word in NEGATIONS for word in previous_tokens):
            score += 1
            adjusted_tokens.append(f"negated:{token}")
            continue

        if token in POSITIVE_WORDS:
            score += 1
            adjusted_tokens.append(token)
        elif token in NEGATIVE_WORDS:
            score -= 1
            adjusted_tokens.append(token)

    if score > 0.2:
        label = "positive"
    elif score < -0.2:
        label = "negative"
    else:
        label = "neutral"

    return score, label, detect_emotions(adjusted_tokens), tokens


def load_sample_reviews():
    return [
        {"text": "I absolutely loved this product. It is amazing, fast, and easy to use.", "source": "Amazon"},
        {"text": "The service was terrible and the app was slow, which made me frustrated.", "source": "Social Media"},
        {"text": "The new feature is good and reliable, although a few bugs remain.", "source": "News"},
        {"text": "This was a disappointing experience. The quality was poor and support was bad.", "source": "Amazon"},
        {"text": "I am happy with the purchase and the product feels trustworthy and strong.", "source": "Social Media"},
        {"text": "I had a neutral reaction. It worked fine, but nothing stood out as amazing.", "source": "News"},
        {"text": "The platform is easy to navigate and very useful for daily work.", "source": "Amazon"},
        {"text": "We are worried about the delay and the poor communication from the team.", "source": "News"},
    ]


def load_reviews(csv_path):
    with open(csv_path, "r", encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)
        rows = []
        for row in reader:
            if "text" not in row:
                raise ValueError("CSV must contain a 'text' column.")
            rows.append({
                "text": row.get("text", ""),
                "source": row.get("source", "unknown"),
            })
    return rows


def save_results(rows, output_path):
    fieldnames = ["text", "source", "sentiment", "score", "emotions"]
    with open(output_path, "w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def summarize(results):
    sentiments = Counter(item["sentiment"] for item in results)
    emotions = Counter()
    for item in results:
        for emotion in item["emotions"].split(", "):
            if emotion and emotion != "neutral":
                emotions[emotion.strip()] += 1
    return sentiments, emotions


def summarize_by_source(results):
    summaries = {}
    for item in results:
        source = item["source"]
        summary = summaries.setdefault(
            source,
            {"total": 0, "positive": 0, "neutral": 0, "negative": 0, "emotions": Counter()},
        )
        summary["total"] += 1
        summary[item["sentiment"]] += 1
        for emotion in item["emotions"].split(", "):
            if emotion != "neutral":
                summary["emotions"][emotion] += 1
    return summaries


def generate_insights(source_summaries):
    insights = []
    for source, summary in sorted(source_summaries.items()):
        dominant = max(
            ("positive", "neutral", "negative"),
            key=lambda label: summary[label],
        )
        top_emotion = summary["emotions"].most_common(1)
        emotion_text = top_emotion[0][0] if top_emotion else "no strong emotion"
        insights.append(
            f"{source}: {dominant} sentiment ({summary[dominant]}/{summary['total']}); "
            f"main emotional signal: {emotion_text}."
        )
        if summary["negative"] > summary["positive"]:
            insights.append(
                f"Action for {source}: prioritize support, reliability, and issue resolution "
                "before increasing promotion."
            )
        elif summary["positive"] > 0:
            insights.append(
                f"Opportunity for {source}: use positive feedback in marketing and investigate "
                "which product strengths should be developed further."
            )

    return insights


def save_source_summary(source_summaries, output_path):
    with open(output_path, "w", encoding="utf-8", newline="") as file:
        fieldnames = ["source", "total", "positive", "neutral", "negative", "dominant_sentiment", "top_emotion"]
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        for source, summary in sorted(source_summaries.items()):
            dominant = max(("positive", "neutral", "negative"), key=lambda label: summary[label])
            top_emotion = summary["emotions"].most_common(1)
            writer.writerow({
                "source": source,
                "total": summary["total"],
                "positive": summary["positive"],
                "neutral": summary["neutral"],
                "negative": summary["negative"],
                "dominant_sentiment": dominant,
                "top_emotion": top_emotion[0][0] if top_emotion else "neutral",
            })


def main():
    input_path = "reviews_sample.csv"
    output_path = "sentiment_results.csv"

    if os.path.exists(input_path):
        records = load_reviews(input_path)
        print(f"Loaded {len(records)} reviews from {input_path}.")
    else:
        records = load_sample_reviews()
        print("Input CSV not found. Using built-in sample reviews instead.")

    analyzed = []
    for item in records:
        score, label, emotions, tokens = score_sentiment(item["text"])
        analyzed.append({
            "text": item["text"],
            "source": item.get("source", "unknown"),
            "sentiment": label,
            "score": round(score, 2),
            "emotions": ", ".join(emotions),
            "tokens": tokens,
        })

    sentiment_counts, emotion_counts = summarize(analyzed)
    source_summaries = summarize_by_source(analyzed)
    save_results(
        [
            {
                "text": row["text"],
                "source": row["source"],
                "sentiment": row["sentiment"],
                "score": row["score"],
                "emotions": row["emotions"],
            }
            for row in analyzed
        ],
        output_path,
    )
    source_summary_path = "source_summary.csv"
    save_source_summary(source_summaries, source_summary_path)

    print("\nSentiment Summary")
    print("-" * 30)
    for label, count in sorted(sentiment_counts.items()):
        print(f"{label.title()}: {count}")

    print("\nDetected emotions")
    print("-" * 30)
    if emotion_counts:
        for emotion, count in sorted(emotion_counts.items()):
            print(f"{emotion.title()}: {count}")
    else:
        print("No strong emotional signals found.")

    print("\nSource trends and actionable insights")
    print("-" * 40)
    for source, summary in sorted(source_summaries.items()):
        print(
            f"{source}: {summary['positive']} positive, {summary['neutral']} neutral, "
            f"{summary['negative']} negative"
        )
    for insight in generate_insights(source_summaries):
        print(f"- {insight}")

    print(f"\nResults saved to: {os.path.abspath(output_path)}")
    print(f"Source summary saved to: {os.path.abspath(source_summary_path)}")


if __name__ == "__main__":
    main()
