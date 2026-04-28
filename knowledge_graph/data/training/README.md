# Training Data

## company_pairs.csv

This file contains 120,000 labeled pairs of Indian company names for training the entity resolution model.

### Format
- Columns: `name1`, `name2`, `label`
- `label = 1`: Same company (positive pair)
- `label = 0`: Different companies (negative pair)

### Statistics
- Total pairs: 120,000
- Positive pairs: 60,000 (50%)
- Negative pairs: 60,000 (50%)
- Source: Indian stock exchange company names (NSE/BSE)

### Examples
```
name1,name2,label
"Tata Consultancy Services Limited","TCS Ltd",1
"Infosys Technologies Limited","Wipro Limited",0
"HDFC Bank Limited","HDFC Bank Ltd",1
```

### Generation
Generated using `generate_indian_pairs.py` from `Sample/df.csv` dataset containing 4,631 unique Indian company names.
