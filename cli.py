"""
Shared CLI helpers for bsbi.py, spimi.py, search.py, and evaluation.py.
"""
import argparse
from compression import StandardPostings, VBEPostings, OptPForDeltaPostings

COMPRESSION_MAP = {
    'standard': StandardPostings,
    'vbe':      VBEPostings,
    'optpfd':   OptPForDeltaPostings,
}

def build_parser(description):
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument('--indexer', choices=['bsbi', 'spimi'], default='bsbi',
                        help='Indexing algorithm (default: bsbi)')
    parser.add_argument('--compression', choices=list(COMPRESSION_MAP), default='optpfd',
                        help='Postings compression scheme (default: optpfd)')
    parser.add_argument('--index', action='store_true',
                        help='(Re)build the index before running')
    return parser

def make_indexer(args):
    encoding = COMPRESSION_MAP[args.compression]
    if args.indexer == 'bsbi':
        from bsbi import BSBIIndex
        return BSBIIndex(data_dir='collection',
                         postings_encoding=encoding,
                         output_dir='index')
    else:
        from spimi import SPIMIIndex
        return SPIMIIndex(data_dir='collection',
                          postings_encoding=encoding,
                          output_dir='index')
