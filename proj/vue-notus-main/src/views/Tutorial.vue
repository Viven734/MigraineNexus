<script setup>
import ReleaseInfo from "@/components/ReleaseInfo.vue";
import IndexNavbar from "@/components/Navbars/IndexNavbar.vue";
import FooterComponent from "@/components/Footers/Footer.vue";
</script>
<template>
  <div>
    <index-navbar/>
    <main class="profile-page">
      <!-- 顶部横幅 -->
      <section class="relative block h-500-px">
        <div
            class="absolute top-0 w-full h-full bg-center bg-cover"
            style="
            background-image: url('https://images.unsplash.com/photo-1434030216411-0b793f4b4173?ixlib=rb-1.2.1&auto=format&fit=crop&w=2710&q=80');
          "
        >
          <span
              id="blackOverlay"
              class="w-full h-full absolute opacity-60 bg-black"
          ></span>
        </div>
        <div class="container relative mx-auto h-full flex items-center justify-center">
          <div class="text-center">
            <h1 class="text-white font-semibold text-5xl">
              Tutorial
            </h1>
            <p class="mt-4 text-lg text-blueGray-200">
              A quick guide to the MigraineNexus platform
            </p>
          </div>
        </div>
        <div
            class="top-auto bottom-0 left-0 right-0 w-full absolute pointer-events-none overflow-hidden h-70-px"
            style="transform: translateZ(0);"
        >
          <svg
              class="absolute bottom-0 overflow-hidden"
              xmlns="http://www.w3.org/2000/svg"
              preserveAspectRatio="none"
              version="1.1"
              viewBox="0 0 2560 100"
              x="0"
              y="0"
          >
            <polygon
                class="text-blueGray-200 fill-current"
                points="2560 0 2560 100 0 100"
            ></polygon>
          </svg>
        </div>
      </section>

      <!-- 主体内容 -->
      <section class="relative py-16 bg-blueGray-200">
        <div class="container mx-auto px-4">
          <div
              class="relative flex flex-col min-w-0 break-words bg-white w-full mb-6 shadow-xl rounded-lg -mt-64"
          >
            <div class="px-6 py-10 lg:px-12">
              <!-- 引言部分 -->
              <div class="max-w-4xl mx-auto text-center mb-12">
                <p class="text-lg text-blueGray-600 leading-relaxed">
                  Welcome to MigraineNexus! MigraineNexus is a comprehensive platform designed to accelerate migraine
                  research by integrating large-scale molecular data analysis with deep literature-derived knowledge.
                  The platform comprises two primary modules: Gene Expression Interactive Analysis module and
                  Knowledge Graph module.
                </p>
              </div>

              <!-- Gene Expression Interactive Analysis -->
              <div class="max-w-5xl mx-auto mb-12">
                <div class="flex items-center mb-6">
                  <span
                      class="inline-flex items-center justify-center w-10 h-10 rounded-full bg-emerald-100 text-emerald-500 mr-4 flex-shrink-0">
                    <i class="fas fa-chart-bar"></i>
                  </span>
                  <h2 class="text-2xl font-semibold text-blueGray-700">Gene Expression Interactive Analysis</h2>
                </div>

                <h3 class="text-lg font-semibold text-blueGray-700 mt-6 mb-3">Information</h3>
                <p class="text-base text-blueGray-600 leading-relaxed mb-3">
                  In the Gene Expression Interactive Analysis module for each species, the Information submodule
                  allows users to search and access detailed information for individual genes. This includes:
                </p>
                <ul class="list-disc list-inside text-base text-blueGray-600 leading-relaxed mb-6 ml-2 space-y-1">
                  <li>
                    Gene Detailed Information (Ensembl ID, Description, Alias, PubChem CID of Targeted Compounds,
                    Herb, Summary)
                  </li>
                  <li>
                    Results of differential gene expression analyses across various projects and comparison
                    conditions (Project, BaseMean, log2FoldChange, Pvalue, Padj, Group, Significance)
                  </li>
                </ul>
                <div class="my-5 p-3 bg-blueGray-50 rounded-lg border border-blueGray-200">
                  <img src="@/assets/pic/t1.png" class="w-full rounded-md border border-blueGray-200">
                </div>
                <div class="my-5 p-3 bg-blueGray-50 rounded-lg border border-blueGray-200">
                  <img src="@/assets/pic/t2.png" class="w-full rounded-md border border-blueGray-200">
                </div>
              </div>

              <!-- Knowledge Graph -->
              <div class="max-w-5xl mx-auto mb-12">
                <div class="flex items-center mb-6">
                  <span
                      class="inline-flex items-center justify-center w-10 h-10 rounded-full bg-emerald-100 text-emerald-500 mr-4 flex-shrink-0">
                    <i class="fas fa-project-diagram"></i>
                  </span>
                  <h2 class="text-2xl font-semibold text-blueGray-700">Knowledge Graph</h2>
                </div>
                <p class="text-base text-blueGray-600 leading-relaxed mb-4">
                  In the Knowledge Graph submodule, users can search the knowledge graph by selecting an entity type
                  and entering the entity name, obtaining the entity's relevant network as well as associated
                  literature data.
                </p>
                <div class="my-5 p-3 bg-blueGray-50 rounded-lg border border-blueGray-200">
                  <img src="@/assets/pic/t3.png" class="w-full rounded-md border border-blueGray-200">
                </div>
                <div class="my-5 p-3 bg-blueGray-50 rounded-lg border border-blueGray-200">
                  <img src="@/assets/pic/t3_1.png" class="w-full rounded-md border border-blueGray-200">
                </div>
                <div class="my-5 p-3 bg-blueGray-50 rounded-lg border border-blueGray-200">
                  <img src="@/assets/pic/t3_2.png" class="w-full rounded-md border border-blueGray-200">
                </div>
                <div
                    class="flex items-start mt-4 p-4 rounded-lg bg-emerald-50 border border-emerald-100 text-emerald-700">
                  <i class="fas fa-lightbulb mt-1 mr-3"></i>
                  <p class="text-sm leading-relaxed">
                    Select the entity name under the entity type and click 'LOAD NETWORK'.
                  </p>
                </div>
              </div>

              <!-- DOWNLOAD部分 -->
              <div class="max-w-5xl mx-auto mb-12">
                <div class="flex items-center mb-6">
                  <span
                      class="inline-flex items-center justify-center w-10 h-10 rounded-full bg-emerald-100 text-emerald-500 mr-4 flex-shrink-0">
                    <i class="fas fa-download"></i>
                  </span>
                  <h2 class="text-2xl font-semibold text-blueGray-700">Download Section</h2>
                </div>
                <p class="text-base text-blueGray-600 leading-relaxed mb-4">
                  In the DOWNLOAD section, users can download the following files:
                </p>
                <div class="my-5 p-3 bg-blueGray-50 rounded-lg border border-blueGray-200">
                  <img src="@/assets/pic/t19.png" class="w-full rounded-md border border-blueGray-200">
                </div>
              </div>

              <section class="max-w-5xl mx-auto border-t border-blueGray-200 pt-8" aria-labelledby="worked-example">
                <h2 id="worked-example" class="text-2xl font-semibold text-blueGray-700">Reproduce a gene-to-ingredient lookup</h2>
                <ol class="list-decimal pl-6 my-4">
                  <li>Open <router-link to="/geia">Gene Expression Analysis</router-link>, choose human, and search for B2M.</li>
                  <li>In the full research snapshot, B2M maps to PubChem CIDs 2153 and 23978. Inspect the matched CID in each herb row. The two identifiers match 40 source records. A mapping describes shared ingredient evidence and does not establish therapeutic efficacy.</li>
                  <li>Open the <router-link to="/neo4j">knowledge graph</router-link>, choose gene and search for B2M. Inspect the stored subject, relation, object and source sentence. Follow the PMID to read the original report.</li>
                </ol>
                <h3 class="font-semibold text-blueGray-700">Comparing human blood cohorts</h3>
                <p class="my-2">PRJEB40032 includes PBMC samples collected during and between attacks. PRJEB67312 used whole blood at two time points in 52 participants. Legacy file names retain the original PBMC label. Interpret each effect within its tissue, time point and contrast.</p>
                <p><a href="https://www.ncbi.nlm.nih.gov/bioproject/PRJEB40032">PRJEB40032 project record</a> · <a href="https://doi.org/10.1186/s10194-025-02033-z">PRJEB67312 study</a></p>
                <h3 class="font-semibold text-blueGray-700 mt-4">Follow one candidate across evidence sources</h3>
                <p class="my-2">Search for S100B under human genes. Its migraine-to-control log2 fold changes are +0.229 in PRJEB40032, +0.654 in PRJEB67312 and +1.618 in PRJNA1163973. A pediatric acute headache study measured S100β. The age group, analyte and clinical setting differ from the RNA studies. For contrast, TNF changes direction across these same cohorts (+3.584, +0.083 and −3.636).</p>
                <p class="my-2">S100B did not meet the adjusted P &lt; 0.05 threshold in any of the three cohorts. In an additional donor-level PBMC analysis (GSE269117; five donors in each group after QC), S100B had the same direction, with an exact two-sided permutation P of 0.246. These results support exploratory follow-up.</p>
                <p><a href="https://pubmed.ncbi.nlm.nih.gov/16324163/">Pediatric S100β study</a></p>
                <p class="my-2">OLR1 also has positive effects across all three cohorts. Inspect the cited paper on the graph edge. It reports PON1 and oxidized LDL rather than an OLR1 measurement. This difference changes which candidate has direct literature support.</p>
                <p><a href="https://pubmed.ncbi.nlm.nih.gov/21755523/">OLR1 evidence review</a></p>
                <h3 class="font-semibold text-blueGray-700 mt-4">Trace a medicinal plant to a measured ingredient</h3>
                <p class="my-2">A separate ingredient lookup links S100B to CID 160254 (cryptotanshinone), which also occurs in the Dan Shen (<i>Salvia miltiorrhiza</i>) record. Each step is a database mapping. An experiment would be needed to establish a target interaction.</p>
                <p><a href="https://pubchem.ncbi.nlm.nih.gov/compound/160254">Cryptotanshinone identifier</a></p>
                <p class="my-2">The herb mapping for Tian Ma (天麻, <i>Gastrodia elata</i>) includes gastrodin, PubChem CID 115067. A pharmacokinetic study measured gastrodin after administration of a multi-ingredient capsule in rats. The measurements describe compound exposure in that experiment.</p>
                <p><a href="https://pubchem.ncbi.nlm.nih.gov/compound/115067">Gastrodin identifier</a> · <a href="https://pubmed.ncbi.nlm.nih.gov/28841268/">Original pharmacokinetic study</a></p>
                <ReleaseInfo />
              </section>
            </div>
          </div>
        </div>
      </section>
    </main>
    <footer-component/>
  </div>
</template>
