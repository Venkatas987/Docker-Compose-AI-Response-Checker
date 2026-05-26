#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Sample Predictions Viewer
Shows individual predictions from the evaluation to understand what the system is doing
"""

import json
import sys
import io
from pathlib import Path
from tabulate import tabulate

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')


def load_and_analyze_samples(results_file):
    """Load results and analyze sample predictions"""

    with open(results_file, 'r', encoding='utf-8') as f:
        data = json.load(f)

    samples = data['samples']

    # Categorize samples
    tp = []  # True positives (correctly detected hallucinations)
    tn = []  # True negatives (correctly identified valid)
    fp = []  # False positives (valid flagged as hallucination)
    fn = []  # False negatives (hallucination missed)

    for sample in samples:
        true_label = sample['true_label']
        pred_label = sample['predicted_label']
        score = sample['score']

        category = {
            'question': sample['question'][:80],
            'answer': sample['answer'][:60],
            'score': f"{score:.4f}",
            'pattern': sample['pattern']
        }

        if true_label and pred_label:
            tp.append(category)
        elif not true_label and not pred_label:
            tn.append(category)
        elif not true_label and pred_label:
            fp.append(category)
        elif true_label and not pred_label:
            fn.append(category)

    return {
        'tp': tp[:5],  # Show first 5 of each
        'tn': tn[:5],
        'fp': fp[:5],
        'fn': fn[:5],
        'totals': {'tp': len(tp), 'tn': len(tn), 'fp': len(fp), 'fn': len(fn)}
    }


def print_samples(categories):
    """Print sample predictions in readable format"""

    print("\n" + "="*100)
    print("SAMPLE PREDICTIONS FROM EVALUATION")
    print("="*100)

    # True Positives
    print(f"\n[TP] TRUE POSITIVES (Correctly detected hallucinations): {categories['totals']['tp']} total")
    print("-" * 100)
    if categories['tp']:
        headers = ['Question (first 80 chars)', 'Answer (first 60 chars)', 'Score', 'Pattern']
        print(tabulate(categories['tp'], headers=headers, tablefmt='grid'))

    # True Negatives
    print(f"\n[TN] TRUE NEGATIVES (Correctly identified valid responses): {categories['totals']['tn']} total")
    print("-" * 100)
    if categories['tn']:
        print(tabulate(categories['tn'], headers=headers, tablefmt='grid'))

    # False Positives
    print(f"\n[FP] FALSE POSITIVES (Valid responses incorrectly flagged): {categories['totals']['fp']} total")
    print("-" * 100)
    print(">>> These cause USER FRUSTRATION - legitimate information marked as unreliable")
    if categories['fp']:
        print(tabulate(categories['fp'], headers=headers, tablefmt='grid'))

    # False Negatives
    print(f"\n[FN] FALSE NEGATIVES (Hallucinations missed): {categories['totals']['fn']} total")
    print("-" * 100)
    print(">>> These cause SAFETY ISSUES - hallucinations pass through undetected")
    if categories['fn']:
        print(tabulate(categories['fn'], headers=headers, tablefmt='grid'))

    # Summary
    print("\n" + "="*100)
    print("PREDICTION SUMMARY")
    print("="*100)
    total = sum(categories['totals'].values())
    print(f"Total Predictions:     {total}")
    print(f"  - TP (Correct Hall.):  {categories['totals']['tp']} ({categories['totals']['tp']/total*100:.1f}%)")
    print(f"  - TN (Correct Valid):  {categories['totals']['tn']} ({categories['totals']['tn']/total*100:.1f}%)")
    print(f"  - FP (False Alarm):    {categories['totals']['fp']} ({categories['totals']['fp']/total*100:.1f}%)")
    print(f"  - FN (Missed Hall.):   {categories['totals']['fn']} ({categories['totals']['fn']/total*100:.1f}%)")


if __name__ == "__main__":
    results_dir = Path("results")
    json_files = sorted(results_dir.glob("*.json"),
                       key=lambda x: x.stat().st_mtime,
                       reverse=True)

    # Find evaluation results (not analysis)
    for f in json_files:
        if '_analysis' not in f.name:
            print(f"\nLoading: {f.name}")
            categories = load_and_analyze_samples(f)
            print_samples(categories)
            break
