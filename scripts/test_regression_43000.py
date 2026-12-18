# dify-test-runtime: api
import unittest

from core.rag.splitter.fixed_text_splitter import FixedRecursiveCharacterTextSplitter


class CharacterFallbackOverlapTest(unittest.TestCase):
    def test_overlap_at_every_boundary(self):
        text = "".join(chr(0x4E00 + i) for i in range(130))
        cases = {
            0: [0, 50, 100],
            10: [0, 40, 80],
            25: [0, 25, 50, 75, 100],
            30: [0, 20, 40, 60, 80],
        }
        for overlap, offsets in cases.items():
            with self.subTest(overlap=overlap):
                splitter = FixedRecursiveCharacterTextSplitter(
                    fixed_separator="\n\n", chunk_size=50, chunk_overlap=overlap
                )
                chunks = splitter.split_text(text)
                self.assertEqual(chunks, [text[start : start + 50] for start in offsets])
                self.assertEqual(chunks[0] + "".join(chunk[overlap:] for chunk in chunks[1:]), text)
                if overlap:
                    for left, right in zip(chunks, chunks[1:]):
                        self.assertEqual(left[-overlap:], right[:overlap])

    def test_equal_overlap_still_advances(self):
        splitter = FixedRecursiveCharacterTextSplitter(chunk_size=4, chunk_overlap=4)
        self.assertEqual(splitter.split_text("abcdef"), ["abcd", "bcde", "cdef"])


if __name__ == "__main__":
    unittest.main()
