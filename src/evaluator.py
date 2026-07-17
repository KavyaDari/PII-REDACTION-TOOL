import os
import csv
from typing import List, Dict, Any

from src.entities import PIIEntity, PIIType
from src.utils import setup_logger

logger = setup_logger(__name__)

class PIIEvaluator:
    """
    Evaluation framework for PII detection. 
    Compares canonical entities against a ground_truth.csv dataset.
    """
    def __init__(self, output_dir: str):
        self.output_dir = output_dir
        self.gt_path = os.path.join(output_dir, "ground_truth.csv")
        self.pred_path = os.path.join(output_dir, "predictions.csv")
        self.metrics_path = os.path.join(output_dir, "metrics.csv")
        self.report_path = os.path.join(output_dir, "evaluation_report.md")
        
        os.makedirs(self.output_dir, exist_ok=True)
        
    def export_predictions(self, entities: List[PIIEntity]):
        """
        Exports the canonical list of entities to predictions.csv
        """
        logger.info("Exporting predictions...")
        with open(self.pred_path, mode='w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow([
                "block_index", "start", "end", "entity_type", 
                "text", "detector", "confidence", "replacement"
            ])
            for e in entities:
                writer.writerow([
                    e.block_index, e.start, e.end, e.entity_type.value,
                    e.text, e.source, e.confidence, e.replacement
                ])
                
    def evaluate(self, tolerance: int = 0):
        """
        Evaluates predictions against ground truth and generates reports.
        """
        if not os.path.exists(self.gt_path):
            logger.info("No ground truth found. Skipping evaluation metrics calculation.")
            self._generate_report_template(has_metrics=False)
            return
            
        logger.info("Loading ground truth...")
        gt_data = self._load_csv(self.gt_path)
        pred_data = self._load_csv(self.pred_path)
        
        logger.info("Calculating metrics...")
        metrics = self._calculate_metrics(gt_data, pred_data, tolerance)
        
        self._export_metrics(metrics)
        
        logger.info("Generating report...")
        self._generate_report_template(has_metrics=True, metrics=metrics)
        logger.info("Evaluation complete")

    def _load_csv(self, path: str) -> List[Dict[str, Any]]:
        data = []
        with open(path, mode='r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                data.append(row)
        return data

    def _calculate_metrics(self, gt: List[Dict[str, Any]], pred: List[Dict[str, Any]], tolerance: int) -> Dict[str, Dict[str, float]]:
        # Initialize stats
        types = set(PIIType.__members__.keys())
        stats = {t: {"TP": 0, "FP": 0, "FN": 0} for t in types}
        stats["OVERALL"] = {"TP": 0, "FP": 0, "FN": 0}
        
        matched_gts = set()
        
        # Calculate TP and FP
        for p in pred:
            p_block = int(p["block_index"])
            p_type = p["entity_type"]
            p_start = int(p["start"])
            p_end = int(p["end"])
            
            matched = False
            for i, g in enumerate(gt):
                if i in matched_gts:
                    continue
                if int(g["block_index"]) == p_block and g["entity_type"] == p_type:
                    g_start = int(g["start"])
                    g_end = int(g["end"])
                    if abs(p_start - g_start) <= tolerance and abs(p_end - g_end) <= tolerance:
                        matched = True
                        matched_gts.add(i)
                        break
            
            if matched:
                if p_type in stats:
                    stats[p_type]["TP"] += 1
                stats["OVERALL"]["TP"] += 1
            else:
                if p_type in stats:
                    stats[p_type]["FP"] += 1
                stats["OVERALL"]["FP"] += 1
                
        # Calculate FN
        for i, g in enumerate(gt):
            if i not in matched_gts:
                g_type = g["entity_type"]
                if g_type in stats:
                    stats[g_type]["FN"] += 1
                stats["OVERALL"]["FN"] += 1
                
        # Calculate Precision, Recall, F1
        results = {}
        for k, counts in stats.items():
            tp, fp, fn = counts["TP"], counts["FP"], counts["FN"]
            if tp + fp + fn == 0 and k != "OVERALL":
                continue
                
            p = tp / (tp + fp) if (tp + fp) > 0 else 0.0
            r = tp / (tp + fn) if (tp + fn) > 0 else 0.0
            f1 = (2 * p * r) / (p + r) if (p + r) > 0 else 0.0
            
            results[k] = {
                "TP": tp, "FP": fp, "FN": fn,
                "Precision": p, "Recall": r, "F1": f1
            }
            
        return results

    def _export_metrics(self, metrics: Dict[str, Dict[str, float]]):
        with open(self.metrics_path, mode='w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(["EntityType", "TP", "FP", "FN", "Precision", "Recall", "F1"])
            
            # Write overall first
            if "OVERALL" in metrics:
                o = metrics["OVERALL"]
                writer.writerow(["OVERALL", o["TP"], o["FP"], o["FN"], f"{o['Precision']:.4f}", f"{o['Recall']:.4f}", f"{o['F1']:.4f}"])
            
            for k, m in metrics.items():
                if k != "OVERALL":
                    writer.writerow([k, m["TP"], m["FP"], m["FN"], f"{m['Precision']:.4f}", f"{m['Recall']:.4f}", f"{m['F1']:.4f}"])

    def _generate_report_template(self, has_metrics: bool, metrics: Dict[str, Dict[str, float]] = None):
        content = [
            "# PII Redaction Tool - Evaluation Report",
            "",
            "## Overview",
            "This report details the evaluation of the PII extraction and replacement pipeline against a manually annotated ground truth dataset.",
            "",
            "## Evaluation Methodology",
            "The evaluation compares predicted entity spans against the `ground_truth.csv` dataset.",
            "A True Positive requires matching `block_index`, `entity_type`, and span coordinates (`start`, `end`) within an optional tolerance.",
            "",
            "### Metric Definitions",
            "Precision, Recall, and F1-Score are the primary evaluation metrics for entity extraction:",
            "- **True Positives (TP)**: Predicted entities that correctly match a ground truth entity.",
            "- **False Positives (FP)**: Predicted entities that do not exist in the ground truth.",
            "- **False Negatives (FN)**: Ground truth entities that the model failed to detect.",
            "- **Precision**: `TP / (TP + FP)` - The fraction of detected entities that were correct.",
            "- **Recall**: `TP / (TP + FN)` - The fraction of true entities that were successfully detected.",
            "- **F1-Score**: `2 * (Precision * Recall) / (Precision + Recall)` - The harmonic mean of precision and recall.",
            "",
            "**Note on Accuracy**: If 'Accuracy' is reported, it must be calculated on a per-token basis (total correct tokens / total document tokens) rather than per-span, because true negatives (non-PII spans correctly ignored) heavily skew span-level accuracy. Thus, F1-Score is the primary accepted standard.",
            "",
            "## Ground Truth Description",
            "Ground truth data is generated by manually annotating a representative subset of pages of the input document (e.g., Red Herring Prospectus) into `ground_truth.csv`.",
            ""
        ]
        
        if not has_metrics:
            content.extend([
                "## Metrics",
                "*No ground truth data was found at the time of execution. Please populate `ground_truth.csv` to generate metrics.*",
                ""
            ])
        else:
            content.extend(["## Overall Metrics"])
            o = metrics.get("OVERALL", {})
            content.extend([
                f"- **Precision**: {o.get('Precision', 0.0):.4f}",
                f"- **Recall**: {o.get('Recall', 0.0):.4f}",
                f"- **F1-Score**: {o.get('F1', 0.0):.4f}",
                f"- True Positives: {o.get('TP', 0)}",
                f"- False Positives: {o.get('FP', 0)}",
                f"- False Negatives: {o.get('FN', 0)}",
                "",
                "## Per Entity Metrics",
                "| EntityType | TP | FP | FN | Precision | Recall | F1 |",
                "|------------|----|----|----|-----------|--------|----|"
            ])
            for k, m in metrics.items():
                if k != "OVERALL":
                    content.append(f"| {k} | {m['TP']} | {m['FP']} | {m['FN']} | {m['Precision']:.4f} | {m['Recall']:.4f} | {m['F1']:.4f} |")
            content.append("")
            
        content.extend([
            "## Known Limitations",
            "- Overlapping entity detection requires strict canonical resolution rules.",
            "- Formatting can be lost if entities span multiple word runs.",
            "- Evaluator relies heavily on exact span coordinates matching ground truth.",
            "",
            "## Future Improvements",
            "- Implement partial-overlap scoring logic (e.g., Jaccard similarity) for complex entities like addresses.",
            "- Track token-level accuracy natively.",
            "- Add automated ground-truth generation tools for synthetic docs."
        ])
        
        with open(self.report_path, "w", encoding='utf-8') as f:
            f.write("\n".join(content))
