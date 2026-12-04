import unittest, tempfile, pathlib, struct, json
from converter import convert, abk_records
import chess, chess.polyglot

class ConverterTests(unittest.TestCase):
    def test_abk(self):
        b=bytearray(901*28)
        struct.pack_into("<BBBBIIIIii",b,900*28,12,28,0,1,5,3,1,0,-1,-1)
        r=list(abk_records(b))
        self.assertEqual(r[0]["move"],"e2e4")
        self.assertEqual(r[0]["fen"],chess.Board().fen())
        struct.pack_into("<i",b,900*28+24,900)
        with self.assertRaises(ValueError): list(abk_records(b))
    def test_pgn(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=pathlib.Path(tmp)
            f=p/"test.pgn"
            f.write_text('[Event "Test"]\n[White "Kasparov"]\n[Black "Other"]\n[Result "*"]\n\n1. e4 e5 2. Nf3 Nc6 *\n',encoding="utf8")
            report=convert([f],p/"out",player="Kasparov",stride=1,log=lambda _:None)
            self.assertEqual(report["positions"],2)
            rows=json.loads((p/"out"/"dataset-pgn.json").read_text())
            self.assertEqual(rows[0]["best_move"],"e2e4")
            with chess.polyglot.open_reader(p/"out"/"opening.bin") as reader:
                self.assertEqual(reader.find(chess.Board()).move.uci(),"e2e4")
if __name__=="__main__": unittest.main()
