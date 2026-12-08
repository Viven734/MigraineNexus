"""Make and import offline Excel sheets for blind span/relation annotation without typing offsets."""
import argparse
import json
import posixpath
from pathlib import Path
from xml.etree import ElementTree as ET
from xml.sax.saxutils import escape
from zipfile import ZipFile, ZIP_DEFLATED

from build_packets import write_jsonl
from score import parse_record, read_jsonl

X="http://schemas.openxmlformats.org/spreadsheetml/2006/main"
R="http://schemas.openxmlformats.org/officeDocument/2006/relationships"
P="http://schemas.openxmlformats.org/package/2006/relationships"
HEADERS={
    "documents":["pmid","text_sha256","abstract","complete","note"],
    "entities":["pmid","entity_id","exact_mention","occurrence_1based","type","normalized_id","note"],
    "relations":["pmid","source_entity_id","target_entity_id","type","note"],
}


def build(texts,out):
    if out.exists():
        raise ValueError("Choose a new workbook path")
    docs=read_jsonl(texts)
    tables={k:[v] for k,v in HEADERS.items()}
    tables["documents"] += [[i,d["text_sha256"],d["text"],"0",""] for i,d in docs.items()]
    with ZipFile(out,"w",ZIP_DEFLATED) as z:
        overrides=['<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>']
        sheets=[]; rels=[]
        for index,(name,rows) in enumerate(tables.items(),1):
            body=[]
            for rownum,values in enumerate(rows,1):
                cells=[]
                for col,value in enumerate(values):
                    if len(value)>32767:
                        raise ValueError("Text exceeds Excel cell limit")
                    addr=chr(ord("A")+col)+str(rownum)
                    cells.append(f'<c r="{addr}" t="inlineStr"><is><t xml:space="preserve">{escape(value)}</t></is></c>')
                body.append(f'<row r="{rownum}">'+''.join(cells)+'</row>')
            widths=[15,26,100,16,40] if name=="documents" else [15,20,40,20,25,25,30]
            cols=''.join(f'<col min="{i}" max="{i}" width="{w}" customWidth="1"/>' for i,w in enumerate(widths,1))
            sheet=(f'<worksheet xmlns="{X}"><sheetViews><sheetView workbookViewId="0"><pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/></sheetView></sheetViews>'
                   f'<cols>{cols}</cols><sheetData>'+''.join(body)+'</sheetData></worksheet>')
            z.writestr(f'xl/worksheets/sheet{index}.xml',sheet)
            sheets.append(f'<sheet name="{name}" sheetId="{index}" r:id="rId{index}"/>')
            rels.append(f'<Relationship Id="rId{index}" Type="{R}/worksheet" Target="worksheets/sheet{index}.xml"/>')
            overrides.append(f'<Override PartName="/xl/worksheets/sheet{index}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>')
        z.writestr('xl/workbook.xml',f'<workbook xmlns="{X}" xmlns:r="{R}"><sheets>'+''.join(sheets)+'</sheets></workbook>')
        z.writestr('xl/_rels/workbook.xml.rels',f'<Relationships xmlns="{P}">'+''.join(rels)+'</Relationships>')
        z.writestr('_rels/.rels',f'<Relationships xmlns="{P}"><Relationship Id="rId1" Type="{R}/officeDocument" Target="xl/workbook.xml"/></Relationships>')
        z.writestr('[Content_Types].xml','<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/>'+''.join(overrides)+'</Types>')


def read_tables(path):
    with ZipFile(path) as z:
        w=ET.fromstring(z.read("xl/workbook.xml"))
        links={r.attrib["Id"]:r.attrib["Target"] for r in ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))}
        strings=[]
        if "xl/sharedStrings.xml" in z.namelist():
            strings=["".join(n.text or "" for n in s.iter(f"{{{X}}}t")) for s in ET.fromstring(z.read("xl/sharedStrings.xml"))]
        tables={}
        for tab in w.findall(f".//{{{X}}}sheet"):
            name=tab.attrib["name"]
            if name not in HEADERS:
                continue
            target=links[tab.attrib[f"{{{R}}}id"]]
            file=target.lstrip("/") if target.startswith("/") else posixpath.normpath(posixpath.join("xl",target))
            header=HEADERS[name]
            rows=[]
            for row in ET.fromstring(z.read(file)).findall(f".//{{{X}}}sheetData/{{{X}}}row"):
                cells=[""]*len(header)
                for cell in row.findall(f"{{{X}}}c"):
                    col="".join(c for c in cell.get("r","") if c.isalpha())
                    if len(col)!=1 or not "A"<=col<=chr(ord("A")+len(header)-1):
                        continue
                    if cell.find(f"{{{X}}}f") is not None:
                        raise ValueError("Use a value, not a formula, in annotation sheets")
                    value=cell.findtext(f"{{{X}}}v","")
                    kind=cell.get("t")
                    if kind=="inlineStr":
                        value="".join(n.text or "" for n in cell.iter(f"{{{X}}}t"))
                    elif kind=="s":
                        value=strings[int(value)]
                    cells[ord(col)-ord("A")]=value
                if any(cells):
                    rows.append(cells)
            if not rows or rows.pop(0)!=header:
                raise ValueError("Missing or altered column headers on "+name)
            tables[name]=[dict(zip(header,row)) for row in rows]
    if set(tables)!=set(HEADERS):
        raise ValueError("Required worksheet missing")
    return tables


def import_labels(texts,book,out):
    if out.exists():
        raise ValueError("Choose a new output file")
    docs=read_jsonl(texts);tables=read_tables(book)
    gold={};ids={}
    for row in tables["documents"]:
        i=row["pmid"]
        if i not in docs or i in gold or row["text_sha256"]!=docs[i]["text_sha256"] or row["abstract"]!=docs[i]["text"]:
            raise ValueError("Missing, duplicated or modified source abstract")
        if row["complete"]!="1":
            raise ValueError("Incomplete document "+i)
        gold[i]=dict(pmid=i,text_sha256=row["text_sha256"],complete=True,entities=[],relations=[]);ids[i]={}
    if gold.keys()!=docs.keys():
        raise ValueError("Document coverage mismatch")
    for row in tables["entities"]:
        i,e,word=row["pmid"],row["entity_id"],row["exact_mention"]
        if i not in docs or not e or not word or e in ids[i]:
            raise ValueError("Invalid document, mention or duplicate entity key")
        occurrence=int(row["occurrence_1based"])
        if occurrence<1:
            raise ValueError("Occurrences are numbered from 1")
        start=-1
        for _ in range(occurrence):
            start=docs[i]["text"].find(word,start+1)
            if start<0:
                raise ValueError("Mention/occurrence not found in PMID "+i)
        end=start+len(word);ids[i][e]=[start,end]
        gold[i]["entities"].append(dict(start=start,end=end,type=row["type"],normalized_id=row["normalized_id"]))
    for row in tables["relations"]:
        i=row["pmid"]
        gold[i]["relations"].append(dict(source=ids[i][row["source_entity_id"]],target=ids[i][row["target_entity_id"]],type=row["type"]))
    for i,g in gold.items():
        parse_record(g,docs[i])
    write_jsonl(out,gold.values())


def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="action",required=True)
    a=sub.add_parser("build");a.add_argument("--texts",type=Path,required=True);a.add_argument("--out",type=Path,required=True)
    a=sub.add_parser("import");a.add_argument("--texts",type=Path,required=True);a.add_argument("--workbook",type=Path,required=True);a.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    if args.action=="build":
        build(args.texts,args.out)
    else:
        import_labels(args.texts,args.workbook,args.out)


if __name__=="__main__":
    main()
