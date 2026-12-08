<script setup>
import ReleaseInfo from "@/components/ReleaseInfo.vue";
import IndexNavbar from "@/components/Navbars/IndexNavbar.vue";
import FooterComponent from "@/components/Footers/Footer.vue";
import DATABASE from "@/assets/pic/DATABASE.png";

const features = [
  {
    icon: "fas fa-dna",
    color: "text-teal-500",
    bg: "bg-teal-50",
    title: "Multi-Species Genomics",
    text: "Aggregated gene expression data from human, mouse, and rat studies, supporting the investigation of gene-level changes across species and experimental conditions.",
  },
  {
    icon: "fas fa-leaf",
    color: "text-emerald-500",
    bg: "bg-emerald-50",
    title: "TCM Annotations",
    text: "Traditional Chinese medicine–related gene annotations powered by BATMAN-TCM, connecting herbal compounds with candidate migraine-associated gene targets.",
  },
  {
    icon: "fas fa-project-diagram",
    color: "text-cyan-500",
    bg: "bg-cyan-50",
    title: "Knowledge Graph",
    text: "A literature-derived biomedical knowledge graph capturing relationships among genes, drugs, symptoms, and other entities — with direct access to the underlying literature.",
  },
];

const stats = [
  {value: "3", label: "Species"},
  {value: "TCM", label: "Herbal Annotations"},
  {value: "KG", label: "Literature-Backed"},
];
</script>

<template>
  <div class="bg-gradient-to-b from-white via-teal-50/40 to-white min-h-screen">
    <index-navbar/>

    <!-- Hero -->
    <section class="relative pt-32 pb-20 overflow-hidden">
      <!-- 装饰背景 -->
      <div class="absolute top-0 right-0 -mr-32 -mt-32 w-96 h-96 rounded-full bg-teal-100/50 blur-3xl pointer-events-none"></div>
      <div class="absolute bottom-0 left-0 -ml-32 -mb-32 w-96 h-96 rounded-full bg-cyan-100/50 blur-3xl pointer-events-none"></div>

      <div class="container mx-auto flex flex-wrap items-center px-6 md:px-12 relative">
        <!-- 左侧文本 -->
        <div class="w-full lg:w-6/12 xl:w-5/12 mb-12 lg:mb-0">
          <span class="inline-flex items-center px-3 py-1 rounded-full text-xs font-semibold bg-teal-100 text-teal-700 uppercase tracking-wide">
            <i class="fas fa-database mr-2"></i> Multi-species migraine genomics
          </span>

          <h1 class="font-bold text-4xl md:text-5xl text-blueGray-800 mt-5 leading-tight">
            Explore migraine mechanisms
            <span class="text-transparent bg-clip-text bg-gradient-to-r from-teal-500 to-cyan-600">across species</span>
          </h1>

          <p class="text-blueGray-500 text-lg leading-relaxed mt-5">
            MigraineNexus integrates multi-species genomic data, traditional Chinese medicine annotations,
            and a literature-backed knowledge graph to accelerate the discovery of migraine mechanisms
            and molecular targets.
          </p>

          <div class="flex flex-wrap mt-8 gap-3">
            <router-link to="/geia">
              <button
                  class="bg-teal-500 text-white active:bg-teal-600 text-sm font-bold uppercase px-6 py-3 rounded-lg shadow-lg hover:shadow-xl hover:bg-teal-600 outline-none focus:outline-none ease-linear transition-all duration-200"
                  type="button"
              >
                <i class="fas fa-chart-line mr-2"></i> Gene Expression Analysis
              </button>
            </router-link>
            <router-link to="/neo4j">
              <button
                  class="bg-white text-teal-600 border border-teal-200 active:bg-teal-50 text-sm font-bold uppercase px-6 py-3 rounded-lg shadow hover:shadow-lg hover:bg-teal-50 outline-none focus:outline-none ease-linear transition-all duration-200"
                  type="button"
              >
                <i class="fas fa-project-diagram mr-2"></i> Knowledge Graph
              </button>
            </router-link>
          </div>

          <!-- 数据亮点 -->
          <!-- <div class="flex flex-wrap mt-10 gap-8">
            <div v-for="s in stats" :key="s.label" class="flex items-center">
              <div class="text-2xl font-bold text-blueGray-800 mr-2">{{ s.value }}</div>
              <div class="text-sm text-blueGray-400 uppercase font-semibold tracking-wide">{{ s.label }}</div>
            </div>
          </div> -->
        </div>

        <!-- 右侧图片 -->
        <div class="w-full lg:w-6/12 xl:w-7/12 flex justify-center">
          <div class="relative">
            <div class="absolute inset-0 bg-gradient-to-tr from-teal-200/40 to-cyan-200/40 rounded-3xl blur-2xl transform scale-95 pointer-events-none"></div>
            <img
                :src="DATABASE"
                alt="MigraineNexus Database"
                class="relative rounded-3xl shadow-2xl ring-1 ring-blueGray-100 max-w-md lg:max-w-lg xl:max-w-2xl transition-transform duration-500 hover:scale-105"
            />
          </div>
        </div>
      </div>
    </section>

    <!-- 功能亮点 -->
    <section class="py-16">
      <div class="container mx-auto px-6 md:px-12">
        <div class="text-center mb-12">
          <h2 class="font-bold text-3xl text-blueGray-800">What MigraineNexus offers</h2>
          <p class="text-blueGray-400 mt-3">An integrative platform bridging Western and traditional medicine insights.</p>
        </div>

        <div class="flex flex-wrap -mx-4">
          <div v-for="f in features" :key="f.title" class="w-full md:w-4/12 px-4 mb-8">
            <div class="bg-white rounded-2xl shadow-lg hover:shadow-xl transition-shadow duration-300 p-8 h-full border border-blueGray-50">
              <div :class="[f.bg, 'w-14 h-14 rounded-xl flex items-center justify-center mb-5']">
                <i :class="[f.icon, f.color, 'text-2xl']"></i>
              </div>
              <h3 class="font-bold text-lg text-blueGray-700 mb-3">{{ f.title }}</h3>
              <p class="text-blueGray-500 text-sm leading-relaxed">{{ f.text }}</p>
            </div>
          </div>
        </div>
      </div>
    </section>

    <!-- 详细介绍 -->
    <section class="pb-20">
      <div class="container mx-auto px-6 md:px-12">
        <div class="bg-white/80 backdrop-blur rounded-2xl shadow-lg border border-blueGray-50 p-8 md:p-10">
          <h2 class="font-bold text-2xl text-blueGray-800 mb-6 flex items-center">
            <span class="w-1 h-6 bg-gradient-to-b from-teal-400 to-cyan-500 rounded-full mr-3"></span>
            About MigraineNexus
          </h2>
          <ReleaseInfo />
          <p class="text-blueGray-600 text-base leading-relaxed text-justify">
            <span class="font-semibold">MigraineNexus</span> is a comprehensive database that integrates migraine-related multi-species genomic data to facilitate the exploration of migraine mechanisms and the identification of potential molecular targets. By aggregating gene expression data from human, mouse, and rat studies, it supports the investigation of gene-level changes across species and experimental conditions. The platform provides an intuitive gene expression analysis tool, allowing users to search for genes of interest, retrieve detailed annotations, and access linked resources such as GeneCards and NCBI for further reference.
            <br><br>
            A distinguishing feature of MigraineNexus is its incorporation of traditional Chinese medicine (TCM)–related gene annotations, leveraging the BATMAN-TCM database to connect herbal compounds with candidate migraine-associated gene targets. In parallel, MigraineNexus builds a literature-derived biomedical knowledge graph that captures and visualizes complex relationships among genes, drugs, symptoms, and other relevant entities in migraine research. This graph supports entity-based searches and offers direct access to underlying literature for contextual validation.
            <br><br>
            Our goal is to provide a user-friendly interface and integrative platform for migraine-related genomic analysis, with expanded insights from both Western and traditional medicine. Through harmonized data integration, interactive modules, and literature-backed knowledge mapping, MigraineNexus serves as a centralized resource to support both scientific research and clinical exploration in the field of migraine.
          </p>
        </div>
      </div>
    </section>

    <footer-component/>
  </div>
</template>
