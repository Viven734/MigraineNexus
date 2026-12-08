import json
import logging
import os
import re
from decimal import Decimal, InvalidOperation
from functools import lru_cache
from itertools import chain
from pathlib import Path

import pandas as pd
from django.conf import settings
from django.core import serializers
from django.db import DatabaseError
from django.http import FileResponse, JsonResponse
from django.shortcuts import render
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from neo4j import GraphDatabase

from backend.models import Prjeb40032HomoPbmcMigraineHealth
from backend.models import Prjeb67312HomoPbmcMigraineHealth
from backend.models import Prjna1163973HomoPbmcMigraineHealth
from backend.models import Prjna777452HomoHipscLCtrl
from backend.models import Prjna777452HomoHipscMCtrl
from backend.models import Prjna777452HomoHipscOnCtrl
from backend.models import Prjna777452HomoHipscSCtrl
from backend.models import HumanGene
from backend.models import GeneCid
from backend.models import HerbCid


from backend.models import MouseGene
from backend.models import Prjna433105MouseNaNitroglicerinCtrl
from backend.models import Prjna433105MouseTgNitroglicerinCtrl
from backend.models import Prjna522868MouseNaMorphineCtrl
from backend.models import Prjna522868MouseTgMorphineCtrl
from backend.models import Prjna606043MouseAstrocyteCkop17Ctrl
from backend.models import Prjna606043MouseAstrocyteCkop24Ctrl
from backend.models import RatGene
from backend.models import Prjna315518RatTgGtn30Ctrl
from backend.models import Prjna315518RatTgGtn90Ctrl


logger = logging.getLogger(__name__)


def _error(message, status):
    return JsonResponse({'respMsg': message, 'respCode': '999999' if status >= 500 else str(status) + '001'}, status=status)


def _success(rows):
    return JsonResponse({'list': rows, 'respMsg': 'success', 'respCode': '000000'})


def _harmonized_significance(adjusted_p, log2_fold_change):
    try:
        q = Decimal(str(adjusted_p))
        effect = Decimal(str(log2_fold_change))
    except InvalidOperation:
        return 'NA'
    if not q.is_finite() or not effect.is_finite() or not 0 <= q <= 1:
        return 'NA'
    return 'Yes' if q < Decimal('0.05') and effect.copy_abs() >= 1 else 'No'


def _gene_results(request, models, field):
    gene = request.GET.get('gene', '').strip()
    if not gene:
        return _error('Please provide a gene symbol.', 400)
    try:
        rows = chain.from_iterable(model.objects.filter(**{field: gene}) for model in models)
        payload = json.loads(serializers.serialize('json', rows))
        if field == 'genesymbol':
            for record in payload:
                fields = record['fields']
                fields['harmonized_significance'] = _harmonized_significance(fields['p_adj'], fields['log2foldchange'])
        return _success(payload)
    except DatabaseError:
        logger.exception('Gene lookup failed')
        return _error('Gene data are temporarily unavailable.', 503)


@require_http_methods(["GET"])
def human_search(request):
    return _gene_results(request, (
        Prjeb40032HomoPbmcMigraineHealth, Prjeb67312HomoPbmcMigraineHealth,
        Prjna1163973HomoPbmcMigraineHealth, Prjna777452HomoHipscLCtrl,
        Prjna777452HomoHipscMCtrl, Prjna777452HomoHipscOnCtrl,
        Prjna777452HomoHipscSCtrl,
    ), 'genesymbol')


@require_http_methods(["GET"])
def mouse_search(request):
    return _gene_results(request, (
        Prjna433105MouseNaNitroglicerinCtrl, Prjna433105MouseTgNitroglicerinCtrl,
        Prjna522868MouseNaMorphineCtrl, Prjna522868MouseTgMorphineCtrl,
        Prjna606043MouseAstrocyteCkop17Ctrl, Prjna606043MouseAstrocyteCkop24Ctrl,
    ), 'genesymbol')


@require_http_methods(["GET"])
def rat_search(request):
    return _gene_results(request, (Prjna315518RatTgGtn30Ctrl, Prjna315518RatTgGtn90Ctrl), 'genesymbol')


@require_http_methods(["GET"])
def human_gene_search(request):
    return _gene_results(request, (HumanGene,), 'gene')


@require_http_methods(["GET"])
def mouse_gene_search(request):
    return _gene_results(request, (MouseGene,), 'gene')


@require_http_methods(["GET"])
def rat_gene_search(request):
    return _gene_results(request, (RatGene,), 'gene')


@require_http_methods(["GET"])
def gene_cid_search(request):
    return _gene_results(request, (GeneCid,), 'gene')


def _matched_herbs(rows, query_cids):
    matches = []
    for row in rows:
        tokens = (row['ingredients'] or '').split('|')
        shared = query_cids.intersection(token.strip() for token in tokens)
        if shared:
            item = {key: row[key] for key in ('pinyin', 'chinese', 'english', 'latin')}
            item.update(matched_cids=sorted(shared, key=int), source='BATMAN-TCM')
            matches.append(item)
    return matches


@require_http_methods(["GET"])
def herb_cid_search(request):
    tokens = request.GET.get('ingredients', '').split('|')
    cids = {token.strip() for token in tokens if token.strip()}
    if not cids or any(not re.fullmatch(r'[1-9][0-9]*', cid) for cid in cids):
        return _error('Please provide one or more positive PubChem CIDs.', 400)
    try:
        rows = HerbCid.objects.order_by('pk').values('pinyin', 'chinese', 'english', 'latin', 'ingredients')
        return _success(_matched_herbs(rows.iterator(), cids))
    except DatabaseError:
        logger.exception('Herb lookup failed')
        return _error('Herb data are temporarily unavailable.', 503)


@require_http_methods(["GET"])
def gene_expression_boxplot(request):
    gene = request.GET.get('gene', '').strip()
    species = request.GET.get('species', '').strip()
    if not gene or species not in ('human', 'mouse', 'rat'):
        return _error('Please provide a gene symbol and a supported species.', 400)
    results = []
    try:
        directory = Path(settings.BASE_DIR) / species
        files = sorted(directory.glob('*.txt'))
        if not files:
            raise FileNotFoundError('Expression matrix directory has no files')
        for path in files:
            project, _, _, group = path.stem.split('_')
            df = pd.read_csv(path, sep='\t')
            rows = df.loc[df['Gene symbol'] == gene]
            if rows.empty:
                continue
            sample_cols = df.columns[1:-1]
            values = rows.iloc[0][sample_cols].astype(float)
            results.append({
                'project': project, 'group': group, 'samples': list(sample_cols),
                'values': [None if pd.isna(value) else value for value in values],
            })
    except (OSError, ValueError, KeyError):
        logger.exception('Expression matrix unavailable')
        return _error('Expression data are temporarily unavailable.', 503)
    return JsonResponse({'gene': gene, 'data': results})


def error_404(request, exception):
    return render(request, '404.html', status=404)


def error_500(request):
    return render(request, '500.html', status=500)

DOWNLOADS = {'Expression', 'Diff', 'Node', 'Relationship'}


@csrf_exempt
@require_http_methods(["POST"])
def download(request):
    name = request.GET.get('file', '').strip()
    if name not in DOWNLOADS:
        return _error('Unknown archive.', 400)
    filename = name + '.zip'
    base = Path(settings.BASE_DIR)
    for directory in (base / 'download', base):
        path = directory / filename
        if path.resolve().parent != directory.resolve():
            return _error('Invalid archive path.', 400)
        try:
            return FileResponse(path.open('rb'), as_attachment=True, filename=filename, content_type='application/zip')
        except FileNotFoundError:
            continue
        except OSError:
            logger.exception('Archive unavailable')
            return _error('Archive temporarily unavailable.', 503)
    return _error('Archive not found.', 404)


NEO4J_ALLOWED_LABELS = {label.lower(): label for label in (
    'GENE', 'HERB', 'DNA', 'RNA', 'DISEASE', 'DRUG', 'SPECIES', 'CELL_TYPE', 'CELL_LINE',
)}


@lru_cache(maxsize=1)
def _graph_driver():
    return GraphDatabase.driver(
        os.environ.get('NEO4J_URI', 'bolt://127.0.0.1:7687'),
        auth=(os.environ.get('NEO4J_USER', 'neo4j'), os.environ['NEO4J_PASSWORD']),
    )


def _graph_node(node):
    return {'id': node.id, 'labels': sorted(node.labels), 'properties': dict(node)}


@require_http_methods(["GET"])
def neo4j_query(request):
    label = NEO4J_ALLOWED_LABELS.get(request.GET.get('type', '').strip().lower())
    name = request.GET.get('name', '').strip()
    if not label or not name:
        return _error('Please provide a supported entity type and a name.', 400)
    # A relationship can match at both ends. Keep it once and recover its stored direction.
    query = (
        f"MATCH (n:{label}) WHERE toLower(n.name) CONTAINS toLower($entityname) "
        "OR toLower(n.normalized_id) = toLower($entityname) OR toLower(n.node_id) = toLower($entityname) "
        "MATCH (n)-[r]-() WITH r, min(id(n)) AS matched "
        "RETURN startNode(r) AS source, endNode(r) AS target, r, "
        "id(startNode(r)) = matched AS matched_is_start ORDER BY id(r) LIMIT 101"
    )
    try:
        with _graph_driver().session() as session:
            records = []
            for row in session.run(query, entityname=name):
                source = _graph_node(row['source'])
                target = _graph_node(row['target'])
                forward = row['matched_is_start']
                records.append({
                    'n': source if forward else target, 'm': target if forward else source,
                    'r': {'type': row['r'].type, 'properties': dict(row['r']),
                          'start_id': source['id'], 'end_id': target['id']},
                })
    except Exception:
        logger.exception('Graph query failed')
        return _error('Graph data are temporarily unavailable.', 503)
    return JsonResponse({'list': records[:100], 'truncated': len(records) > 100,
                         'respMsg': 'success', 'respCode': '000000'})
