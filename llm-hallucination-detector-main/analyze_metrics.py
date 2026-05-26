#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Comprehensive Metrics Analysis for RUC-Detect Hallucination Detector
Calculates real evaluation metrics from actual implementation results
"""

import json
import os
import sys
import io
from collections import defaultdict
from pathlib import Path
import numpy as np
from sklearn.metrics import (
    confusion_matrix, accuracy_score, precision_score, recall_score,
    f1_score, roc_auc_score, roc_curve, auc, precision_recall_curve
)

# Fix encoding for Windows
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')


def load_results(filepath):
    """Load evaluation results from JSON file"""
    with open(filepath, 'r', encoding='utf-8') as f:
        return json.load(f)


def calculate_extended_metrics(results_data, samples):
    """Calculate extended metrics including component analysis"""

    metrics = results_data['metrics']
    samples_list = results_data['samples']

    # Extract predictions and true labels
    y_true = [s['true_label'] for s in samples_list]
    y_pred = [s['predicted_label'] for s in samples_list]
    y_scores = [s['score'] for s in samples_list]

    # Convert to binary (1=hallucinated, 0=not)
    y_true_binary = [1 if y else 0 for y in y_true]
    y_pred_binary = [1 if y else 0 for y in y_pred]

    # Component analysis
    retrieval_sims = []
    nli_scores_list = []
    selfcheck_scores = []

    for sample in samples_list:
        # Parse components if available in explanation or pattern
        if 'explanation' in sample:
            # Components might be in nested structure
            pass

    # Calculate confusion matrix elements
    tn = sum(1 for t, p in zip(y_true_binary, y_pred_binary) if t == 0 and p == 0)
    fp = sum(1 for t, p in zip(y_true_binary, y_pred_binary) if t == 0 and p == 1)
    fn = sum(1 for t, p in zip(y_true_binary, y_pred_binary) if t == 1 and p == 0)
    tp = sum(1 for t, p in zip(y_true_binary, y_pred_binary) if t == 1 and p == 1)

    # Sensitivity, Specificity
    sensitivity = tp / (tp + fn) if (tp + fn) > 0 else 0
    specificity = tn / (tn + fp) if (tn + fp) > 0 else 0

    # False positive rate, False negative rate
    fpr = fp / (fp + tn) if (fp + tn) > 0 else 0
    fnr = fn / (fn + tp) if (fn + tp) > 0 else 0

    # Matthews Correlation Coefficient
    mcc_denom = (tp + fp) * (tp + fn) * (tn + fp) * (tn + fn)
    mcc = 0.0
    if mcc_denom > 0:
        mcc = (tp * tn - fp * fn) / np.sqrt(mcc_denom)

    # Pattern analysis
    pattern_counts = defaultdict(int)
    pattern_accuracy = defaultdict(lambda: {'correct': 0, 'total': 0})

    for sample in samples_list:
        pattern = sample.get('pattern', 'None')
        pattern_counts[pattern] += 1

        if sample['true_label'] == sample['predicted_label']:
            pattern_accuracy[pattern]['correct'] += 1
        pattern_accuracy[pattern]['total'] += 1

    # Score statistics
    scores_hallucinated = [s['score'] for s in samples_list if s['true_label']]
    scores_non_hallucinated = [s['score'] for s in samples_list if not s['true_label']]

    score_stats = {
        'hallucinated': {
            'mean': np.mean(scores_hallucinated) if scores_hallucinated else 0,
            'std': np.std(scores_hallucinated) if scores_hallucinated else 0,
            'min': np.min(scores_hallucinated) if scores_hallucinated else 0,
            'max': np.max(scores_hallucinated) if scores_hallucinated else 0,
        },
        'non_hallucinated': {
            'mean': np.mean(scores_non_hallucinated) if scores_non_hallucinated else 0,
            'std': np.std(scores_non_hallucinated) if scores_non_hallucinated else 0,
            'min': np.min(scores_non_hallucinated) if scores_non_hallucinated else 0,
            'max': np.max(scores_non_hallucinated) if scores_non_hallucinated else 0,
        }
    }

    # Calculate PR-AUC if possible
    pr_auc = 0.0
    if len(set(y_true_binary)) > 1:
        precision_vals, recall_vals, _ = precision_recall_curve(y_true_binary, y_scores)
        pr_auc = auc(recall_vals, precision_vals)

    # Positive/Negative rates
    pos_rate = sum(y_true_binary) / len(y_true_binary) if y_true_binary else 0
    pred_pos_rate = sum(y_pred_binary) / len(y_pred_binary) if y_pred_binary else 0

    return {
        'basic_metrics': {
            'accuracy': metrics.get('accuracy', 0),
            'precision': metrics.get('precision', 0),
            'recall': metrics.get('recall', 0),
            'f1_score': metrics.get('f1_score', 0),
            'roc_auc': metrics.get('roc_auc', 0),
            'pr_auc': float(pr_auc),
        },
        'extended_metrics': {
            'sensitivity': float(sensitivity),
            'specificity': float(specificity),
            'false_positive_rate': float(fpr),
            'false_negative_rate': float(fnr),
            'matthews_correlation_coefficient': float(mcc),
        },
        'confusion_matrix': {
            'true_negatives': int(tn),
            'false_positives': int(fp),
            'false_negatives': int(fn),
            'true_positives': int(tp),
        },
        'score_statistics': score_stats,
        'pattern_analysis': {
            'distribution': dict(pattern_counts),
            'accuracy_by_pattern': {
                k: float(v['correct'] / v['total']) if v['total'] > 0 else 0
                for k, v in pattern_accuracy.items()
            }
        },
        'dataset_stats': {
            'total_samples': len(samples_list),
            'hallucination_rate': float(pos_rate),
            'predicted_hallucination_rate': float(pred_pos_rate),
            'hallucinated_samples': sum(y_true_binary),
            'non_hallucinated_samples': len(y_true_binary) - sum(y_true_binary),
        },
        'threshold_analysis': {
            'current_threshold': 0.52,
            'optimal_threshold': metrics.get('best_threshold', 0.52),
            'optimal_f1': metrics.get('best_f1', 0),
        }
    }


def print_comprehensive_report(extended_metrics, dataset_name):
    """Print detailed evaluation report"""

    print("\n" + "="*80)
    print(f"RUC-DETECT COMPREHENSIVE EVALUATION REPORT - {dataset_name.upper()}")
    print("="*80)

    # Basic Metrics
    print("\n[BASIC METRICS] (Threshold-Dependent)")
    print("-" * 80)
    bm = extended_metrics['basic_metrics']
    print(f"  Accuracy:                    {bm['accuracy']:.4f} (correct predictions / total)")
    print(f"  Precision:                   {bm['precision']:.4f} (TP / (TP+FP))")
    print(f"  Recall (Sensitivity):        {bm['recall']:.4f} (TP / (TP+FN))")
    print(f"  F1-Score:                    {bm['f1_score']:.4f} (harmonic mean of P and R)")
    print(f"  ROC-AUC:                     {bm['roc_auc']:.4f} (threshold-independent)")
    print(f"  PR-AUC:                      {bm['pr_auc']:.4f} (precision-recall curve)")

    # Extended Metrics
    print("\n[EXTENDED] EXTENDED METRICS")
    print("-" * 80)
    em = extended_metrics['extended_metrics']
    print(f"  Sensitivity (True Positive Rate):    {em['sensitivity']:.4f}")
    print(f"  Specificity (True Negative Rate):    {em['specificity']:.4f}")
    print(f"  False Positive Rate:                 {em['false_positive_rate']:.4f}")
    print(f"  False Negative Rate:                 {em['false_negative_rate']:.4f}")
    print(f"  Matthews Correlation Coefficient:   {em['matthews_correlation_coefficient']:.4f}")

    # Confusion Matrix
    print("\n[CONFUSION] CONFUSION MATRIX")
    print("-" * 80)
    cm = extended_metrics['confusion_matrix']
    print(f"                  Predicted Negative    Predicted Positive")
    print(f"  Actual Negative  {cm['true_negatives']:<20} {cm['false_positives']:<20}")
    print(f"  Actual Positive  {cm['false_negatives']:<20} {cm['true_positives']:<20}")
    print(f"\n  TN={cm['true_negatives']}, FP={cm['false_positives']}, FN={cm['false_negatives']}, TP={cm['true_positives']}")

    # Score Statistics
    print("\n[DISTRIBUTION] SCORE DISTRIBUTION STATISTICS")
    print("-" * 80)
    ss = extended_metrics['score_statistics']
    print("  Hallucinated Responses:")
    print(f"    Mean:     {ss['hallucinated']['mean']:.4f}")
    print(f"    Std Dev:  {ss['hallucinated']['std']:.4f}")
    print(f"    Min:      {ss['hallucinated']['min']:.4f}")
    print(f"    Max:      {ss['hallucinated']['max']:.4f}")
    print("\n  Non-Hallucinated Responses:")
    print(f"    Mean:     {ss['non_hallucinated']['mean']:.4f}")
    print(f"    Std Dev:  {ss['non_hallucinated']['std']:.4f}")
    print(f"    Min:      {ss['non_hallucinated']['min']:.4f}")
    print(f"    Max:      {ss['non_hallucinated']['max']:.4f}")

    # Class Balance
    print("\n[BALANCE] CLASS DISTRIBUTION")
    print("-" * 80)
    ds = extended_metrics['dataset_stats']
    print(f"  Total Samples:                    {ds['total_samples']}")
    print(f"  Hallucinated Samples:             {ds['hallucinated_samples']} ({ds['hallucination_rate']*100:.1f}%)")
    print(f"  Non-Hallucinated Samples:         {ds['non_hallucinated_samples']} ({(1-ds['hallucination_rate'])*100:.1f}%)")
    print(f"  Predicted Hallucination Rate:     {ds['predicted_hallucination_rate']*100:.1f}%")

    # Pattern Analysis
    print("\n[PATTERNS] HALLUCINATION TYPE DISTRIBUTION (Pattern Analysis)")
    print("-" * 80)
    pat = extended_metrics['pattern_analysis']
    print("  Pattern Distribution:")
    for pattern, count in pat['distribution'].items():
        pct = (count / ds['total_samples']) * 100 if ds['total_samples'] > 0 else 0
        acc = pat['accuracy_by_pattern'].get(pattern, 0)
        print(f"    {pattern:<20} {count:>4} samples ({pct:>5.1f}%) - Accuracy: {acc:.4f}")

    # Threshold Analysis
    print("\n[THRESHOLD]  THRESHOLD OPTIMIZATION")
    print("-" * 80)
    ta = extended_metrics['threshold_analysis']
    print(f"  Current Threshold:          {ta['current_threshold']:.2f}")
    print(f"  Optimal Threshold:          {ta['optimal_threshold']:.2f}")
    print(f"  F1-Score at Optimal:        {ta['optimal_f1']:.4f}")

    print("\n" + "="*80 + "\n")


def main():
    results_dir = Path("results")

    if not results_dir.exists():
        print("[ERROR] Results directory not found. Run evaluate.py first.")
        return

    # Find the most recent evaluation results
    json_files = sorted(results_dir.glob("*.json"), key=lambda x: x.stat().st_mtime, reverse=True)

    if not json_files:
        print("[ERROR] No evaluation results found.")
        return

    latest_file = json_files[0]
    print(f"\n[INFO] Loading results from: {latest_file}")

    results_data = load_results(latest_file)
    extended_metrics = calculate_extended_metrics(results_data, results_data['samples'])

    # Extract dataset name from filename
    dataset_name = latest_file.stem.replace("_eval_", "").split("_")[0]

    # Print comprehensive report
    print_comprehensive_report(extended_metrics, dataset_name)

    # Save extended metrics
    output_file = latest_file.parent / f"{latest_file.stem}_analysis.json"
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(extended_metrics, f, indent=2)

    print(f"[SUCCESS] Analysis saved to: {output_file}")

    return extended_metrics


if __name__ == "__main__":
    main()
