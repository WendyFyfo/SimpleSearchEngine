import os
import pickle
import contextlib
import heapq
import math
import re

from index import InvertedIndexReader, InvertedIndexWriter
from util import IdMap, sorted_merge_posts_and_tfs
from compression import StandardPostings, VBEPostings, OptPForDeltaPostings
from tqdm import tqdm

from nltk.stem import PorterStemmer
from nltk.corpus import stopwords

class BSBIIndex:
    """
    Attributes
    ----------
    term_id_map(IdMap): Untuk mapping terms ke termIDs
    doc_id_map(IdMap): Untuk mapping relative paths dari dokumen (misal,
                    /collection/0/gamma.txt) to docIDs
    data_dir(str): Path ke data
    output_dir(str): Path ke output index files
    postings_encoding: Lihat di compression.py, kandidatnya adalah StandardPostings,
                    VBEPostings, dsb.
    index_name(str): Nama dari file yang berisi inverted index
    """

    def __init__(self, data_dir, output_dir, postings_encoding,
                 index_name="main_index"):
        self.term_id_map = IdMap()
        self.doc_id_map = IdMap()
        self.data_dir = data_dir
        self.output_dir = output_dir
        self.index_name = index_name
        self.postings_encoding = postings_encoding

        # Untuk menyimpan nama-nama file dari semua intermediate inverted index        
        self.intermediate_indices = []

        # pre-processing tools
        self._stemmer   = PorterStemmer()
        self._stopwords = set(stopwords.words('english'))

    def save(self):
        """Menyimpan doc_id_map and term_id_map ke output directory via pickle"""
        with open(os.path.join(self.output_dir, 'terms.dict'), 'wb') as f:
            pickle.dump(self.term_id_map, f)
        with open(os.path.join(self.output_dir, 'docs.dict'), 'wb') as f:
            pickle.dump(self.doc_id_map, f)

    def load(self):
        """Memuat doc_id_map and term_id_map dari output directory"""
        with open(os.path.join(self.output_dir, 'terms.dict'), 'rb') as f:
            self.term_id_map = pickle.load(f)
        with open(os.path.join(self.output_dir, 'docs.dict'), 'rb') as f:
            self.doc_id_map = pickle.load(f)

    def _preprocess(self, text):
        """
        Tokenize, lowercase, remove non-alphabetic tokens, remove stop words,
        and apply Porter stemming to a raw text string.

        Parameters
    `    ----------
        text : str
            Raw document or query text.

        Returns
        -------
        List[str]
            List of stemmed, filtered tokens.
        """
        # Tokenize: keep only alphabetic sequences; discard numbers/punctuation
        tokens = re.findall(r'[a-zA-Z]+', text.lower())
        return [
            self._stemmer.stem(tok)
            for tok in tokens
            if tok not in self._stopwords
        ]

    def parse_block(self, block_dir_relative):
        """
        Lakukan parsing terhadap text file sehingga menjadi sequence of
        <termID, docID> pairs.

        Parameters
        ----------
        block_dir_relative : str
            Relative Path ke directory yang mengandung text files untuk sebuah block.

            CATAT bahwa satu folder di collection dianggap merepresentasikan satu block.
            Konsep block di soal tugas ini berbeda dengan konsep block yang terkait
            dengan operating systems.

        Returns
        -------
        List[Tuple[Int, Int]]
            Returns all the td_pairs extracted from the block
            Mengembalikan semua pasangan <termID, docID> dari sebuah block (dalam hal
            ini sebuah sub-direktori di dalam folder collection)

        Harus menggunakan self.term_id_map dan self.doc_id_map untuk mendapatkan
        termIDs dan docIDs. Dua variable ini harus 'persist' untuk semua pemanggilan
        parse_block(...).
        """        
        block_dir = os.path.join(self.data_dir, block_dir_relative)
        td_pairs  = []

        for filename in next(os.walk(block_dir))[2]:
            docpath = os.path.join(block_dir, filename)
            doc_id  = self.doc_id_map[docpath]

            with open(docpath, 'r', encoding='utf-8',
                      errors='surrogateescape') as f:
                tokens = self._preprocess(f.read())

            for token in tokens:
                term_id = self.term_id_map[token]
                td_pairs.append((term_id, doc_id))

        return td_pairs

    def invert_write(self, td_pairs, index):
        """
        Melakukan inversion td_pairs (list of <termID, docID> pairs) dan
        menyimpan mereka ke index. Disini diterapkan konsep BSBI dimana 
        hanya di-mantain satu dictionary besar untuk keseluruhan block.
        Namun dalam teknik penyimpanannya digunakan srategi dari SPIMI
        yaitu penggunaan struktur data hashtable (dalam Python bisa
        berupa Dictionary)

        ASUMSI: td_pairs CUKUP di memori

        Di Tugas Pemrograman 1, kita hanya menambahkan term dan
        juga list of sorted Doc IDs. Sekarang di Tugas Pemrograman 2,
        kita juga perlu tambahkan list of TF.

        Parameters
        ----------
        td_pairs: List[Tuple[Int, Int]]
            List of termID-docID pairs
        index: InvertedIndexWriter
            Inverted index pada disk (file) yang terkait dengan suatu "block"
        """        
        term_dict = {}   # termID -> set of docIDs
        term_tf   = {}   # termID -> {docID: count}

        for term_id, doc_id in td_pairs:
            if term_id not in term_dict:
                term_dict[term_id] = set()
                term_tf[term_id]   = {}
            term_dict[term_id].add(doc_id)
            term_tf[term_id][doc_id] = term_tf[term_id].get(doc_id, 0) + 1

        for term_id in sorted(term_dict.keys()):
            sorted_doc_ids = sorted(term_dict[term_id])
            assoc_tf       = [term_tf[term_id][d] for d in sorted_doc_ids]
            index.append(term_id, sorted_doc_ids, assoc_tf)

    def merge(self, indices, merged_index):
        """
        Lakukan merging ke semua intermediate inverted indices menjadi
        sebuah single index.

        Ini adalah bagian yang melakukan EXTERNAL MERGE SORT

        Gunakan fungsi orted_merge_posts_and_tfs(..) di modul util

        Parameters
        ----------
        indices: List[InvertedIndexReader]
            A list of intermediate InvertedIndexReader objects, masing-masing
            merepresentasikan sebuah intermediate inveted index yang iterable
            di sebuah block.

        merged_index: InvertedIndexWriter
            Instance InvertedIndexWriter object yang merupakan hasil merging dari
            semua intermediate InvertedIndexWriter objects.
        """
        # kode berikut mengasumsikan minimal ada 1 term
        merged_iter = heapq.merge(*indices, key=lambda x: x[0])
        curr, postings, tf_list = next(merged_iter) # first item

        for t, postings_, tf_list_ in merged_iter: # from the second item
            if t == curr:
                merged = {}
                for d, tf in zip(postings, tf_list):
                    merged[d] = merged.get(d, 0) + tf

                for d, tf in zip(postings_, tf_list_):
                    merged[d] = merged.get(d, 0) + tf

                postings = sorted(merged.keys())
                tf_list  = [merged[d] for d in postings]
            else:
                merged_index.append(curr, postings, tf_list)
                curr, postings, tf_list = t, postings_, tf_list_
        
        merged_index.append(curr, postings, tf_list)

    def retrieve_tfidf(self, query, k = 10):
        """
        Melakukan Ranked Retrieval dengan skema TaaT (Term-at-a-Time).
        Method akan mengembalikan top-K retrieval results.

        w(t, D) = (1 + log tf(t, D))       jika tf(t, D) > 0
                = 0                        jika sebaliknya

        w(t, Q) = IDF = log (N / df(t))

        Score = untuk setiap term di query, akumulasikan w(t, Q) * w(t, D).
                (tidak perlu dinormalisasi dengan panjang dokumen)

        catatan: 
            1. informasi DF(t) ada di dictionary postings_dict pada merged index
            2. informasi TF(t, D) ada di tf_li
            3. informasi N bisa didapat dari doc_length pada merged index, len(doc_length)

        Parameters
        ----------
        query: str
            Query tokens yang dipisahkan oleh spasi

            contoh: Query "universitas indonesia depok" artinya ada
            tiga terms: universitas, indonesia, dan depok

        Result
        ------
        List[(int, str)]
            List of tuple: elemen pertama adalah score similarity, dan yang
            kedua adalah nama dokumen.
            Daftar Top-K dokumen terurut mengecil BERDASARKAN SKOR.

        JANGAN LEMPAR ERROR/EXCEPTION untuk terms yang TIDAK ADA di collection.

        """
        if len(self.term_id_map) == 0 or len(self.doc_id_map) == 0:
            self.load()

        terms = [self.term_id_map[t] for t in self._preprocess(query)]
        with InvertedIndexReader(self.index_name, self.postings_encoding, directory=self.output_dir) as merged_index:

            scores = {}
            for term in terms:
                if term in merged_index.postings_dict:
                    df = merged_index.postings_dict[term][1]
                    N = len(merged_index.doc_length)
                    postings, tf_list = merged_index.get_postings_list(term)
                    for i in range(len(postings)):
                        doc_id, tf = postings[i], tf_list[i]
                        if doc_id not in scores:
                            scores[doc_id] = 0
                        if tf > 0:
                            scores[doc_id] += math.log(N / df) * (1 + math.log(tf))

            # Top-K
            docs = [(score, self.doc_id_map[doc_id]) for (doc_id, score) in scores.items()]
            return sorted(docs, key = lambda x: x[0], reverse = True)[:k]

    def retrieve_bm25(self, query, k=10, k1=1.5, b=0.75):
        """
        Perform ranked retrieval using the BM25 scoring model with
        Term-at-a-Time (TaaT) accumulation.

        BM25 scoring formula:
            score(Q, D) = sum over query terms of:
                IDF(t) * [tf(t,D) * (k1 + 1)] / [tf(t,D) + k1*(1-b + b*|D|/avgdl)]

            where:
                IDF(t)  = log(N / df(t))
                |D|     = document length (number of tokens after pre-processing)
                avgdl   = average document length across the collection
                k1      = term frequency saturation parameter (default 1.5)
                b       = length normalisation parameter (default 0.75)

        doc_length values are pre-computed at indexing time and stored in
        the index metadata, so no re-scanning of documents is needed here.

        The query undergoes the same pre-processing pipeline (tokenization,
        stop-word removal, Porter stemming) as the documents.

        Parameters
        ----------
        query : str
            Raw query string (space-separated tokens).
        k : int
            Number of top-ranked documents to return.
        k1 : float
            BM25 saturation parameter. Controls how quickly TF saturates.
            Typical range: 1.2 – 2.0.
        b : float
            BM25 length normalisation parameter. b=0 disables length
            normalisation; b=1 applies full normalisation. Default 0.75.

        Returns
        -------
        List[Tuple[float, str]]
            Top-k list of (score, document_path) sorted by score descending.
            Terms not found in the collection are silently skipped.
        """
        if len(self.term_id_map) == 0 or len(self.doc_id_map) == 0:
            self.load()

        query_tokens = self._preprocess(query)

        with InvertedIndexReader(self.index_name, self.postings_encoding,
                                 directory=self.output_dir) as merged_index:
            N         = len(merged_index.doc_length)
            total_len = sum(merged_index.doc_length.values())
            avgdl     = total_len / N if N > 0 else 1.0
            scores    = {}

            for token in query_tokens:
                term_id = self.term_id_map[token]
                if term_id not in merged_index.postings_dict:
                    continue

                df              = merged_index.postings_dict[term_id][1]
                idf             = math.log(N / df)
                postings, tf_list = merged_index.get_postings_list(term_id)

                for doc_id, tf in zip(postings, tf_list):
                    dl          = merged_index.doc_length.get(doc_id, avgdl)
                    norm        = k1 * ((1 - b) + b * dl / avgdl)
                    tf_score    = (tf * (k1 + 1)) / (tf + norm)
                    scores[doc_id] = scores.get(doc_id, 0.0) + idf * tf_score

            docs = [(score, self.doc_id_map[doc_id])
                    for doc_id, score in scores.items()]
            return sorted(docs, key=lambda x: x[0], reverse=True)[:k]

    def retrieve_bm25_wand(self, query, k=10, k1=1.5, b=0.75):
        """
        Perform BM25 Top-K retrieval using the WAND (Weak AND) algorithm.
 
        Instead of scoring every candidate document, WAND uses a per-term
        upper bound UB(t) = IDF(t) * (k1+1) to skip documents that cannot
        enter the top-K. Only documents whose accumulated UB exceeds the
        current k-th score threshold are fully scored.
 
        Parameters
        ----------
        query : str
            Raw query string.
        k : int
            Number of top documents to return.
        k1 : float
            TF saturation parameter (default 1.5).
        b : float
            Length normalisation parameter (default 0.75).
 
        Result
        ------
        List[Tuple[float, str]]
            Top-k (score, doc_path) sorted by score descending.
            Produces identical results to retrieve_bm25 but skips
            documents that cannot reach the threshold.
        """
        if len(self.term_id_map) == 0 or len(self.doc_id_map) == 0:
            self.load()
 
        query_tokens = self._preprocess(query)
 
        with InvertedIndexReader(self.index_name, self.postings_encoding,
                                 directory=self.output_dir) as merged_index:
 
            N     = len(merged_index.doc_length)
            avgdl = sum(merged_index.doc_length.values()) / N if N > 0 else 1.0
 
            term_data = []
            for token in set(query_tokens):
                term_id = self.term_id_map[token]
                if term_id not in merged_index.postings_dict:
                    continue
                df = merged_index.postings_dict[term_id][1]
                idf = math.log(N / df)
                postings, tfs = merged_index.get_postings_list(term_id)
                term_data.append({
                    'postings': postings,
                    'tfs':      tfs,
                    'ptr':      0,
                    'ub':       idf * (k1 + 1),
                    'idf':      idf,
                })
 
            if not term_data:
                return []
 
            heap      = []
            threshold = 0.0
 
            def cur(td):
                return td['postings'][td['ptr']] if td['ptr'] < len(td['postings']) else float('inf')
 
            def advance_to(td, target):
                while td['ptr'] < len(td['postings']) and td['postings'][td['ptr']] < target:
                    td['ptr'] += 1
 
            while True:
                term_data.sort(key=cur)
 
                if cur(term_data[0]) == float('inf'):
                    break
 
                # find first position where cumulative UB >= threshold
                acc, pivot_idx = 0.0, None
                for i, td in enumerate(term_data):
                    if cur(td) == float('inf'):
                        break
                    acc += td['ub']
                    if acc >= threshold + 1e-10 or len(heap) < k:
                        pivot_idx = i
                        break
 
                if pivot_idx is None:
                    break
 
                pivot_doc = cur(term_data[pivot_idx])
 
                if all(cur(term_data[i]) == pivot_doc for i in range(pivot_idx + 1)):
                    score = 0.0
                    for td in term_data:
                        if cur(td) != pivot_doc:
                            continue
                        tf   = td['tfs'][td['ptr']]
                        dl   = merged_index.doc_length.get(pivot_doc, avgdl)
                        norm = k1 * ((1 - b) + b * dl / avgdl)
                        score += td['idf'] * (tf * (k1 + 1)) / (tf + norm)
                        td['ptr'] += 1
 
                    if len(heap) < k:
                        heapq.heappush(heap, (score, pivot_doc))
                        if len(heap) == k:
                            threshold = heap[0][0]
                    elif score > heap[0][0]:
                        heapq.heapreplace(heap, (score, pivot_doc))
                        threshold = heap[0][0]
                else:
                    for i in range(pivot_idx):
                        advance_to(term_data[i], pivot_doc)
 
            results = [(score, self.doc_id_map[doc_id]) for score, doc_id in heap]
            return sorted(results, key=lambda x: x[0], reverse=True)

    def index(self):
        """
        Base indexing code
        BAGIAN UTAMA untuk melakukan Indexing dengan skema BSBI (blocked-sort
        based indexing)

        Method ini scan terhadap semua data di collection, memanggil parse_block
        untuk parsing dokumen dan memanggil invert_write yang melakukan inversion
        di setiap block dan menyimpannya ke index yang baru.
        """
        # loop untuk setiap sub-directory di dalam folder collection (setiap block)
        for block_dir_relative in tqdm(sorted(next(os.walk(self.data_dir))[1])):
            td_pairs  = self.parse_block(block_dir_relative)
            index_id  = 'intermediate_index_' + block_dir_relative
            self.intermediate_indices.append(index_id)

            with InvertedIndexWriter(index_id, self.postings_encoding,
                                     directory=self.output_dir) as index:
                self.invert_write(td_pairs, index)
                td_pairs = None

        self.save()

        with InvertedIndexWriter(self.index_name, self.postings_encoding,
                                 directory=self.output_dir) as merged_index:
            with contextlib.ExitStack() as stack:
                indices = [
                    stack.enter_context(
                        InvertedIndexReader(index_id, self.postings_encoding,
                                            directory=self.output_dir)
                    )
                    for index_id in self.intermediate_indices
                ]
                self.merge(indices, merged_index)


if __name__ == "__main__":

    BSBI_instance = BSBIIndex(data_dir = 'collection',
                              #postings_encoding = VBEPostings,
                              postings_encoding = OptPForDeltaPostings,
                              output_dir = 'index')
    BSBI_instance.index()  # start indexing!
