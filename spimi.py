import os
import sys
import contextlib

from tqdm import tqdm

from index import InvertedIndexReader, InvertedIndexWriter
from compression import OptPForDeltaPostings
from bsbi import BSBIIndex


class SPIMIIndex(BSBIIndex):
    """
    Single-Pass In-Memory Indexing (SPIMI) implementation.

    Key differences from BSBI:
    - Processes the entire collection in one pass, not block by block.
    - Builds an in-memory dict (term_str -> {doc_id: tf}) as tokens arrive.
    - Flushes to disk whenever the dict exceeds memory_limit bytes,
      without requiring a global sort of td_pairs first.
    - Each flush writes terms sorted by termID so heapq.merge works correctly.

    All retrieval methods (retrieve_tfidf, retrieve_bm25, retrieve_bm25_wand)
    are inherited from BSBIIndex unchanged, since both algorithms produce the
    same merged index format.
    """

    def index(self, memory_limit=4 * 1024 * 1024):
        """
        Index the collection using SPIMI.

        Reads every document across all subdirectories in one pass. Maintains
        an in-memory dictionary mapping term strings to per-doc TF counts.
        When the dictionary size exceeds memory_limit, it is flushed to a new
        intermediate index file and cleared. After all documents are processed,
        all intermediate indices are merged into self.index_name.

        Parameters
        ----------
        memory_limit : int
            Approximate byte threshold (in bytes) for flushing the in-memory
            dictionary to disk. Default is 4 MB.
        """
        spimi_indices = []
        flush_count   = 0
        in_memory     = {}   # term_str -> {doc_id: tf}

        def flush():
            nonlocal flush_count
            index_id = f'spimi_block_{flush_count}'
            flush_count += 1
            spimi_indices.append(index_id)
            with InvertedIndexWriter(index_id, self.postings_encoding,
                                     directory=self.output_dir) as idx:
                # assign IDs first, then sort by termID so heapq.merge works correctly
                items = [(self.term_id_map[t], t) for t in in_memory]
                for term_id, term_str in sorted(items):
                    doc_ids = sorted(in_memory[term_str].keys())
                    tfs     = [in_memory[term_str][d] for d in doc_ids]
                    idx.append(term_id, doc_ids, tfs)
            in_memory.clear()

        for block_dir_relative in tqdm(sorted(next(os.walk(self.data_dir))[1])):
            block_dir = os.path.join(self.data_dir, block_dir_relative)
            for filename in sorted(next(os.walk(block_dir))[2]):
                docpath = os.path.join(block_dir, filename)
                doc_id  = self.doc_id_map[docpath]

                with open(docpath, 'r', encoding='utf-8',
                          errors='surrogateescape') as f:
                    tokens = self._preprocess(f.read())

                for token in tokens:
                    if token not in in_memory:
                        in_memory[token] = {}
                    in_memory[token][doc_id] = in_memory[token].get(doc_id, 0) + 1

                if sys.getsizeof(in_memory) >= memory_limit:
                    flush()

        if in_memory:
            flush()

        self.save()

        with InvertedIndexWriter(self.index_name, self.postings_encoding,
                                 directory=self.output_dir) as merged_index:
            with contextlib.ExitStack() as stack:
                indices = [
                    stack.enter_context(
                        InvertedIndexReader(idx_id, self.postings_encoding,
                                            directory=self.output_dir)
                    )
                    for idx_id in spimi_indices
                ]
                self.merge(indices, merged_index)


if __name__ == "__main__":
    from cli import build_parser, make_indexer

    args = build_parser('Build the SPIMI index.').parse_args()
    indexer = make_indexer(args)
    indexer.index()
