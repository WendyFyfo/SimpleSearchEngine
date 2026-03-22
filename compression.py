import array
import random

class StandardPostings:
    """ 
    Class dengan static methods, untuk mengubah representasi postings list
    yang awalnya adalah List of integer, berubah menjadi sequence of bytes.
    Kita menggunakan Library array di Python.

    ASUMSI: postings_list untuk sebuah term MUAT di memori!

    Silakan pelajari:
        https://docs.python.org/3/library/array.html
    """

    @staticmethod
    def encode(postings_list):
        """
        Encode postings_list menjadi stream of bytes

        Parameters
        ----------
        postings_list: List[int]
            List of docIDs (postings)

        Returns
        -------
        bytes
            bytearray yang merepresentasikan urutan integer di postings_list
        """
        # Untuk yang standard, gunakan L untuk unsigned long, karena docID
        # tidak akan negatif. Dan kita asumsikan docID yang paling besar
        # cukup ditampung di representasi 4 byte unsigned.
        return array.array('L', postings_list).tobytes()

    @staticmethod
    def decode(encoded_postings_list):
        """
        Decodes postings_list dari sebuah stream of bytes

        Parameters
        ----------
        encoded_postings_list: bytes
            bytearray merepresentasikan encoded postings list sebagai keluaran
            dari static method encode di atas.

        Returns
        -------
        List[int]
            list of docIDs yang merupakan hasil decoding dari encoded_postings_list
        """
        decoded_postings_list = array.array('L')
        decoded_postings_list.frombytes(encoded_postings_list)
        return decoded_postings_list.tolist()

    @staticmethod
    def encode_tf(tf_list):
        """
        Encode list of term frequencies menjadi stream of bytes

        Parameters
        ----------
        tf_list: List[int]
            List of term frequencies

        Returns
        -------
        bytes
            bytearray yang merepresentasikan nilai raw TF kemunculan term di setiap
            dokumen pada list of postings
        """
        return StandardPostings.encode(tf_list)

    @staticmethod
    def decode_tf(encoded_tf_list):
        """
        Decodes list of term frequencies dari sebuah stream of bytes

        Parameters
        ----------
        encoded_tf_list: bytes
            bytearray merepresentasikan encoded term frequencies list sebagai keluaran
            dari static method encode_tf di atas.

        Returns
        -------
        List[int]
            List of term frequencies yang merupakan hasil decoding dari encoded_tf_list
        """
        return StandardPostings.decode(encoded_tf_list)

class VBEPostings:
    """ 
    Berbeda dengan StandardPostings, dimana untuk suatu postings list,
    yang disimpan di disk adalah sequence of integers asli dari postings
    list tersebut apa adanya.

    Pada VBEPostings, kali ini, yang disimpan adalah gap-nya, kecuali
    posting yang pertama. Barulah setelah itu di-encode dengan Variable-Byte
    Enconding algorithm ke bytestream.

    Contoh:
    postings list [34, 67, 89, 454] akan diubah dulu menjadi gap-based,
    yaitu [34, 33, 22, 365]. Barulah setelah itu di-encode dengan algoritma
    compression Variable-Byte Encoding, dan kemudian diubah ke bytesream.

    ASUMSI: postings_list untuk sebuah term MUAT di memori!

    """

    @staticmethod
    def vb_encode_number(number):
        """
        Encodes a number using Variable-Byte Encoding
        Lihat buku teks kita!
        """
        bytes = []
        while True:
            bytes.insert(0, number % 128) # prepend ke depan
            if number < 128:
                break
            number = number // 128
        bytes[-1] += 128 # bit awal pada byte terakhir diganti 1
        return array.array('B', bytes).tobytes()

    @staticmethod
    def vb_encode(list_of_numbers):
        """ 
        Melakukan encoding (tentunya dengan compression) terhadap
        list of numbers, dengan Variable-Byte Encoding
        """
        bytes = []
        for number in list_of_numbers:
            bytes.append(VBEPostings.vb_encode_number(number))
        return b"".join(bytes)

    @staticmethod
    def encode(postings_list):
        """
        Encode postings_list menjadi stream of bytes (dengan Variable-Byte
        Encoding). JANGAN LUPA diubah dulu ke gap-based list, sebelum
        di-encode dan diubah ke bytearray.

        Parameters
        ----------
        postings_list: List[int]
            List of docIDs (postings)

        Returns
        -------
        bytes
            bytearray yang merepresentasikan urutan integer di postings_list
        """
        gap_postings_list = [postings_list[0]]
        for i in range(1, len(postings_list)):
            gap_postings_list.append(postings_list[i] - postings_list[i-1])
        return VBEPostings.vb_encode(gap_postings_list)

    @staticmethod
    def encode_tf(tf_list):
        """
        Encode list of term frequencies menjadi stream of bytes

        Parameters
        ----------
        tf_list: List[int]
            List of term frequencies

        Returns
        -------
        bytes
            bytearray yang merepresentasikan nilai raw TF kemunculan term di setiap
            dokumen pada list of postings
        """
        return VBEPostings.vb_encode(tf_list)

    @staticmethod
    def vb_decode(encoded_bytestream):
        """
        Decoding sebuah bytestream yang sebelumnya di-encode dengan
        variable-byte encoding.
        """
        n = 0
        numbers = []
        decoded_bytestream = array.array('B')
        decoded_bytestream.frombytes(encoded_bytestream)
        bytestream = decoded_bytestream.tolist()
        for byte in bytestream:
            if byte < 128:
                n = 128 * n + byte
            else:
                n = 128 * n + (byte - 128)
                numbers.append(n)
                n = 0
        return numbers

    @staticmethod
    def decode(encoded_postings_list):
        """
        Decodes postings_list dari sebuah stream of bytes. JANGAN LUPA
        bytestream yang di-decode dari encoded_postings_list masih berupa
        gap-based list.

        Parameters
        ----------
        encoded_postings_list: bytes
            bytearray merepresentasikan encoded postings list sebagai keluaran
            dari static method encode di atas.

        Returns
        -------
        List[int]
            list of docIDs yang merupakan hasil decoding dari encoded_postings_list
        """
        decoded_postings_list = VBEPostings.vb_decode(encoded_postings_list)
        total = decoded_postings_list[0]
        ori_postings_list = [total]
        for i in range(1, len(decoded_postings_list)):
            total += decoded_postings_list[i]
            ori_postings_list.append(total)
        return ori_postings_list

    @staticmethod
    def decode_tf(encoded_tf_list):
        """
        Decodes list of term frequencies dari sebuah stream of bytes

        Parameters
        ----------
        encoded_tf_list: bytes
            bytearray merepresentasikan encoded term frequencies list sebagai keluaran
            dari static method encode_tf di atas.

        Returns
        -------
        List[int]
            List of term frequencies yang merupakan hasil decoding dari encoded_tf_list
        """
        return VBEPostings.vb_decode(encoded_tf_list)

class OptPForDeltaPostings:
    """
    OptPForDeltaPostings compresses at the bit level using the Patched Frame of Reference Delta
    (PForDelta) algorithm with automatic optimal bit-width selection.

    The posting list encoding pipeline is:
        1. Convert to gap-based list (delta encoding), except for the first value.
        2. Split the gap list into fixed-size blocks of BLOCK_SIZE integers.
        3. For each block, find the optimal bit-width b (1..32) that minimizes
           the total compressed size (regular packed bits + exception overhead).
        4. Pack "regular" values (those that fit in b bits) tightly, bit by bit.
        5. Store "exceptions" (values that don't fit in b bits) using a
           linked-list approach embedded in the packed data.
           Each regular slot for an exception position stores the delta offset to
           the NEXT exception position (or sentinel 0x7FFF if it is the last one).
           The actual exception values are appended after the packed block.

    Block binary layout (no count header):
        [b: 1 byte]
        [packed regular values: ceil(BLOCK_SIZE * b / 8) bytes]
        [exception values: 4 bytes each, stored as big-endian unsigned int]

    The TF list is encoded the same way but without delta (gaps), since TF
    values are raw frequencies and are not sorted.

    ASSUMPTION: postings_list for a single term fits in memory!

    Example:
        postings list [34, 67, 89, 454] is first converted to gaps:
        [34, 33, 22, 365].
        Then encoded block-by-block with OptPForDelta, choosing b that
        minimizes compressed bytes per block.
    """

    BLOCK_SIZE = 128       # number of integers per block
    SENTINEL   = 0x7FFF    # marks the last exception in the linked list

    @staticmethod
    def _pack_bits(values, b):
        """
        Pack a list of integers into a tightly bit-packed byte string,
        where each integer occupies exactly b bits (LSB-first within each byte).

        Parameters
        ----------
        values : List[int]
            Integers to pack. Each value must fit in b bits (caller's responsibility).
        b : int
            Number of bits per value (1 <= b <= 32).

        Returns
        -------
        bytes
            Tightly packed byte string of length ceil(len(values) * b / 8).
        """
        buf = 0       # bit accumulator
        buf_len = 0   # how many bits are currently in buf
        out = bytearray()
        for v in values:
            buf |= (v & ((1 << b) - 1)) << buf_len
            buf_len += b
            while buf_len >= 8:
                out.append(buf & 0xFF)
                buf >>= 8
                buf_len -= 8
        if buf_len > 0:
            out.append(buf & 0xFF)
        return bytes(out)

    @staticmethod
    def _unpack_bits(data, b, n):
        """
        Unpack n integers from a tightly bit-packed byte string,
        where each integer occupies exactly b bits (LSB-first within each byte).

        Parameters
        ----------
        data : bytes
            Tightly packed byte string produced by _pack_bits.
        b : int
            Number of bits per value (1 <= b <= 32).
        n : int
            Number of integers to unpack.

        Returns
        -------
        List[int]
            List of n unpacked integers.
        """
        mask = (1 << b) - 1
        buf = 0
        buf_len = 0
        byte_idx = 0
        out = []
        for _ in range(n):
            while buf_len < b:
                buf |= data[byte_idx] << buf_len
                buf_len += 8
                byte_idx += 1
            out.append(buf & mask)
            buf >>= b
            buf_len -= b
        return out


    @staticmethod
    def _optimal_b(block):
        """
        Find the optimal bit-width b (1..32) that minimizes the total
        compressed size for one block, using the OptPForDelta cost model.

        Cost(b) = BLOCK_SIZE * b  (bits for regular values)
                + num_exceptions * (b + 32)  (linked-list slot + exception value)

        We pick the b with the smallest Cost(b).

        Parameters
        ----------
        block : List[int]
            A list of non-negative integers (one block of gaps or TF values).

        Returns
        -------
        int
            The optimal bit-width b in range [1, 32].
        """
        best_b    = 32
        best_cost = float('inf')
        for b in range(1, 33):
            threshold = (1 << b) - 1          # max value that fits in b bits
            num_exc   = sum(1 for v in block if v > threshold)
            # cost in bits: packed slots + exception storage (b bits for
            # the forward pointer slot + 32 bits for the actual value)
            cost = OptPForDeltaPostings.BLOCK_SIZE * b + num_exc * (b + 32)
            if cost < best_cost:
                best_cost = cost
                best_b    = b
        return best_b


    @staticmethod
    def _encode_block(block):
        """
        Encode a single block of integers using OptPForDelta.

        Block binary layout (no exception-count header in the packed area):
            [b           : 1 byte  — bit-width for regular values]
            [first_exc   : 2 bytes — index of first exception, or SENTINEL if none]
            [packed slots: ceil(BLOCK_SIZE * b / 8) bytes]
                - regular slot  : actual value in b bits
                - exception slot: forward delta to next exception index (in b bits);
                  the last exception slot holds SENTINEL clamped to b bits, BUT
                  since SENTINEL (0x7FFF = 32767) can collide with legitimate
                  deltas when b >= 15, we also store the exception count separately
                  so the decoder never needs to rely solely on the sentinel value.
            [exc_count   : 2 bytes — number of exceptions]
            [exception values: 4 bytes each, big-endian unsigned int]

        The exception count is stored AFTER the packed area (not as a leading
        header), so from the packed-data perspective there is still no count
        header; the count appears only at the boundary between packed bits and
        exception values.

        Parameters
        ----------
        block : List[int]
            A list of non-negative integers of length exactly BLOCK_SIZE
            (zero-padded by the caller if the original block was shorter).

        Returns
        -------
        bytes
            Encoded block bytes.
        """
        b         = OptPForDeltaPostings._optimal_b(block)
        threshold = (1 << b) - 1
        SENTINEL  = OptPForDeltaPostings.SENTINEL

        slots    = list(block)   # copy; exception positions will be overwritten
        exc_pos  = [i for i, v in enumerate(block) if v > threshold]
        exc_vals = [block[i] for i in exc_pos]

        # Overwrite exception slots with forward-delta linked list
        for k, pos in enumerate(exc_pos):
            if k + 1 < len(exc_pos):
                slots[pos] = exc_pos[k + 1] - pos   # forward delta (>= 1)
            else:
                slots[pos] = SENTINEL & threshold    # end-of-list marker (clamped)

        first_exc = exc_pos[0] if exc_pos else SENTINEL  # 2-byte header field

        packed    = OptPForDeltaPostings._pack_bits(slots, b)

        # Exception count stored as 2 bytes right after the packed area
        exc_count_bytes = len(exc_pos).to_bytes(2, 'big')
        exc_bytes       = b''.join(v.to_bytes(4, 'big') for v in exc_vals)

        header = bytes([b]) + first_exc.to_bytes(2, 'big')
        return header + packed + exc_count_bytes + exc_bytes


    @staticmethod
    def _decode_block(data, offset, block_size):
        """
        Decode a single block encoded by _encode_block.

        Parameters
        ----------
        data : bytes
            Full encoded byte string.
        offset : int
            Byte offset where this block starts inside data.
        block_size : int
            Number of meaningful integers in this block (may be < BLOCK_SIZE
            for the last block).

        Returns
        -------
        Tuple[List[int], int]
            (decoded_values, new_offset) where new_offset points to the first
            byte of the next block (or end of data).
        """
        BS           = OptPForDeltaPostings.BLOCK_SIZE
        b            = data[offset]
        first_exc    = int.from_bytes(data[offset + 1: offset + 3], 'big')
        offset      += 3

        packed_bytes = -(- BS * b // 8)   # ceil(BS * b / 8)
        slots        = OptPForDeltaPostings._unpack_bits(
                           data[offset: offset + packed_bytes], b, BS)
        offset      += packed_bytes

        # Read exception count (2 bytes, stored right after packed area)
        exc_count = int.from_bytes(data[offset: offset + 2], 'big')
        offset   += 2

        # Read exception values
        exc_vals = []
        for _ in range(exc_count):
            exc_vals.append(int.from_bytes(data[offset: offset + 4], 'big'))
            offset += 4

        # Reconstruct: walk the forward-delta linked list starting at first_exc
        SENTINEL = OptPForDeltaPostings.SENTINEL
        values   = list(slots[:block_size])
        pos      = first_exc
        for exc_idx in range(exc_count):
            if pos < block_size:
                values[pos] = exc_vals[exc_idx]
            if exc_idx + 1 < exc_count:
                pos += slots[pos]   # original forward delta still in slots[]

        return values, offset


    @staticmethod
    def _encode_list(numbers):
        """
        Encode a list of non-negative integers into bytes using OptPForDelta,
        splitting into fixed-size blocks of BLOCK_SIZE.

        A 4-byte big-endian header storing the total number of integers is
        prepended so the decoder knows the exact count (needed to handle the
        last partial block correctly).

        Parameters
        ----------
        numbers : List[int]
            Non-negative integers to encode.

        Returns
        -------
        bytes
            Encoded byte string.
        """
        BS     = OptPForDeltaPostings.BLOCK_SIZE
        # Prepend total count (4 bytes) so decoder handles last block size
        header = len(numbers).to_bytes(4, 'big')
        blocks = []
        for i in range(0, len(numbers), BS):
            block = numbers[i: i + BS]
            # Zero-pad the block to exactly BLOCK_SIZE for uniform packing
            padded = block + [0] * (BS - len(block))
            blocks.append(OptPForDeltaPostings._encode_block(padded))
        return header + b''.join(blocks)


    @staticmethod
    def _decode_list(data):
        """
        Decode a byte string produced by _encode_list back into a list of integers.

        Parameters
        ----------
        data : bytes
            Encoded byte string from _encode_list.

        Returns
        -------
        List[int]
            Original list of non-negative integers.
        """
        total     = int.from_bytes(data[:4], 'big')
        offset    = 4
        BS        = OptPForDeltaPostings.BLOCK_SIZE
        result    = []
        remaining = total
        while remaining > 0:
            block_size         = min(BS, remaining)
            values, offset     = OptPForDeltaPostings._decode_block(data, offset, block_size)
            result.extend(values[:block_size])
            remaining         -= block_size
        return result


    @staticmethod
    def encode(postings_list):
        """
        Encode postings_list into a stream of bytes using OptPForDelta
        bit-level compression.

        The postings list is first converted to a gap-based (delta) list
        before encoding, since gaps between sorted doc IDs are much smaller
        than the raw IDs and compress more efficiently.

        Parameters
        ----------
        postings_list : List[int]
            List of sorted docIDs (postings).

        Returns
        -------
        bytes
            Bit-level compressed byte string representing the postings list.
        """
        gap_list = [postings_list[0]]
        for i in range(1, len(postings_list)):
            gap_list.append(postings_list[i] - postings_list[i - 1])
        return OptPForDeltaPostings._encode_list(gap_list)

    @staticmethod
    def decode(encoded_postings_list):
        """
        Decode a postings list from a stream of bytes produced by encode().

        The decoded gap-based list is converted back to the original
        absolute docID list by prefix-summing the gaps.

        Parameters
        ----------
        encoded_postings_list : bytes
            Byte string produced by encode().

        Returns
        -------
        List[int]
            List of docIDs (restored from gap representation).
        """
        gap_list = OptPForDeltaPostings._decode_list(encoded_postings_list)
        result   = [gap_list[0]]
        for i in range(1, len(gap_list)):
            result.append(result[-1] + gap_list[i])
        return result

    @staticmethod
    def encode_tf(tf_list):
        """
        Encode a list of term frequencies into a stream of bytes using
        OptPForDelta bit-level compression.

        Unlike postings (docIDs), TF values are NOT delta-encoded because
        they are raw counts and are not sorted.

        Parameters
        ----------
        tf_list : List[int]
            List of term frequencies (raw counts, not sorted).

        Returns
        -------
        bytes
            Bit-level compressed byte string representing the TF list.
        """
        return OptPForDeltaPostings._encode_list(tf_list)

    @staticmethod
    def decode_tf(encoded_tf_list):
        """
        Decode a TF list from a stream of bytes produced by encode_tf().

        Parameters
        ----------
        encoded_tf_list : bytes
            Byte string produced by encode_tf().

        Returns
        -------
        List[int]
            List of term frequencies.
        """
        return OptPForDeltaPostings._decode_list(encoded_tf_list)


if __name__ == '__main__':
    
    postings_list = [34, 67, 89, 454, 2345738]
    tf_list = [12, 10, 3, 4, 1]
    for Postings in [StandardPostings, VBEPostings, OptPForDeltaPostings]:
        print(Postings.__name__)
        encoded_postings_list = Postings.encode(postings_list)
        encoded_tf_list = Postings.encode_tf(tf_list)
        print("byte hasil encode postings: ", encoded_postings_list)
        print("ukuran encoded postings   : ", len(encoded_postings_list), "bytes")
        print("byte hasil encode TF list : ", encoded_tf_list)
        print("ukuran encoded TF list    : ", len(encoded_tf_list), "bytes")
        
        decoded_posting_list = Postings.decode(encoded_postings_list)
        decoded_tf_list = Postings.decode_tf(encoded_tf_list)
        print("hasil decoding (postings): ", decoded_posting_list)
        print("hasil decoding (TF list) : ", decoded_tf_list)
        assert decoded_posting_list == postings_list, "hasil decoding tidak sama dengan postings original"
        assert decoded_tf_list == tf_list, "hasil decoding tidak sama dengan postings original"
        print()

    
    def generate_postings(n, max_gap=5000):
        """
        Generate a sorted postings list of size n with small gaps.
        """
        postings = []
        current = 0
        for _ in range(n):
            current += random.randint(1, max_gap)
            postings.append(current)
        return postings


    def compare_sizes(n):
        postings = generate_postings(n)

        vbe_encoded = VBEPostings.encode(postings)
        opt_encoded = OptPForDeltaPostings.encode(postings)

        print(f"n = {n}")
        print(f"VBE size : {len(vbe_encoded)} bytes")
        print(f"OptPForDelta size : {len(opt_encoded)} bytes")
        print("ratio (opt/vbe):", len(opt_encoded) / len(vbe_encoded))
        print("-" * 40)


    print("\n=== Large-scale comparison ===")
    for n in [10, 100, 1000, 5000]:
        compare_sizes(n)
