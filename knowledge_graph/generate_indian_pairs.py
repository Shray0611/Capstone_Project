"""
Build Indian company entity-resolution training pairs from df.csv
Input:  Sample/df.csv (Indian company names from stock exchange)
Output: knowledge_graph/company_pairs.csv (name1, name2, label)
"""
import csv
import random
import re
import pandas as pd

# ---------- Configuration ----------
INPUT_FILE = "Sample/df.csv"
OUTPUT_FILE = "knowledge_graph/company_pairs.csv"
NUM_POSITIVE = 60000  # target number of positive pairs
NUM_NEGATIVE = 60000  # target number of negative pairs


def load_names(path):
    """Load company names from CSV."""
    df = pd.read_csv(path)
    names = df['SECURITY NAME'].dropna().unique().tolist()
    return [name.strip() for name in names if name.strip()]


def normalise(name):
    """Strip legal suffixes and extra spaces."""
    suffixes = r'\b(Private|Limited|Pvt|Ltd|LLP|Corporation|Corp|Inc|Incorporated|'
    suffixes += r'Company|Co|GmbH|OPC|Associates|Enterprises|Ventures|Holdings|'
    suffixes += r'Solutions|Technologies|Services|International|India|Group)\b\.?'
    name = re.sub(suffixes, '', name, flags=re.IGNORECASE)
    return ' '.join(name.split())


def generate_positive(name):
    """Create realistic variations of a single Indian company name."""
    base = normalise(name)
    variations = set()
    
    # Suffix variations (very common in Indian company data)
    for suffix in ["Private Limited", "Pvt Ltd", "Pvt. Ltd.", "Limited", "Ltd",
                   "LLP", "OPC Private Limited", "(India) Private Limited"]:
        variations.add(f"{base} {suffix}")
    
    variations.add(base)  # no suffix at all
    variations.add(f"The {base}")  # "The" prefix
    variations.add(base.upper())  # full uppercase
    variations.add(base.lower())  # full lowercase
    variations.add(base.title())  # title case
    
    # Abbreviate common Indian business words
    abbr = {
        "Private": "Pvt", "Limited": "Ltd", "Corporation": "Corp",
        "Technologies": "Tech", "Solutions": "Solns", "Enterprises": "Ent",
        "Associates": "Assoc", "International": "Intl", "Holdings": "Hldgs",
        "Manufacturing": "Mfg", "Services": "Svcs", "Developers": "Devs",
        "Laboratories": "Labs", "Systems": "Sys", "Communications": "Comm",
        "Pharmaceuticals": "Pharma", "Infrastructure": "Infra",
        "Engineering": "Engg", "Consultants": "Cons", "Trading": "Trdg",
    }
    
    for full, short in abbr.items():
        if full.lower() in base.lower():
            variations.add(re.sub(full, short, base, flags=re.IGNORECASE))
    
    # Remove duplicates and empty strings
    clean = list({v for v in variations if v and v.strip()})
    return clean


def main():
    names = load_names(INPUT_FILE)
    print(f"[INFO] Loaded {len(names)} unique Indian company names from {INPUT_FILE}")
    
    random.shuffle(names)
    pairs = []
    
    # ---- Positive pairs ----
    print(f"[INFO] Generating positive pairs...")
    pos_count = 0
    idx = 0
    
    while pos_count < NUM_POSITIVE and idx < len(names) * 10:
        name = names[idx % len(names)]
        vars_ = generate_positive(name)
        
        if len(vars_) >= 2:
            for i in range(len(vars_)):
                for j in range(i + 1, len(vars_)):
                    pairs.append([vars_[i], vars_[j], 1])
                    pos_count += 1
                    if pos_count % 10000 == 0:
                        print(f"[Progress] Positive pairs: {pos_count}")
                    if pos_count >= NUM_POSITIVE:
                        break
                if pos_count >= NUM_POSITIVE:
                    break
        idx += 1
    
    print(f"[SUCCESS] Generated {pos_count} positive pairs.")
    
    # ---- Negative pairs (different random companies) ----
    print(f"[INFO] Generating negative pairs...")
    neg_count = 0
    
    while neg_count < NUM_NEGATIVE:
        a, b = random.sample(names, 2)
        
        # Mix of original names and variations
        if random.random() > 0.5:
            vars_a = generate_positive(a)
            vars_b = generate_positive(b)
            if vars_a and vars_b:
                pairs.append([random.choice(vars_a), random.choice(vars_b), 0])
            else:
                pairs.append([a, b, 0])
        else:
            pairs.append([a, b, 0])
        
        neg_count += 1
        if neg_count % 10000 == 0:
            print(f"[Progress] Negative pairs: {neg_count}")
    
    print(f"[SUCCESS] Generated {neg_count} negative pairs.")
    
    # Shuffle all pairs
    random.shuffle(pairs)
    
    # Write to CSV
    with open(OUTPUT_FILE, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["name1", "name2", "label"])
        writer.writerows(pairs)
    
    print(f"\n[SUCCESS] Saved {len(pairs)} pairs to {OUTPUT_FILE}")
    print(f"[Stats] Positive: {pos_count}, Negative: {neg_count}")
    print(f"[Stats] Balance: {pos_count / len(pairs):.2%} positive")


if __name__ == "__main__":
    main()
