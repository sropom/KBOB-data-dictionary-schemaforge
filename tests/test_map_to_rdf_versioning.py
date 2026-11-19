import shutil
import sys
import tempfile
import unittest
from pathlib import Path

from openpyxl import load_workbook
from rdflib import Graph, Literal, URIRef
from rdflib.namespace import DCTERMS, OWL, RDF, XSD

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))

import map_to_rdf  # noqa: E402


class DictionaryVersionMappingTests(unittest.TestCase):
    def test_mapper_emits_dcat3_release_identity_and_lineage(self):
        with tempfile.TemporaryDirectory() as tmp_name:
            tmp = Path(tmp_name)
            source = ROOT / 'templates' / 'Strukturvorlage_DataDictionary_KBOB_FM_v0.9.5.xlsx'
            workbook_path = tmp / source.name
            shutil.copy2(source, workbook_path)

            workbook = load_workbook(workbook_path)
            header = workbook['Header']
            metadata = {
                'DictionaryUri': 'https://lindas.admin.ch/fobl/kbob/dd-fm/0.3.0/',
                'PreviousDictionaryVersion': '0.2.0',
                'ReleaseDate': '2026-08-06',
                'VersionNotes': 'Adds governed Data Templates.',
            }
            existing = {
                str(header.cell(row, 1).value).strip(): row
                for row in range(1, header.max_row + 1)
                if header.cell(row, 1).value not in (None, '')
            }
            for field, value in metadata.items():
                row = existing.get(field)
                if row is None:
                    row = header.max_row + 1
                    header.cell(row, 1).value = field
                header.cell(row, 2).value = value
            workbook.save(workbook_path)
            workbook.close()

            output = tmp / 'out'
            map_to_rdf.main([str(workbook_path), '--out', str(output)])
            graph = Graph().parse(output / 'combined.ttl')

            series = URIRef('https://lindas.admin.ch/fobl/kbob/dd-fm/')
            release = URIRef('https://lindas.admin.ch/fobl/kbob/dd-fm/0.3.0/')
            previous = URIRef('https://lindas.admin.ch/fobl/kbob/dd-fm/0.2.0/')

            self.assertIn((series, RDF.type, map_to_rdf.DCAT_DATASET_SERIES), graph)
            self.assertIn((series, map_to_rdf.DCAT_HAS_VERSION, release), graph)
            self.assertIn((series, DCTERMS.hasVersion, release), graph)
            self.assertIn((release, map_to_rdf.DCAT_IS_VERSION_OF, series), graph)
            self.assertIn((release, DCTERMS.isVersionOf, series), graph)
            self.assertIn((release, map_to_rdf.DCAT_IN_SERIES, series), graph)
            self.assertIn((release, map_to_rdf.DCAT_VERSION, Literal('0.3.0')), graph)
            self.assertIn((release, OWL.versionInfo, Literal('0.3.0')), graph)
            self.assertIn((release, map_to_rdf.DCAT_PREVIOUS_VERSION, previous), graph)
            self.assertIn((release, map_to_rdf.DCAT_VERSION_NOTES, Literal('Adds governed Data Templates.')), graph)
            self.assertIn((release, DCTERMS.issued, Literal('2026-08-06', datatype=XSD.date)), graph)
            self.assertNotIn(
                (series, URIRef('http://www.w3.org/ns/dcat#hasCurrentVersion'), None),
                graph,
            )


if __name__ == '__main__':
    unittest.main()
