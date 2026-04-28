import pandas as pd
from sentence_transformers import SentenceTransformer, InputExample, losses
from torch.utils.data import DataLoader

def train():
    # Load labeled pairs – CSV with columns: name1, name2, label (1 = same company)
    df = pd.read_csv("knowledge_graph/data/training/company_pairs.csv")
    train_examples = []
    for _, row in df.iterrows():
        train_examples.append(InputExample(texts=[row['name1'], row['name2']], label=float(row['label'])))

    model = SentenceTransformer('all-MiniLM-L6-v2')  # good base
    train_dataloader = DataLoader(train_examples, shuffle=True, batch_size=16)
    train_loss = losses.ContrastiveLoss(model)
    model.fit(train_objectives=[(train_dataloader, train_loss)], epochs=5, warmup_steps=100)
    model.save("knowledge_graph/data/models/indian_company_matcher")

if __name__ == "__main__":
    train()

from sentence_transformers import SentenceTransformer, util
import Levenshtein
import re
from knowledge_graph.config import RESOLUTION_MODEL_PATH, MERGE_THRESHOLD

class EntityResolver:
    def __init__(self, model_path=RESOLUTION_MODEL_PATH):
        self.model = SentenceTransformer(model_path)
        # rule-based blocking threshold
        self.token_sim_threshold = 0.8  # token overlap

    def is_same_company(self, name1, attributes1, name2, attributes2):
        """
        Decide whether two companies are the same entity.
        attributes: dict with 'location', 'industry', etc.
        """
        # Step 1: Rule-based blocking (fast rejection)
        if not self._passes_rule_based(name1, name2):
            return False

        # Step 2: Learned similarity
        text1 = f"{name1} {attributes1.get('location', '')} {attributes1.get('industry', '')}"
        text2 = f"{name2} {attributes2.get('location', '')} {attributes2.get('industry', '')}"
        embedding1 = self.model.encode(text1, convert_to_tensor=True)
        embedding2 = self.model.encode(text2, convert_to_tensor=True)
        cosine = util.cos_sim(embedding1, embedding2).item()
        return cosine >= MERGE_THRESHOLD

    def _passes_rule_based(self, name1, name2):
        """Quick checks to avoid unnecessary deep comparisons."""
        # Normalize and compare token overlap
        norm1 = self._tokenize(name1)
        norm2 = self._tokenize(name2)
        if not norm1 or not norm2:
            return False
        intersection = len(norm1 & norm2)
        min_len = min(len(norm1), len(norm2))
        if min_len == 0:
            return False
        # At least 80% word overlap
        if intersection / min_len < self.token_sim_threshold:
            return False
        # Edit distance on the full name (optional)
        lev_ratio = Levenshtein.ratio(name1.lower(), name2.lower())
        if lev_ratio < 0.7:
            return False
        return True

    @staticmethod
    def _tokenize(name):
        # Remove punctuation, split into words, remove common stop words
        name = re.sub(r'[^\w\s]', '', name.lower())
        return set(name.split()) - {'inc', 'corp', 'llc', 'ltd', 'co', 'gmbh', 'limited'}