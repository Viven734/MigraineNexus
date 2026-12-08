<script setup>
import ReleaseInfo from "@/components/ReleaseInfo.vue";
import IndexNavbar from "@/components/Navbars/IndexNavbar.vue";
import FooterComponent from "@/components/Footers/Footer.vue";
import {ElLoading, ElMessage} from "element-plus";
import {inject} from 'vue'

const $axios = inject('$axios')

const datasets = [
  {
    key: 'Expression',
    icon: 'fas fa-table',
    title: 'Gene Expression Matrix',
    description: 'Gene expression quantification matrix across all collected migraine-related projects and samples.'
  },
  {
    key: 'Node',
    icon: 'fas fa-cubes',
    title: 'Knowledge Graph Node Data',
    description: 'All entity nodes (genes, herbs, diseases, compounds, etc.) in the knowledge graph.'
  },
  {
    key: 'Relationship',
    icon: 'fas fa-project-diagram',
    title: 'Knowledge Graph Relationship Data',
    description: 'Literature-derived relationships between entities, with PMID evidence and context.'
  },
  {
    key: 'Diff',
    icon: 'fas fa-chart-line',
    title: 'Differential Analysis',
    description: 'Results of differential gene expression analyses across projects and comparison conditions.'
  },
]

function download(filename) {
  const loadingInstance = ElLoading.service({
    fullscreen: true,
    text: 'Preparing download...',
    background: 'rgba(0, 0, 0, 0.7)',
    lock: true
  })
  $axios({
    url: `/api/download`,
    method: 'post',
    params: {
      file: filename,
    },
    responseType: 'blob' // 表明返回服务器返回的数据类型
  }).then(resp => {
    loadingInstance.close()
    var res = JSON.parse(JSON.stringify(resp.headers))
    if (res['content-type'] === 'application/zip') {
      let url = window.URL.createObjectURL(new Blob([resp.data], {type: "application/zip;charset=utf-8"}));
      const link = document.createElement("a");
      link.href = url
      link.download = filename + '.zip'
      document.body.appendChild(link)
      link.click()
      document.body.removeChild(link)
      window.URL.revokeObjectURL(url)
    } else {
      ElMessage({
        dangerouslyUseHTMLString: true,
        showClose: true,
        message: '<p>Sorry, some samples are missing corresponding data.</p>',
        type: 'error',
        center: true,
      })
    }
  }).catch(() => {
    loadingInstance.close()
    ElMessage.error('Download failed, please try again later.')
  })
}
</script>
<template>
  <div>
    <IndexNavbar/>
    <main class="profile-page">
      <!-- 顶部横幅 -->
      <section class="relative block h-500-px">
        <div
            class="absolute top-0 w-full h-full bg-center bg-cover"
            style="
            background-image: url('https://images.unsplash.com/photo-1454165804606-c3d57bc86b40?ixlib=rb-1.2.1&auto=format&fit=crop&w=2710&q=80');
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
              Download
            </h1>
            <p class="mt-4 text-lg text-blueGray-200">
              Download datasets from MigraineNexus for your own research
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

      <!-- 下载卡片 -->
      <section class="relative py-16 bg-blueGray-200">
        <div class="container mx-auto px-4">
          <div
              class="relative flex flex-col min-w-0 break-words bg-white w-full mb-6 shadow-xl rounded-lg -mt-64"
          >
            <div class="px-6 py-10">
              <div class="flex flex-wrap justify-center">
                <div
                    v-for="item in datasets"
                    :key="item.key"
                    class="w-full md:w-6/12 lg:w-6/12 px-4 mb-8"
                >
                  <div
                      class="h-full flex flex-col rounded-lg border border-blueGray-200 p-6 text-center shadow-sm hover:shadow-lg transition-all duration-150">
                    <span
                        class="inline-flex items-center justify-center w-14 h-14 rounded-full bg-emerald-100 text-emerald-500 text-2xl mx-auto mb-4">
                      <i :class="item.icon"></i>
                    </span>
                    <h3 class="text-xl font-semibold text-blueGray-700 mb-2">
                      {{ item.title }}
                    </h3>
                    <p class="text-sm text-blueGray-500 leading-relaxed mb-6 flex-grow">
                      {{ item.description }}
                    </p>
                    <div>
                      <button
                          class="bg-emerald-500 text-white active:bg-emerald-600 font-bold uppercase text-sm px-6 py-3 rounded-lg shadow hover:shadow-lg outline-none focus:outline-none ease-linear transition-all duration-150"
                          type="button"
                          @click="download(item.key)">
                        <i class="fas fa-download mr-2"></i>Download
                      </button>
                    </div>
                  </div>
                </div>
              </div>
              <ReleaseInfo />
              <p class="text-center text-xs text-blueGray-400 mt-2">
                All files are packaged as ZIP archives. Please cite MigraineNexus when using these data in your research.
              </p>
            </div>
          </div>
        </div>
      </section>
    </main>
    <footer-component/>
  </div>
</template>
