# dify-test-runtime: api
import unittest

from core.rag.splitter.fixed_text_splitter import FixedRecursiveCharacterTextSplitter


class RecursiveSpaceSplittingTest(unittest.TestCase):
    def test_preserves_consecutive_spaces(self):
        text = " ".join(f"token{i}" for i in range(24)).replace("token10 token11", "token10    token11")
        splitter = FixedRecursiveCharacterTextSplitter(chunk_size=40, chunk_overlap=0, keep_separator=True)
        chunks = splitter.split_text(text)
        self.assertGreater(len(chunks), 1)
        self.assertTrue(all(len(chunk) <= 40 for chunk in chunks))
        self.assertIn("token10    token11", "".join(chunks))
        self.assertEqual("".join(chunks), text)

    def test_preserves_spaces_across_chunk_boundaries(self):
        text = "alpha    beta    gamma"
        splitter = FixedRecursiveCharacterTextSplitter(chunk_size=7, chunk_overlap=0, keep_separator=True)
        chunks = splitter.split_text(text)
        self.assertGreater(len(chunks), 1)
        self.assertTrue(all(len(chunk) <= 7 for chunk in chunks))
        self.assertTrue(any(a.endswith(" ") and b.startswith(" ") for a, b in zip(chunks, chunks[1:])))
        self.assertEqual("".join(chunks), text)

    def test_disabled_separator_retention_still_collapses_spaces(self):
        splitter = FixedRecursiveCharacterTextSplitter(chunk_size=10, chunk_overlap=0, keep_separator=False)
        self.assertEqual(splitter.split_text("alpha    beta    gamma"), ["alpha beta", "gamma"])


if __name__ == "__main__":
    unittest.main()
