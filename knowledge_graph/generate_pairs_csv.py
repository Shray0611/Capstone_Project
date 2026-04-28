import json
import csv
import gzip
import os

def generate_company_pairs_csv(input_path, output_path):
    """
    Convert JSON pairs file to CSV format for training.
    Handles both .json and .json.gz files.
    """
    print(f"[INFO] Reading from: {input_path}")
    
    # Determine if file is gzipped
    is_gzipped = input_path.endswith('.gz')
    
    with open(output_path, "w", newline="", encoding="utf-8") as out:
        writer = csv.writer(out)
        writer.writerow(["name1", "name2", "label"])
        
        count = 0
        positive_count = 0
        negative_count = 0
        
        # Open file based on compression
        if is_gzipped:
            file_handle = gzip.open(input_path, "rt", encoding="utf-8")
        else:
            file_handle = open(input_path, "r", encoding="utf-8")
        
        try:
            for line in file_handle:
                line = line.strip()
                if not line:
                    continue
                    
                try:
                    pair = json.loads(line)
                    judgement = pair.get("judgement")
                    
                    if judgement in ("positive", "negative"):
                        # Extract names from the nested structure
                        # Try caption first, then first name in properties.name array
                        left_entity = pair.get("left", {})
                        right_entity = pair.get("right", {})
                        
                        # Get name from caption or properties.name
                        name1 = left_entity.get("caption")
                        if not name1:
                            names = left_entity.get("properties", {}).get("name", [])
                            name1 = names[0] if names else None
                        
                        name2 = right_entity.get("caption")
                        if not name2:
                            names = right_entity.get("properties", {}).get("name", [])
                            name2 = names[0] if names else None
                        
                        # Skip if we couldn't extract names
                        if not name1 or not name2:
                            continue
                        
                        label = 1 if judgement == "positive" else 0
                        
                        writer.writerow([name1, name2, label])
                        count += 1
                        
                        if label == 1:
                            positive_count += 1
                        else:
                            negative_count += 1
                        
                        if count % 1000 == 0:
                            print(f"[Progress] Processed {count} pairs...")
                            
                except json.JSONDecodeError as e:
                    print(f"[WARNING] Skipping invalid JSON line: {e}")
                    continue
                    
        finally:
            file_handle.close()
    
    print(f"\n[SUCCESS] Generated {output_path}")
    print(f"[Stats] Total pairs: {count}")
    print(f"[Stats] Positive (same company): {positive_count}")
    print(f"[Stats] Negative (different): {negative_count}")

if __name__ == "__main__":
    # Try to find the input file
    sample_dir = r"C:\Users\thaku\Neo4j\Sample"
    
    # Check for different possible filenames
    possible_files = [
        "pairs.json",
        "pairs.json.gz",
        "pairs-20251209.json.gz"
    ]
    
    input_file = None
    for filename in possible_files:
        full_path = os.path.join(sample_dir, filename)
        if os.path.exists(full_path):
            input_file = full_path
            break
    
    if not input_file:
        print(f"[ERROR] Could not find pairs file in {sample_dir}")
        print(f"[ERROR] Looked for: {possible_files}")
        exit(1)
    
    output_file = "knowledge_graph/company_pairs.csv"
    generate_company_pairs_csv(input_file, output_file)
