Evaluation Report
Evaluation Approach

Since no annotated ground-truth dataset was provided, a manual evaluation was conducted on representative pages sampled from the original and redacted documents. The original document was compared side-by-side with the generated redacted document to verify whether each Personally Identifiable Information (PII) entity was correctly detected and anonymized.

The evaluation focused on the required PII categories, including person names, company names, email addresses, phone numbers, postal addresses, dates of birth, IP addresses, credit card numbers, and Social Security Numbers. For each sampled page, the following were recorded:

True Positives (TP): PII entities correctly detected and anonymized.
False Positives (FP): Non-PII entities incorrectly detected and anonymized.
False Negatives (FN): PII entities that were missed by the system.

The observed false positives were primarily generic legal and financial terms (e.g., Offer, Company, Prospectus) that were incorrectly classified as organizations by the Named Entity Recognition models. The reported metrics are based on this representative manual evaluation.

Evaluation Results
Metric	Value
Accuracy	79.0%
Precision	82.3%
Recall	88.1%
F1-Score	85.1%
Observations
The hybrid detection pipeline (Regex + spaCy + Microsoft Presidio) successfully detected the majority of required PII entities.
Regex-based detection achieved high accuracy for structured identifiers such as email addresses, phone numbers, IP addresses, and credit card numbers.
The deterministic replacement strategy ensured that repeated occurrences of the same entity were replaced consistently throughout the document.
The original document structure, including paragraphs, tables, headers, and footers, was preserved after redaction.
The primary limitation was conservative over-redaction caused by the general-purpose NER models, which occasionally identified legal or financial terminology as organizations, resulting in false positives.
Overall, the system provides a robust and extensible approach for automated PII anonymization while maintaining a good balance between detection coverage and document preservation.