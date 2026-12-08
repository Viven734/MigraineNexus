# This is an auto-generated Django model module.
# You'll have to do the following manually to clean this up:
#   * Rearrange models' order
#   * Make sure each model has one field with primary_key=True
#   * Make sure each ForeignKey and OneToOneField has `on_delete` set to the desired behavior
#   * Remove `managed = False` lines if you wish to allow Django to create, modify, and delete the table
# Feel free to rename the models, but don't rename db_table values or field names.
from django.db import models


class Prjeb40032HomoPbmcMigraineHealth(models.Model):
    ensg = models.CharField(db_column='ENSG', primary_key=True, max_length=100)  # Field name made lowercase.
    basemean = models.CharField(db_column='BaseMean', max_length=255, blank=True, null=True)  # Field name made lowercase.
    log2foldchange = models.CharField(db_column='Log2FoldChange', max_length=255, blank=True, null=True)  # Field name made lowercase.
    pvalue = models.CharField(db_column='Pvalue', max_length=255, blank=True, null=True)  # Field name made lowercase.
    p_adj = models.CharField(db_column='P.adj', max_length=255, blank=True, null=True)  # Field name made lowercase. Field renamed to remove unsuitable characters.
    significance = models.CharField(db_column='Significance', max_length=255, blank=True, null=True)  # Field name made lowercase.
    project = models.CharField(db_column='Project', max_length=255, blank=True, null=True)  # Field name made lowercase.
    species = models.CharField(db_column='Species', max_length=255, blank=True, null=True)  # Field name made lowercase.
    group = models.CharField(db_column='Group', max_length=255, blank=True, null=True)  # Field name made lowercase.
    genesymbol = models.CharField(db_column='GeneSymbol', max_length=100)  # Field name made lowercase.

    class Meta:
        managed = False
        db_table = 'PRJEB40032_homo_PBMC_Migraine_Health'
        unique_together = (('ensg', 'genesymbol'),)


class Prjeb67312HomoPbmcMigraineHealth(models.Model):
    ensg = models.CharField(db_column='ENSG', primary_key=True, max_length=100)  # Field name made lowercase.
    basemean = models.CharField(db_column='BaseMean', max_length=255, blank=True, null=True)  # Field name made lowercase.
    log2foldchange = models.CharField(db_column='Log2FoldChange', max_length=255, blank=True, null=True)  # Field name made lowercase.
    pvalue = models.CharField(db_column='Pvalue', max_length=255, blank=True, null=True)  # Field name made lowercase.
    p_adj = models.CharField(db_column='P.adj', max_length=255, blank=True, null=True)  # Field name made lowercase. Field renamed to remove unsuitable characters.
    significance = models.CharField(db_column='Significance', max_length=255, blank=True, null=True)  # Field name made lowercase.
    project = models.CharField(db_column='Project', max_length=255, blank=True, null=True)  # Field name made lowercase.
    species = models.CharField(db_column='Species', max_length=255, blank=True, null=True)  # Field name made lowercase.
    group = models.CharField(db_column='Group', max_length=255, blank=True, null=True)  # Field name made lowercase.
    genesymbol = models.CharField(db_column='GeneSymbol', max_length=100)  # Field name made lowercase.

    class Meta:
        managed = False
        db_table = 'PRJEB67312_homo_PBMC_Migraine_Health'
        unique_together = (('ensg', 'genesymbol'),)


class Prjna1163973HomoPbmcMigraineHealth(models.Model):
    ensg = models.CharField(db_column='ENSG', primary_key=True, max_length=100)  # Field name made lowercase.
    basemean = models.CharField(db_column='BaseMean', max_length=255, blank=True, null=True)  # Field name made lowercase.
    log2foldchange = models.CharField(db_column='Log2FoldChange', max_length=255, blank=True, null=True)  # Field name made lowercase.
    pvalue = models.CharField(db_column='Pvalue', max_length=255, blank=True, null=True)  # Field name made lowercase.
    p_adj = models.CharField(db_column='P.adj', max_length=255, blank=True, null=True)  # Field name made lowercase. Field renamed to remove unsuitable characters.
    significance = models.CharField(db_column='Significance', max_length=255, blank=True, null=True)  # Field name made lowercase.
    project = models.CharField(db_column='Project', max_length=255, blank=True, null=True)  # Field name made lowercase.
    species = models.CharField(db_column='Species', max_length=255, blank=True, null=True)  # Field name made lowercase.
    group = models.CharField(db_column='Group', max_length=255, blank=True, null=True)  # Field name made lowercase.
    genesymbol = models.CharField(db_column='GeneSymbol', max_length=100)  # Field name made lowercase.

    class Meta:
        managed = False
        db_table = 'PRJNA1163973_homo_PBMC_Migraine_Health'
        unique_together = (('ensg', 'genesymbol'),)


class Prjna315518RatTgGtn30Ctrl(models.Model):
    ensg = models.CharField(db_column='ENSG', primary_key=True, max_length=100)  # Field name made lowercase.
    basemean = models.CharField(db_column='BaseMean', max_length=255, blank=True, null=True)  # Field name made lowercase.
    log2foldchange = models.CharField(db_column='Log2FoldChange', max_length=255, blank=True, null=True)  # Field name made lowercase.
    pvalue = models.CharField(db_column='Pvalue', max_length=255, blank=True, null=True)  # Field name made lowercase.
    p_adj = models.CharField(db_column='P.adj', max_length=255, blank=True, null=True)  # Field name made lowercase. Field renamed to remove unsuitable characters.
    significance = models.CharField(db_column='Significance', max_length=255, blank=True, null=True)  # Field name made lowercase.
    project = models.CharField(db_column='Project', max_length=255, blank=True, null=True)  # Field name made lowercase.
    species = models.CharField(db_column='Species', max_length=255, blank=True, null=True)  # Field name made lowercase.
    group = models.CharField(db_column='Group', max_length=255, blank=True, null=True)  # Field name made lowercase.
    genesymbol = models.CharField(db_column='GeneSymbol', max_length=255, blank=True, null=True)  # Field name made lowercase.

    class Meta:
        managed = False
        db_table = 'PRJNA315518_rat_TG_GTN30_CTRL'


class Prjna315518RatTgGtn90Ctrl(models.Model):
    ensg = models.CharField(db_column='ENSG', primary_key=True, max_length=100)  # Field name made lowercase.
    basemean = models.CharField(db_column='BaseMean', max_length=255, blank=True, null=True)  # Field name made lowercase.
    log2foldchange = models.CharField(db_column='Log2FoldChange', max_length=255, blank=True, null=True)  # Field name made lowercase.
    pvalue = models.CharField(db_column='Pvalue', max_length=255, blank=True, null=True)  # Field name made lowercase.
    p_adj = models.CharField(db_column='P.adj', max_length=255, blank=True, null=True)  # Field name made lowercase. Field renamed to remove unsuitable characters.
    significance = models.CharField(db_column='Significance', max_length=255, blank=True, null=True)  # Field name made lowercase.
    project = models.CharField(db_column='Project', max_length=255, blank=True, null=True)  # Field name made lowercase.
    species = models.CharField(db_column='Species', max_length=255, blank=True, null=True)  # Field name made lowercase.
    group = models.CharField(db_column='Group', max_length=255, blank=True, null=True)  # Field name made lowercase.
    genesymbol = models.CharField(db_column='GeneSymbol', max_length=255, blank=True, null=True)  # Field name made lowercase.

    class Meta:
        managed = False
        db_table = 'PRJNA315518_rat_TG_GTN90_CTRL'


class Prjna433105MouseNaNitroglicerinCtrl(models.Model):
    ensg = models.CharField(db_column='ENSG', primary_key=True, max_length=100)  # Field name made lowercase.
    basemean = models.CharField(db_column='BaseMean', max_length=255, blank=True, null=True)  # Field name made lowercase.
    log2foldchange = models.CharField(db_column='Log2FoldChange', max_length=255, blank=True, null=True)  # Field name made lowercase.
    pvalue = models.CharField(db_column='Pvalue', max_length=255, blank=True, null=True)  # Field name made lowercase.
    p_adj = models.CharField(db_column='P.adj', max_length=255, blank=True, null=True)  # Field name made lowercase. Field renamed to remove unsuitable characters.
    significance = models.CharField(db_column='Significance', max_length=255, blank=True, null=True)  # Field name made lowercase.
    project = models.CharField(db_column='Project', max_length=255, blank=True, null=True)  # Field name made lowercase.
    species = models.CharField(db_column='Species', max_length=255, blank=True, null=True)  # Field name made lowercase.
    group = models.CharField(db_column='Group', max_length=255, blank=True, null=True)  # Field name made lowercase.
    genesymbol = models.CharField(db_column='GeneSymbol', max_length=255, blank=True, null=True)  # Field name made lowercase.

    class Meta:
        managed = False
        db_table = 'PRJNA433105_mouse_NA_Nitroglicerin_CTRL'


class Prjna433105MouseTgNitroglicerinCtrl(models.Model):
    ensg = models.CharField(db_column='ENSG', primary_key=True, max_length=100)  # Field name made lowercase.
    basemean = models.CharField(db_column='BaseMean', max_length=255, blank=True, null=True)  # Field name made lowercase.
    log2foldchange = models.CharField(db_column='Log2FoldChange', max_length=255, blank=True, null=True)  # Field name made lowercase.
    pvalue = models.CharField(db_column='Pvalue', max_length=255, blank=True, null=True)  # Field name made lowercase.
    p_adj = models.CharField(db_column='P.adj', max_length=255, blank=True, null=True)  # Field name made lowercase. Field renamed to remove unsuitable characters.
    significance = models.CharField(db_column='Significance', max_length=255, blank=True, null=True)  # Field name made lowercase.
    project = models.CharField(db_column='Project', max_length=255, blank=True, null=True)  # Field name made lowercase.
    species = models.CharField(db_column='Species', max_length=255, blank=True, null=True)  # Field name made lowercase.
    group = models.CharField(db_column='Group', max_length=255, blank=True, null=True)  # Field name made lowercase.
    genesymbol = models.CharField(db_column='GeneSymbol', max_length=255, blank=True, null=True)  # Field name made lowercase.

    class Meta:
        managed = False
        db_table = 'PRJNA433105_mouse_TG_Nitroglicerin_CTRL'


class Prjna522868MouseNaMorphineCtrl(models.Model):
    ensg = models.CharField(db_column='ENSG', primary_key=True, max_length=100)  # Field name made lowercase.
    basemean = models.CharField(db_column='BaseMean', max_length=255, blank=True, null=True)  # Field name made lowercase.
    log2foldchange = models.CharField(db_column='Log2FoldChange', max_length=255, blank=True, null=True)  # Field name made lowercase.
    pvalue = models.CharField(db_column='Pvalue', max_length=255, blank=True, null=True)  # Field name made lowercase.
    p_adj = models.CharField(db_column='P.adj', max_length=255, blank=True, null=True)  # Field name made lowercase. Field renamed to remove unsuitable characters.
    significance = models.CharField(db_column='Significance', max_length=255, blank=True, null=True)  # Field name made lowercase.
    project = models.CharField(db_column='Project', max_length=255, blank=True, null=True)  # Field name made lowercase.
    species = models.CharField(db_column='Species', max_length=255, blank=True, null=True)  # Field name made lowercase.
    group = models.CharField(db_column='Group', max_length=255, blank=True, null=True)  # Field name made lowercase.
    genesymbol = models.CharField(db_column='GeneSymbol', max_length=100, blank=True, null=True)  # Field name made lowercase.

    class Meta:
        managed = False
        db_table = 'PRJNA522868_mouse_NA_Morphine_CTRL'


class Prjna522868MouseTgMorphineCtrl(models.Model):
    ensg = models.CharField(db_column='ENSG', primary_key=True, max_length=100)  # Field name made lowercase.
    basemean = models.CharField(db_column='BaseMean', max_length=255, blank=True, null=True)  # Field name made lowercase.
    log2foldchange = models.CharField(db_column='Log2FoldChange', max_length=255, blank=True, null=True)  # Field name made lowercase.
    pvalue = models.CharField(db_column='Pvalue', max_length=255, blank=True, null=True)  # Field name made lowercase.
    p_adj = models.CharField(db_column='P.adj', max_length=255, blank=True, null=True)  # Field name made lowercase. Field renamed to remove unsuitable characters.
    significance = models.CharField(db_column='Significance', max_length=255, blank=True, null=True)  # Field name made lowercase.
    project = models.CharField(db_column='Project', max_length=255, blank=True, null=True)  # Field name made lowercase.
    species = models.CharField(db_column='Species', max_length=255, blank=True, null=True)  # Field name made lowercase.
    group = models.CharField(db_column='Group', max_length=255, blank=True, null=True)  # Field name made lowercase.
    genesymbol = models.CharField(db_column='GeneSymbol', max_length=255, blank=True, null=True)  # Field name made lowercase.

    class Meta:
        managed = False
        db_table = 'PRJNA522868_mouse_TG_Morphine_CTRL'


class Prjna606043MouseAstrocyteCkop17Ctrl(models.Model):
    ensg = models.CharField(db_column='ENSG', primary_key=True, max_length=100)  # Field name made lowercase.
    basemean = models.CharField(db_column='BaseMean', max_length=255, blank=True, null=True)  # Field name made lowercase.
    log2foldchange = models.CharField(db_column='Log2FoldChange', max_length=255, blank=True, null=True)  # Field name made lowercase.
    pvalue = models.CharField(db_column='Pvalue', max_length=255, blank=True, null=True)  # Field name made lowercase.
    p_adj = models.CharField(db_column='P.adj', max_length=255, blank=True, null=True)  # Field name made lowercase. Field renamed to remove unsuitable characters.
    significance = models.CharField(db_column='Significance', max_length=255, blank=True, null=True)  # Field name made lowercase.
    project = models.CharField(db_column='Project', max_length=255, blank=True, null=True)  # Field name made lowercase.
    species = models.CharField(db_column='Species', max_length=255, blank=True, null=True)  # Field name made lowercase.
    group = models.CharField(db_column='Group', max_length=255, blank=True, null=True)  # Field name made lowercase.
    genesymbol = models.CharField(db_column='GeneSymbol', max_length=255, blank=True, null=True)  # Field name made lowercase.

    class Meta:
        managed = False
        db_table = 'PRJNA606043_mouse_Astrocyte_cKOP17_CTRL'


class Prjna606043MouseAstrocyteCkop24Ctrl(models.Model):
    ensg = models.CharField(db_column='ENSG', primary_key=True, max_length=100)  # Field name made lowercase.
    basemean = models.CharField(db_column='BaseMean', max_length=255, blank=True, null=True)  # Field name made lowercase.
    log2foldchange = models.CharField(db_column='Log2FoldChange', max_length=255, blank=True, null=True)  # Field name made lowercase.
    pvalue = models.CharField(db_column='Pvalue', max_length=255, blank=True, null=True)  # Field name made lowercase.
    p_adj = models.CharField(db_column='P.adj', max_length=255, blank=True, null=True)  # Field name made lowercase. Field renamed to remove unsuitable characters.
    significance = models.CharField(db_column='Significance', max_length=255, blank=True, null=True)  # Field name made lowercase.
    project = models.CharField(db_column='Project', max_length=255, blank=True, null=True)  # Field name made lowercase.
    species = models.CharField(db_column='Species', max_length=255, blank=True, null=True)  # Field name made lowercase.
    group = models.CharField(db_column='Group', max_length=255, blank=True, null=True)  # Field name made lowercase.
    genesymbol = models.CharField(db_column='GeneSymbol', max_length=255, blank=True, null=True)  # Field name made lowercase.

    class Meta:
        managed = False
        db_table = 'PRJNA606043_mouse_Astrocyte_cKOP24_CTRL'


class Prjna777452HomoHipscLCtrl(models.Model):
    ensg = models.CharField(db_column='ENSG', primary_key=True, max_length=100)  # Field name made lowercase.
    basemean = models.CharField(db_column='BaseMean', max_length=255, blank=True, null=True)  # Field name made lowercase.
    log2foldchange = models.CharField(db_column='Log2FoldChange', max_length=255, blank=True, null=True)  # Field name made lowercase.
    pvalue = models.CharField(db_column='Pvalue', max_length=255, blank=True, null=True)  # Field name made lowercase.
    p_adj = models.CharField(db_column='P.adj', max_length=255, blank=True, null=True)  # Field name made lowercase. Field renamed to remove unsuitable characters.
    significance = models.CharField(db_column='Significance', max_length=255, blank=True, null=True)  # Field name made lowercase.
    project = models.CharField(db_column='Project', max_length=255, blank=True, null=True)  # Field name made lowercase.
    species = models.CharField(db_column='Species', max_length=255, blank=True, null=True)  # Field name made lowercase.
    group = models.CharField(db_column='Group', max_length=255, blank=True, null=True)  # Field name made lowercase.
    genesymbol = models.CharField(db_column='GeneSymbol', max_length=100)  # Field name made lowercase.

    class Meta:
        managed = False
        db_table = 'PRJNA777452_homo_hiPSC_L_CTRL'
        unique_together = (('ensg', 'genesymbol'),)


class Prjna777452HomoHipscMCtrl(models.Model):
    ensg = models.CharField(db_column='ENSG', primary_key=True, max_length=100)  # Field name made lowercase.
    basemean = models.CharField(db_column='BaseMean', max_length=255, blank=True, null=True)  # Field name made lowercase.
    log2foldchange = models.CharField(db_column='Log2FoldChange', max_length=255, blank=True, null=True)  # Field name made lowercase.
    pvalue = models.CharField(db_column='Pvalue', max_length=255, blank=True, null=True)  # Field name made lowercase.
    p_adj = models.CharField(db_column='P.adj', max_length=255, blank=True, null=True)  # Field name made lowercase. Field renamed to remove unsuitable characters.
    significance = models.CharField(db_column='Significance', max_length=255, blank=True, null=True)  # Field name made lowercase.
    project = models.CharField(db_column='Project', max_length=255, blank=True, null=True)  # Field name made lowercase.
    species = models.CharField(db_column='Species', max_length=255, blank=True, null=True)  # Field name made lowercase.
    group = models.CharField(db_column='Group', max_length=255, blank=True, null=True)  # Field name made lowercase.
    genesymbol = models.CharField(db_column='GeneSymbol', max_length=100)  # Field name made lowercase.

    class Meta:
        managed = False
        db_table = 'PRJNA777452_homo_hiPSC_M_CTRL'
        unique_together = (('ensg', 'genesymbol'),)


class Prjna777452HomoHipscOnCtrl(models.Model):
    ensg = models.CharField(db_column='ENSG', primary_key=True, max_length=100)  # Field name made lowercase.
    basemean = models.CharField(db_column='BaseMean', max_length=255, blank=True, null=True)  # Field name made lowercase.
    log2foldchange = models.CharField(db_column='Log2FoldChange', max_length=255, blank=True, null=True)  # Field name made lowercase.
    pvalue = models.CharField(db_column='Pvalue', max_length=255, blank=True, null=True)  # Field name made lowercase.
    p_adj = models.CharField(db_column='P.adj', max_length=255, blank=True, null=True)  # Field name made lowercase. Field renamed to remove unsuitable characters.
    significance = models.CharField(db_column='Significance', max_length=255, blank=True, null=True)  # Field name made lowercase.
    project = models.CharField(db_column='Project', max_length=255, blank=True, null=True)  # Field name made lowercase.
    species = models.CharField(db_column='Species', max_length=255, blank=True, null=True)  # Field name made lowercase.
    group = models.CharField(db_column='Group', max_length=255, blank=True, null=True)  # Field name made lowercase.
    genesymbol = models.CharField(db_column='GeneSymbol', max_length=100)  # Field name made lowercase.

    class Meta:
        managed = False
        db_table = 'PRJNA777452_homo_hiPSC_ON_CTRL'
        unique_together = (('ensg', 'genesymbol'),)


class Prjna777452HomoHipscSCtrl(models.Model):
    ensg = models.CharField(db_column='ENSG', primary_key=True, max_length=100)  # Field name made lowercase.
    basemean = models.CharField(db_column='BaseMean', max_length=255, blank=True, null=True)  # Field name made lowercase.
    log2foldchange = models.CharField(db_column='Log2FoldChange', max_length=255, blank=True, null=True)  # Field name made lowercase.
    pvalue = models.CharField(db_column='Pvalue', max_length=255, blank=True, null=True)  # Field name made lowercase.
    p_adj = models.CharField(db_column='P.adj', max_length=255, blank=True, null=True)  # Field name made lowercase. Field renamed to remove unsuitable characters.
    significance = models.CharField(db_column='Significance', max_length=255, blank=True, null=True)  # Field name made lowercase.
    project = models.CharField(db_column='Project', max_length=255, blank=True, null=True)  # Field name made lowercase.
    species = models.CharField(db_column='Species', max_length=255, blank=True, null=True)  # Field name made lowercase.
    group = models.CharField(db_column='Group', max_length=255, blank=True, null=True)  # Field name made lowercase.
    genesymbol = models.CharField(db_column='GeneSymbol', max_length=100)  # Field name made lowercase.

    class Meta:
        managed = False
        db_table = 'PRJNA777452_homo_hiPSC_S_CTRL'
        unique_together = (('ensg', 'genesymbol'),)


class GeneCid(models.Model):
    gene = models.CharField(db_column='Gene', primary_key=True, max_length=100)  # Field name made lowercase.
    cid = models.TextField(db_column='CID', blank=True, null=True)  # Field name made lowercase.

    class Meta:
        managed = False
        db_table = 'gene_cid'


class HerbCid(models.Model):
    pinyin = models.CharField(db_column='Pinyin', max_length=255, blank=True, null=True)  # Field name made lowercase.
    chinese = models.CharField(db_column='Chinese', max_length=255, blank=True, null=True)  # Field name made lowercase.
    english = models.TextField(db_column='English', blank=True, null=True)  # Field name made lowercase.
    latin = models.CharField(db_column='Latin', max_length=255, blank=True, null=True)  # Field name made lowercase.
    ingredients = models.TextField(db_column='Ingredients', blank=True, null=True)  # Field name made lowercase.

    class Meta:
        managed = False
        db_table = 'herb_cid'


class HumanGene(models.Model):
    gene = models.CharField(db_column='Gene', primary_key=True, max_length=100)  # Field name made lowercase.
    description = models.CharField(db_column='Description', max_length=255, blank=True, null=True)  # Field name made lowercase.
    summary = models.TextField(db_column='Summary', blank=True, null=True)  # Field name made lowercase.
    alias = models.CharField(db_column='Alias', max_length=255, blank=True, null=True)  # Field name made lowercase.

    class Meta:
        managed = False
        db_table = 'human_gene'


class MouseGene(models.Model):
    gene = models.CharField(db_column='Gene', primary_key=True, max_length=100)  # Field name made lowercase.
    description = models.CharField(db_column='Description', max_length=255, blank=True, null=True)  # Field name made lowercase.
    summary = models.TextField(db_column='Summary', blank=True, null=True)  # Field name made lowercase.
    alias = models.CharField(db_column='Alias', max_length=255, blank=True, null=True)  # Field name made lowercase.

    class Meta:
        managed = False
        db_table = 'mouse_gene'


class RatGene(models.Model):
    gene = models.CharField(db_column='Gene', primary_key=True, max_length=100)  # Field name made lowercase.
    description = models.CharField(db_column='Description', max_length=255, blank=True, null=True)  # Field name made lowercase.
    summary = models.TextField(db_column='Summary', blank=True, null=True)  # Field name made lowercase.
    alias = models.CharField(db_column='Alias', max_length=255, blank=True, null=True)  # Field name made lowercase.

    class Meta:
        managed = False
        db_table = 'rat_gene'
