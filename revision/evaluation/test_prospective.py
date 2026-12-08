"""Exercise the reference model and Excel round trip on invented text only."""
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile
from xml.etree import ElementTree as ET
from annotation_workbook import X, build, import_labels, read_tables
from build_packets import text_hash, write_csv, write_jsonl
from prospective_baseline import lexicon, mentions, relations
from score import read_jsonl


class ReferenceTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.dir=Path(self.tmp.name)

    def test_direction_and_negation(self):
        names=self.dir/"nodes.csv"
        rows=[dict(name=n,type=t,normalized_id=n) for n,t in (("Compound A","drug"),("migraine","disease"),("TEST","gene"))]
        write_csv(names,rows,rows[0])
        trie=lexicon(names)
        text="Migraine was treated with Compound A. A test."
        e=mentions(text,trie)
        self.assertEqual([r["type"] for r in e],["disease","drug"])
        self.assertEqual(relations(text,e),[dict(source=[26,36],target=[0,8],type="treats")])
        text="Compound A does not treat migraine."
        self.assertEqual(relations(text,mentions(text,trie)),[])

    def test_offline_workbook_round_trip_with_repeated_mention(self):
        text="β-one. β-one."
        p=self.dir/"texts.jsonl"; w=self.dir/"form.xlsx"; imported=self.dir/"result.jsonl"
        write_jsonl(p,[dict(pmid="1",text=text,text_sha256=text_hash(text))])
        build(p,w)
        self.assertEqual(read_tables(w)["documents"][0]["abstract"],text)
        with self.assertRaises(ValueError):
            import_labels(p,w,imported)
        edited=self.dir/"done.xlsx"
        with ZipFile(w) as src,ZipFile(edited,"w") as out:
            for n in src.namelist():
                data=src.read(n)
                if n=="xl/worksheets/sheet1.xml":
                    d=ET.fromstring(data);d.find(f'.//{{{X}}}c[@r="D2"]/{{{X}}}is/{{{X}}}t').text="1"
                    data=ET.tostring(d,encoding="utf-8")
                if n=="xl/worksheets/sheet2.xml":
                    d=ET.fromstring(data);row=ET.SubElement(d.find(f"{{{X}}}sheetData"),f"{{{X}}}row",r="2")
                    for col,v in enumerate(["1","x","β-one","2","gene","",""]):
                        cell=ET.SubElement(row,f"{{{X}}}c",r=chr(65+col)+"2",t="inlineStr")
                        ET.SubElement(ET.SubElement(cell,f"{{{X}}}is"),f"{{{X}}}t").text=v
                    data=ET.tostring(d,encoding="utf-8")
                out.writestr(n,data)
        import_labels(p,edited,imported)
        self.assertEqual(read_jsonl(imported)["1"]["entities"][0]["start"],7)


if __name__=="__main__":
    unittest.main()
