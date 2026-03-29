# Search Engine from "Scratch"
 
A simple information retrieval system built using only Python's standard library and NLTK for stemming and stopwords. Implements inverted index construction, scoring models, compression algorithm, and standard IR evaluation metrics.

## Requirements
 
```
pip install nltk tqdm
python -m nltk.downloader stopwords
```

## How to Run
 
bsbi/spimi.py, search.py and evaluation.py share the same three flags:
 
| Flag            | Options                      | Default  |
|-----------------|------------------------------|----------|
| `--indexer`     | `bsbi`, `spimi`              | `bsbi`   |
| `--compression` | `standard`, `vbe`, `optpfd`  | `optpfd` |
| `--index`       | (no value,trigger rebuild    | off      |


### Examples

**Build index only:**
```bash
python bsbi.py --compression optpfd
python spimi.py --compression vbe
```
 
**Build index and search:**
```bash
python search.py --index
python search.py --indexer spimi --compression vbe --index
```
 
**Search without rebuilding index:**
```bash
python search.py --indexer bsbi --compression optpfd
```
 
**Evaluate:**
```bash
python evaluation.py --indexer spimi --compression optpfd --index
```
 
> **Note:** `--indexer` and `--compression` must match between index build and search/eval. if indexed  with `--compression vbe`, then search also must with `--compression vbe`.
