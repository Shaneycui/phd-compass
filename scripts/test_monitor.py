import unittest
from monitor_sources import digest, compare

class MonitorTests(unittest.TestCase):
    def test_whitespace(self):
        self.assertEqual(digest("<p>PhD   in Statistics</p>"), digest("<p>PhD in Statistics</p>"))
    def test_script_ignored(self):
        self.assertEqual(digest("<p>Deadline January 5</p><script>1</script>"), digest("<p>Deadline January 5</p><script>2</script>"))
    def test_change(self):
        self.assertNotEqual(digest("<p>Deadline January 5</p>"), digest("<p>Deadline January 6</p>"))
    def test_empty(self):
        with self.assertRaises(ValueError):
            digest("<script>only script</script>")
    def test_compare(self):
        self.assertEqual(compare(None, "x"), "baseline")
        self.assertEqual(compare("x", "x"), "unchanged")
        self.assertEqual(compare("x", "y"), "changed")

if __name__ == "__main__":
    unittest.main()
