# Data Directory Structure

This directory contains all training data and trained models for the entity resolution system.

## Structure

```
data/
├── README.md                          # This file
├── training/
│   └── company_pairs.csv             # Training data (name1, name2, label)
├── models/
│   └── indian_company_matcher/       # Trained Siamese network model
│       ├── config.json
│       ├── model.safetensors
│       ├── tokenizer.json
│       └── ...
└── evaluation/
    ├── metrics.json                  # Model performance metrics
    └── test_results.csv              # Test set predictions
```

## Files

- `training/company_pairs.csv`: Training pairs with columns [name1, name2, label]
  - label=1: Same company (positive pair)
  - label=0: Different companies (negative pair)

- `models/indian_company_matcher/`: Trained SentenceTransformer model for Indian company entity resolution

- `evaluation/metrics.json`: Training and evaluation metrics (accuracy, precision, recall, F1)
