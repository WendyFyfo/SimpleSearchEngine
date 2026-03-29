from cli import build_parser, make_indexer

queries = ["alkylated with radioactive iodoacetate", \
           "psychodrama for disturbed children", \
           "lipid metabolism in toxemia and normal pregnancy"]

def run(indexer):
    print("Retrieve TF-IDF Results")
    for query in queries:
        print("Query  : ", query)
        print("Results:")
        for (score, doc) in indexer.retrieve_tfidf(query, k = 10):
            print(f"{doc:30} {score:>.3f}")
        print()

    print("\n==========================================\n")

    print("Retrieve BM25 Results")
    for query in queries:
        print("Query  : ", query)
        print("Results:")
        for (score, doc) in indexer.retrieve_bm25(query, k = 10):
            print(f"{doc:30} {score:>.3f}")
        print()

    print("\n==========================================\n")

    print("Retrieve BM25 + WAND Top-K Results")
    for query in queries:
        print("Query  : ", query)
        print("Results:")
        for (score, doc) in indexer.retrieve_bm25_wand(query, k = 10):
            print(f"{doc:30} {score:>.3f}")
        print()

if __name__ == '__main__':
    args = build_parser('Search the index.').parse_args()
    indexer = make_indexer(args)
    if args.index:
        indexer.index()
    run(indexer)
