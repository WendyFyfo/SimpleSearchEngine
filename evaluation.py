import re
import math
from bsbi import BSBIIndex
from compression import VBEPostings, OptPForDeltaPostings

######## >>>>> sebuah IR metric: RBP p = 0.8

def rbp(ranking, p = 0.8):
  """ menghitung search effectiveness metric score dengan 
      Rank Biased Precision (RBP)

      Parameters
      ----------
      ranking: List[int]
         vektor biner seperti [1, 0, 1, 1, 1, 0]
         gold standard relevansi dari dokumen di rank 1, 2, 3, dst.
         Contoh: [1, 0, 1, 1, 1, 0] berarti dokumen di rank-1 relevan,
                 di rank-2 tidak relevan, di rank-3,4,5 relevan, dan
                 di rank-6 tidak relevan
        
      Returns
      -------
      Float
        score RBP
  """
  score = 0.
  for i in range(1, len(ranking)):
    pos = i - 1
    score += ranking[pos] * (p ** (i - 1))
  return (1 - p) * score


######## >>>>> IR metric: DCG

def dcg(ranking):
    """ 
    compute Discounted Cumulative Gain (DCG)

    Parameters
    ----------
    ranking: List[int]
        binary relevance vector, where 1 = relevant, 0 = not relevant

    Returns
    -------
    Float
    DCG score
    """
    score = 0.
    for i in range(1, len(ranking) + 1):
        pos = i - 1
        score += ranking[pos] / math.log2(i + 1)
    return score


######## >>>>> IR metric: NDCG

def ndcg(ranking):
    """ 
    compute Normalized Discounted Cumulative Gain (NDCG)

    Parameters
    ----------
    ranking: List[int]
        binary relevance vector

    Returns
    -------
    Float
    NDCG score
    """
    actual = dcg(ranking)

    ideal_ranking = sorted(ranking, reverse=True)
    ideal = dcg(ideal_ranking)

    if ideal == 0:
        return 0.
    return actual / ideal


######## >>>>> IR metric: AP

def ap(ranking):
    """ 
    compute Average Precision (AP)

    Parameters
    ----------
    ranking: List[int]
        binary relevance vector

    Returns
    -------
    Float
    AP score
    """
    score = 0.
    num_relevant = 0

    for i in range(1, len(ranking) + 1):
        pos = i - 1
        if ranking[pos] == 1:
            num_relevant += 1
        score += num_relevant / i

    if num_relevant == 0:
        return 0.
    return score / num_relevant


######## >>>>> memuat qrels

def load_qrels(qrel_file = "qrels.txt", max_q_id = 30, max_doc_id = 1033):
  """ memuat query relevance judgment (qrels) 
      dalam format dictionary of dictionary
      qrels[query id][document id]

      dimana, misal, qrels["Q3"][12] = 1 artinya Doc 12
      relevan dengan Q3; dan qrels["Q3"][10] = 0 artinya
      Doc 10 tidak relevan dengan Q3.

  """
  qrels = {"Q" + str(i) : {i:0 for i in range(1, max_doc_id + 1)} \
                 for i in range(1, max_q_id + 1)}
  with open(qrel_file) as file:
    for line in file:
      parts = line.strip().split()
      qid = parts[0]
      did = int(parts[1])
      qrels[qid][did] = 1
  return qrels


######## >>>>> EVALUASI !

def eval(qrels, indexer, query_file = "queries.txt", k = 1000):
    """ 
        Evaluate TF-IDF, BM25, and BM25+WAND across all queries.
        Computes mean RBP, DCG, NDCG, and AP for each method.
    """
    with open(query_file) as file:
        # store metrics per method
        tfidf_scores = {'rbp': [], 'dcg': [], 'ndcg': [], 'ap': []}
        bm25_scores  = {'rbp': [], 'dcg': [], 'ndcg': [], 'ap': []}
        wand_scores  = {'rbp': [], 'dcg': [], 'ndcg': [], 'ap': []}

        for qline in file:
            parts = qline.strip().split()
            qid = parts[0]
            query = " ".join(parts[1:])

            def build_ranking(results):
                ranking = []
                for (_, doc) in results:
                    match = re.search(r'(\d+)\.txt$', doc)
                    if not match:
                        continue
                    did = int(match.group(1))
                    ranking.append(qrels[qid][did])
                return ranking

            # TF-IDF
            tfidf_res = indexer.retrieve_tfidf(query, k=k)
            ranking = build_ranking(tfidf_res)
            tfidf_scores['rbp'].append(rbp(ranking))
            tfidf_scores['dcg'].append(dcg(ranking))
            tfidf_scores['ndcg'].append(ndcg(ranking))
            tfidf_scores['ap'].append(ap(ranking))

            # BM25 
            bm25_res = indexer.retrieve_bm25(query, k=k)
            ranking = build_ranking(bm25_res)
            bm25_scores['rbp'].append(rbp(ranking))
            bm25_scores['dcg'].append(dcg(ranking))
            bm25_scores['ndcg'].append(ndcg(ranking))
            bm25_scores['ap'].append(ap(ranking))

            # BM25 + WAND 
            wand_res = indexer.retrieve_bm25_wand(query, k=k)
            ranking = build_ranking(wand_res)
            wand_scores['rbp'].append(rbp(ranking))
            wand_scores['dcg'].append(dcg(ranking))
            wand_scores['ndcg'].append(ndcg(ranking))
            wand_scores['ap'].append(ap(ranking))

    def print_scores(name, scores):
        print(f"\n{name}")
        print("RBP  =", sum(scores['rbp'])  / len(scores['rbp']))
        print("DCG  =", sum(scores['dcg'])  / len(scores['dcg']))
        print("NDCG =", sum(scores['ndcg']) / len(scores['ndcg']))
        print("AP   =", sum(scores['ap'])   / len(scores['ap']))

    print("\n===== EVALUATION RESULTS =====")
    print_scores("TF-IDF", tfidf_scores)
    print_scores("BM25", bm25_scores)
    print_scores("BM25 + WAND", wand_scores)


if __name__ == '__main__':
  from cli import build_parser, make_indexer

  args = build_parser('Evaluate the index.').parse_args()
  indexer = make_indexer(args)
  if args.index:
    indexer.index()

  qrels = load_qrels()

  assert qrels["Q1"][166] == 1, "qrels salah"
  assert qrels["Q1"][300] == 0, "qrels salah"
  print("Assertion success")

  eval(qrels, indexer)
