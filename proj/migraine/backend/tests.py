"""Regression checks for the public query and download interfaces."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.db import OperationalError
from django.test import RequestFactory, SimpleTestCase

from backend import views


class PublicApiTests(SimpleTestCase):
    def setUp(self):
        self.factory = RequestFactory()

    def call(self, view, **params):
        response = view(self.factory.get('/api/', params))
        return response.status_code, json.loads(response.content)

    def test_cids_are_complete_identifiers_with_per_herb_provenance(self):
        def herb(name, ingredients):
            return dict(pinyin=name, english=None, chinese=None, latin=None, ingredients=ingredients)

        with patch.object(views.HerbCid.objects, 'order_by') as query:
            rows = [herb('both', '23978|2153'), herb('longer', '215338|92153432'),
                    herb('repeat', '2153|2153'), herb('missing', None)]
            query.return_value.values.return_value.iterator.return_value = iter(rows)
            status, body = self.call(views.herb_cid_search, ingredients=' 2153 ||23978|2153')
        self.assertEqual(status, 200)
        self.assertEqual([(r['pinyin'], r['matched_cids'], r['source']) for r in body['list']],
                         [('both', ['2153', '23978'], 'BATMAN-TCM'), ('repeat', ['2153'], 'BATMAN-TCM')])

    def test_missing_and_malformed_queries(self):
        for query in ['', '||', 'missing', '2153|bad']:
            self.assertEqual(self.call(views.herb_cid_search, ingredients=query)[0], 400)
        for view in (views.human_search, views.mouse_gene_search, views.gene_cid_search):
            self.assertEqual(self.call(view)[0], 400)
        self.assertEqual(self.call(views.gene_expression_boxplot, gene='B2M', species='unknown')[0], 400)
        self.assertEqual(self.call(views.neo4j_query, name='abc', type='unknown')[0], 400)

    def test_valid_query_without_hits_is_distinct_from_database_error(self):
        with patch.object(views.GeneCid.objects, 'filter', return_value=[]):
            status, body = self.call(views.gene_cid_search, gene='MISSING')
            self.assertEqual((status, body['list'], body['respCode']), (200, [], '000000'))
        with patch.object(views.GeneCid.objects, 'filter', side_effect=OperationalError('unavailable')):
            with self.assertLogs('backend.views', level='ERROR'):
                self.assertEqual(self.call(views.gene_cid_search, gene='B2M')[0], 503)

    def test_harmonized_flags_preserve_legacy_and_use_both_effect_directions(self):
        # Values from the three frozen human blood contrasts, including one down-regulated gene.
        cases = [
            ('PRJEB40032', 'DLEC1', '0.0011935466910422', '-1.09745730668203', 'No', 'Yes'),
            ('PRJEB40032', 'OLR1', '0.0012582119019498', '2.09897605036926', 'Yes', 'Yes'),
            ('PRJEB67312', 'OLR1', '0.60207040400802', '0.280806698580418', 'No', 'No'),
            ('PRJNA1163973', 'OLR1', '0.299488819998407', '1.28118554396494', 'Yes', 'No'),
        ]
        for project, gene, q, fc, original, expected in cases:
            row = views.Prjeb40032HomoPbmcMigraineHealth(project=project, genesymbol=gene,
                    p_adj=q, log2foldchange=fc, significance=original)
            with patch.object(views.Prjeb40032HomoPbmcMigraineHealth.objects, 'filter', return_value=[row]):
                response = views._gene_results(self.factory.get('/api/', {'gene': gene}),
                                                [views.Prjeb40032HomoPbmcMigraineHealth], 'genesymbol')
            fields = json.loads(response.content)['list'][0]['fields']
            self.assertEqual((fields['significance'], fields['harmonized_significance']), (original, expected))
        for q, effect, expected in [('0.05', '-20', 'No'), ('0.049', '-1', 'Yes'), ('0', '1', 'Yes'),
                                    ('0.001', '0.99', 'No'), ('-0.1', '1', 'NA'), ('1.1', '1', 'NA'),
                                    (None, '1', 'NA'), ('NA', '1', 'NA'), ('0', 'Infinity', 'NA'), ('NaN', '1', 'NA')]:
            self.assertEqual(views._harmonized_significance(q, effect), expected)

    def test_expression_matrix_and_empty_or_unavailable_dataset(self):
        with TemporaryDirectory() as folder, self.settings(BASE_DIR=folder):
            path = Path(folder) / 'human'
            path.mkdir()
            (path / 'P_homo_PBMC_Control.txt').write_text('id\tsample\tGene symbol\nid1\t4.0\tB2M\n')
            status, body = self.call(views.gene_expression_boxplot, species='human', gene='B2M')
            self.assertEqual(status, 200)
            self.assertEqual(body['data'], [{'project': 'P', 'group': 'Control', 'samples': ['sample'], 'values': [4.0]}])
            self.assertEqual(self.call(views.gene_expression_boxplot, species='human', gene='UNKNOWN')[1]['data'], [])
            with self.assertLogs('backend.views', level='ERROR'):
                self.assertEqual(self.call(views.gene_expression_boxplot, species='mouse', gene='B2M')[0], 503)

    def test_downloads_support_both_deployment_layouts(self):
        def download(name):
            return views.download(self.factory.post('/api/download?file=' + name))

        with TemporaryDirectory() as folder, self.settings(BASE_DIR=folder):
            root = Path(folder)
            for name in ('Node', 'Relationship', 'Diff', 'Expression'):
                self.assertEqual(download(name).status_code, 404)
                (root / (name + '.zip')).write_bytes(b'root archive')
                response = download(name)
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response['Content-Type'], 'application/zip')
                self.assertIn(name + '.zip', response['Content-Disposition'])
                self.assertEqual(b''.join(response.streaming_content), b'root archive')
                response.close()
            (root / 'download').mkdir()
            (root / 'download' / 'Diff.zip').write_bytes(b'deployed archive')
            response = download('Diff')
            self.assertEqual(b''.join(response.streaming_content), b'deployed archive')
            response.close()
            self.assertEqual(download('unknown').status_code, 400)

    @patch('backend.views._graph_driver')
    def test_graph_returns_same_relation_direction_from_both_ends(self, driver):
        class Node(dict):
            def __init__(self, node_id, label):
                super().__init__(name=label)
                self.id = node_id
                self.labels = {label}

        class Relation(dict):
            type = 'targets'

        start, end = Node(18, 'DRUG'), Node(12, 'DNA')
        record = {'source': start, 'target': end, 'r': Relation(pmid='1234', context='sentence')}
        session = driver.return_value.session.return_value.__enter__.return_value
        for matched_is_start, label in [(True, 'DRUG'), (False, 'DNA')]:
            session.run.return_value = [dict(record, matched_is_start=matched_is_start)]
            status, body = self.call(views.neo4j_query, name='example', type=label)
            self.assertEqual(status, 200)
            row = body['list'][0]
            self.assertEqual(row['n']['labels'], [label])
            self.assertEqual((row['r']['start_id'], row['r']['end_id'], row['r']['type']), (18, 12, 'targets'))
            self.assertIn('MATCH (n:' + label + ')', session.run.call_args.args[0])
        session.run.return_value = [dict(record, matched_is_start=False)] * 101
        body = self.call(views.neo4j_query, name='example', type='DNA')[1]
        self.assertTrue(body['truncated'])
        self.assertEqual(len(body['list']), 100)
        session.run.return_value = []
        self.assertFalse(self.call(views.neo4j_query, name='example', type='DNA')[1]['truncated'])
        session.run.side_effect = RuntimeError('unavailable')
        with self.assertLogs('backend.views', level='ERROR'):
            self.assertEqual(self.call(views.neo4j_query, name='example', type='DNA')[0], 503)
