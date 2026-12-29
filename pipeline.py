#!/usr/bin/env python3
"""
Day 5: Enquiry-to-Summary Pipeline
Uses Python's standard library only (no API key or external package required).
Run from the project folder: python pipeline.py
"""
from pathlib import Path
import csv
import re
from collections import Counter
from datetime import datetime

ROOT = Path(__file__).resolve().parent
INPUT = ROOT / "input" / "sample_enquiries_messy.csv"
OUTPUT = ROOT / "output"
CLEANED = OUTPUT / "cleaned_enquiries.csv"
SUMMARY = OUTPUT / "daily_summary.txt"
REVIEW = OUTPUT / "human_review.csv"

def clean_text(value):
    """Trim leading/trailing spaces and collapse repeated internal whitespace."""
    return re.sub(r"\s+", " ", (value or "").strip())

def categorize(message):
    text = clean_text(message).lower()
    if any(word in text for word in ["complaint", "ignored", "upset", "terrible", "disappointed"]):
        return "Complaint"
    if any(word in text for word in ["payment", "paid", "transfer", "account details", "cancel my application", "application"]):
        return "Admission & Payment"
    if any(word in text for word in ["fee", "discount", "expensive", "cost"]):
        return "Fees"
    if any(word in text for word in ["log in", "login", "portal", "website", "error", "password"]):
        return "Technical Support"
    if any(word in text for word in ["course", "classes", "batch", "duration", "schedule", "beginner", "available"]):
        return "Course Information"
    if any(word in text for word in ["certificate"]):
        return "Certificate"
    return "General / Unclear"

def classify_urgency(message, category):
    text = clean_text(message).lower()
    if category == "Complaint" or any(word in text for word in [
        "not showing", "no confirmation", "cancel my application", "cannot log in",
        "keeps giving me an error", "has not arrived"
    ]):
        return "High"
    return "Normal"

def needs_human_review(message, category):
    text = clean_text(message).lower()
    # Review any unclear message, complaint, or request needing a verified record/policy.
    if category in {"Complaint", "General / Unclear", "Admission & Payment", "Fees", "Technical Support", "Certificate"}:
        return "YES"
    if any(word in text for word in ["online classes", "weekend batch", "available this month", "schedule", "requirements", "discount"]):
        return "YES"
    return "NO"

def main():
    OUTPUT.mkdir(exist_ok=True)
    with INPUT.open(newline="", encoding="utf-8-sig") as f:
        source = list(csv.DictReader(f))
    if len(source) < 15:
        raise ValueError(f"At least 15 sample enquiries are required; found {len(source)}.")

    cleaned = []
    for row in source:
        message = clean_text(row["message"])
        category = categorize(message)
        urgency = classify_urgency(message, category)
        review = needs_human_review(message, category)
        cleaned.append({
            "enquiry_id": clean_text(row["enquiry_id"]),
            "student_name": clean_text(row["student_name"]).title(),
            "email": clean_text(row["email"]).lower(),
            "message": message,
            "received_at": clean_text(row["received_at"]),
            "category": category,
            "urgency": urgency,
            "human_review": review,
        })

    # Preserve source order in the clean file so each enquiry_id can be traced.
    fields = list(cleaned[0].keys())
    with CLEANED.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(cleaned)

    # Urgent items first, then stable chronological/input order.
    urgent = [r for r in cleaned if r["urgency"] == "High"]
    other = [r for r in cleaned if r["urgency"] != "High"]
    counts = Counter(r["category"] for r in cleaned)
    review_items = [r for r in cleaned if r["human_review"] == "YES"]

    lines = [
        "ILM ACADEMY — DAILY ENQUIRY SUMMARY",
        f"Generated from: {INPUT.relative_to(ROOT)}",
        f"Total enquiries: {len(cleaned)}",
        "",
        "COUNTS BY CATEGORY",
    ]
    for category in sorted(counts):
        lines.append(f"- {category}: {counts[category]}")
    lines += ["", f"URGENT ITEMS — {len(urgent)} (listed first)"]
    if urgent:
        for r in urgent:
            lines.append(f"- [{r['enquiry_id']}] {r['student_name']} | {r['category']} | {r['message']}")
    else:
        lines.append("- None")
    lines += ["", f"HUMAN REVIEW REQUIRED — {len(review_items)}"]
    if review_items:
        for r in review_items:
            lines.append(f"- [{r['enquiry_id']}] {r['student_name']} | {r['category']} | {r['message']}")
    else:
        lines.append("- None")
    lines += ["", "NOTE: This script classifies sample text using transparent keyword rules.",
              "Human staff must verify records, policies, fees and reply drafts.",
              "No replies are generated or sent automatically."]
    SUMMARY.write_text("\n".join(lines) + "\n", encoding="utf-8")

    with REVIEW.open("w", newline="", encoding="utf-8-sig") as f:
        review_fields = ["enquiry_id", "student_name", "email", "category", "urgency", "message"]
        writer = csv.DictWriter(f, fieldnames=review_fields)
        writer.writeheader()
        writer.writerows([{k:r[k] for k in review_fields} for r in review_items])

    print(f"Processed {len(cleaned)} enquiries.")
    print(f"Cleaned data: {CLEANED}")
    print(f"Daily summary: {SUMMARY}")
    print(f"Human review list: {REVIEW}")

if __name__ == "__main__":
    main()
