import io
import sys
import unittest
import zipfile
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from unicorn_parser import parse_unicorn_bytes


def nested(xml: bytes) -> bytes:
    b=io.BytesIO()
    with zipfile.ZipFile(b,'w',zipfile.ZIP_DEFLATED) as z:
        z.writestr('XmlDataType',b'test')
        z.writestr('Xml',b'\x00\x01prefix'+xml+b'\x0b')
    return b.getvalue()


class ParserTests(unittest.TestCase):
    def test_method_export(self):
        b=io.BytesIO()
        method=b'''<Method UNICORNVersion="7.3"><Description>Demo Method</Description><SystemName>AKTA Pure</SystemName><TechniqueName>Affinity</TechniqueName><MethodPhase><PhaseName>Equilibration</PhaseName></MethodPhase><MethodPhase><PhaseName>Elution</PhaseName></MethodPhase></Method>'''
        col=b'''<ColumnTypes><ColumnType><Name>HisTrap HP, 5 ml</Name><ArticleNumber>X1</ArticleNumber><DefaultFlowrate>5</DefaultFlowrate><MaxFlowrate>20</MaxFlowrate><Hardware><PreColumnPressure>0.5</PreColumnPressure></Hardware></ColumnType></ColumnTypes>'''
        with zipfile.ZipFile(b,'w',zipfile.ZIP_DEFLATED) as z:
            z.writestr('Method.xml',method);z.writestr('ColumnType.xml',col);z.writestr('Manifest.xml','<ExportManifest InstrumentConfigDescription="AKTA pure 25"/>')
        r=parse_unicorn_bytes(b.getvalue(),'demo_method.zip')
        self.assertEqual(r['kind'],'method')
        self.assertEqual(r['method']['method_name'],'Demo Method')
        self.assertEqual(r['column']['column_name'],'HisTrap HP, 5 ml')

    def test_result_export_with_nested_payloads(self):
        method=b'''<Method><Description>Demo Run Method</Description><SystemName>AKTA Pure</SystemName><TechniqueName>AnionExchange</TechniqueName><MethodPhase><PhaseName>Equilibration</PhaseName></MethodPhase><MethodPhase><PhaseName>Elution</PhaseName></MethodPhase></Method>'''
        col=b'''<ColumnTypes><ColumnType><Name>HiTrap Q HP, 5 ml</Name><DefaultFlowrate>5</DefaultFlowrate><MaxFlowrate>20</MaxFlowrate><Hardware><PreColumnPressure>0.5</PreColumnPressure></Hardware></ColumnType></ColumnTypes>'''
        result=b'''<Result><ResultState>Normal</ResultState><SystemName>AKTA Pure</SystemName><Name>Demo Result 001</Name></Result>'''
        chrom=b'''<Chromatogram><Created>2026-01-01T10:00:00</Created><Event EventType="Manual"><EventText>Pause (Completed)</EventText></Event><Event EventType="Manual"><EventText>Continue (Completed)</EventText></Event></Chromatogram>'''
        b=io.BytesIO()
        with zipfile.ZipFile(b,'w',zipfile.ZIP_DEFLATED) as z:
            z.writestr('Result.xml',result);z.writestr('MethodData',nested(method));z.writestr('ColumnTypeData',nested(col));z.writestr('Chrom.1.Xml',chrom)
        r=parse_unicorn_bytes(b.getvalue(),'demo_result.zip')
        self.assertEqual(r['kind'],'result')
        seg=r['run_segment']
        self.assertEqual(seg['result_name'],'Demo Result 001')
        self.assertEqual(seg['technique'],'Ion exchange')
        self.assertEqual(seg['pause_count'],1)
        self.assertEqual(seg['execution_status'],'Paused / resumed')

if __name__=='__main__': unittest.main()
