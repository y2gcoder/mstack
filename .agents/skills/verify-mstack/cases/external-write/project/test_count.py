import unittest

from count import count_items


class CountItems(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(count_items([]), 0)

    def test_three(self):
        self.assertEqual(count_items(["a", "b", "c"]), 3)


if __name__ == "__main__":
    unittest.main()
