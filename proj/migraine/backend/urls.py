from django.urls import re_path as url

from backend.views import human_search
from backend.views import human_gene_search
from backend.views import mouse_search
from backend.views import mouse_gene_search
from backend.views import rat_search
from backend.views import rat_gene_search
from backend.views import gene_cid_search
from backend.views import herb_cid_search
from backend.views import gene_expression_boxplot
from backend.views import download
from backend.views import neo4j_query

urlpatterns = [

    url("human_search", human_search, ),
    url("human_gene_search", human_gene_search, ),
    url("mouse_search", mouse_search, ),
    url("mouse_gene_search", mouse_gene_search, ),
    url("rat_search", rat_search, ),
    url("rat_gene_search", rat_gene_search, ),
    url("gene_cid_search", gene_cid_search, ),
    url("herb_cid_search", herb_cid_search, ),
    url("gene_expression_boxplot", gene_expression_boxplot, ),
    url("download", download, ),
    url("neo4j_query", neo4j_query, ),
]
