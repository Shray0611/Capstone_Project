"""
train_resolution.py
Train a Siamese Sentence-Transformer model for Indian company name resolution.
Input: data/training/company_pairs.csv (name1, name2, label)
Output: data/models/indian_company_matcher/
"""

import csv
import os
import sys
import json
from datetime import datetime
from sentence_transformers import SentenceTransformer, InputExample, losses
from sentence_transformers.evaluation import EmbeddingSimilarityEvaluator
from torch.utils.data import DataLoader

# ----------------------- Configuration -----------------------
CSV_PATH = "knowledge_graph/data/training/company_pairs.csv"
MODEL_OUTPUT = "knowledge_graph/data/models/indian_company_matcher"
EVAL_OUTPUT = "knowledge_graph/data/evaluation"
BASE_MODEL = "all-MiniLM-L6-v2"
BATCH_SIZE = 16
EPOCHS = 5
WARMUP_STEPS = 100
EVAL_SPLIT = 0.1  # Use 10% of data for evaluation
# -------------------------------------------------------------

def load_training_data(csv_path, eval_split=0.1):
    """Read CSV and return train and eval InputExample objects."""
    examples = []
    if not os.path.exists(csv_path):
        print(f"[ERROR] CSV file not found: {csv_path}")
        sys.exit(1)

    with open(csv_path, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            name1 = row['name1'].strip()
            name2 = row['name2'].strip()
            label = float(row['label'])  # 1.0 = same company, 0.0 = different
            examples.append(InputExample(texts=[name1, name2], label=label))

    # Split into train and eval
    import random
    random.shuffle(examples)
    split_idx = int(len(examples) * (1 - eval_split))
    train_examples = examples[:split_idx]
    eval_examples = examples[split_idx:]

    print(f"[Data] Loaded {len(examples)} total pairs")
    print(f"[Data] Training: {len(train_examples)}, Evaluation: {len(eval_examples)}")
    return train_examples, eval_examples

def main():
    print("=" * 70)
    print("Training Indian Company Entity Resolution Model")
    print("=" * 70)
    
    # Create output directories
    os.makedirs(MODEL_OUTPUT, exist_ok=True)
    os.makedirs(EVAL_OUTPUT, exist_ok=True)
    
    # 1. Load data
    train_examples, eval_examples = load_training_data(CSV_PATH, EVAL_SPLIT)

    # 2. Load base model
    print(f"\n[Model] Loading base model: {BASE_MODEL}")
    model = SentenceTransformer(BASE_MODEL)

    # 3. Create evaluator
    eval_sentences1 = [ex.texts[0] for ex in eval_examples]
    eval_sentences2 = [ex.texts[1] for ex in eval_examples]
    eval_scores = [ex.label for ex in eval_examples]
    evaluator = EmbeddingSimilarityEvaluator(eval_sentences1, eval_sentences2, eval_scores)

    # 4. Create DataLoader and loss
    train_dataloader = DataLoader(train_examples, shuffle=True, batch_size=BATCH_SIZE)
    train_loss = losses.ContrastiveLoss(model)

    # 5. Train
    print(f"\n[Training] Starting training for {EPOCHS} epochs...")
    print(f"[Training] Batch size: {BATCH_SIZE}, Warmup steps: {WARMUP_STEPS}")
    
    model.fit(
        train_objectives=[(train_dataloader, train_loss)],
        epochs=EPOCHS,
        warmup_steps=WARMUP_STEPS,
        evaluator=evaluator,
        evaluation_steps=1000,
        output_path=MODEL_OUTPUT,
        show_progress_bar=True,
        save_best_model=True
    )

    # 6. Save final model
    print(f"\n[Saving] Saving model to {MODEL_OUTPUT}")
    model.save(MODEL_OUTPUT)

    # 7. Save training metadata
    metadata = {
        "model_name": "indian_company_matcher",
        "base_model": BASE_MODEL,
        "training_date": datetime.now().isoformat(),
        "training_samples": len(train_examples),
        "evaluation_samples": len(eval_examples),
        "epochs": EPOCHS,
        "batch_size": BATCH_SIZE,
        "warmup_steps": WARMUP_STEPS,
        "loss_function": "ContrastiveLoss"
    }
    
    metadata_path = os.path.join(EVAL_OUTPUT, "training_metadata.json")
    with open(metadata_path, 'w', encoding='utf-8') as f:
        json.dump(metadata, f, indent=2)
    print(f"[Metadata] Saved training metadata to {metadata_path}")

    # 8. Quick sanity check with Indian company examples
    print("\n" + "=" * 70)
    print("Testing the trained model on Indian company examples")
    print("=" * 70)
    
    test_cases = [
        ("Tata Consultancy Services Limited", "TCS Ltd", "Should be similar"),
        ("Infosys Technologies Limited", "Infosys Ltd", "Should be similar"),
        ("Reliance Industries Limited", "Wipro Limited", "Should be different"),
        ("HDFC Bank Limited", "HDFC Bank Ltd", "Should be similar"),
        ("Bharti Airtel Limited", "Vodafone Idea Limited", "Should be different"),
    ]
    
    from sentence_transformers import util
    
    for name1, name2, expected in test_cases:
        emb1 = model.encode(name1, convert_to_tensor=True)
        emb2 = model.encode(name2, convert_to_tensor=True)
        similarity = util.cos_sim(emb1, emb2).item()
        print(f"\n  '{name1}'")
        print(f"  vs '{name2}'")
        print(f"  Similarity: {similarity:.4f} ({expected})")
    
    print("\n" + "=" * 70)
    print(f"Training complete! Model saved to: {MODEL_OUTPUT}")
    print("=" * 70)

if __name__ == "__main__":
    main()