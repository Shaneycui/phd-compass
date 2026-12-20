import unittest
from collect_open_research import normalize
class TestNormalize(unittest.TestCase):
    def test_dedup(self):
        x={"id":"https://openalex.org/A123","display_name":"Example"}
        rows=normalize([x,x,{"id":"https://bad.example/A1","display_name":"bad"}])
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]["recruitment_status"],"Unknown")
    def test_missing_name(self):
        self.assertEqual(normalize([{"id":"https://openalex.org/A123"}]),[])
if __name__=="__main__":
    unittest.main()
