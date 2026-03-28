from bsbi import BSBIIndex
from compression import OptPForDeltaPostings, VBEPostings

# sebelumnya sudah dilakukan indexing
# BSBIIndex hanya sebagai abstraksi untuk index tersebut
BSBI_instance = BSBIIndex(data_dir = 'collection', \
                          postings_encoding = OptPForDeltaPostings, \
                          output_dir = 'index')

queries = ["alkylated with radioactive iodoacetate", \
           "psychodrama for disturbed children", \
           "lipid metabolism in toxemia and normal pregnancy"]

print("Retrieve TF-IDF Results")
for query in queries:
    print("Query  : ", query)
    print("Results:")
    for (score, doc) in BSBI_instance.retrieve_tfidf(query, k = 10):
        print(f"{doc:30} {score:>.3f}")
    print()

print("\n==========================================\n")

print("Retrieve BM25 Results")
for query in queries:
    print("Query  : ", query)
    print("Results:")
    for (score, doc) in BSBI_instance.retrieve_bm25(query, k = 10):
        print(f"{doc:30} {score:>.3f}")
    print()

print("\n==========================================\n")

print("Retrieve BM25 + WAND Top-K Results")
for query in queries:
    print("Query  : ", query)
    print("Results:")
    for (score, doc) in BSBI_instance.retrieve_bm25_wand(query, k = 10):
        print(f"{doc:30} {score:>.3f}")
    print()
