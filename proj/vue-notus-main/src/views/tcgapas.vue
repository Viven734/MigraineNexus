<script setup>
import IndexNavbar from "@/components/Navbars/IndexNavbar.vue";
import FooterComponent from "@/components/Footers/Footer.vue";
import {ref, inject, nextTick, onBeforeUnmount} from "vue";
import {ElLoading, ElMessage} from "element-plus";


import Plotly from 'plotly.js-dist'

const plot = ref(null)
const plot1 = ref(null)

const logExpression = value => value == null ? null : Math.log1p(value)

const drawGroupedBoxPlot = (data) => {
  if (!data.data || data.data.length === 0) {
    Plotly.newPlot(plot.value, [], {title: `No data found for ${data.gene}`})
    return
  }

  // ✅ 所有项目
  const allProjects = [...new Set(data.data.map(d => d.project))]

  // ✅ 只保留组别数量为 2 的项目
  const validProjects = allProjects.filter(project => {
    const groupsInProject = [...new Set(data.data.filter(d => d.project === project).map(d => d.group))]
    return groupsInProject.length === 2
  })

  // 如果没有符合条件的项目
  if (validProjects.length === 0) {
    Plotly.newPlot(plot.value, [], {title: `No projects with exactly two groups found for ${data.gene}`})
    return
  }

  // ✅ 获取所有可能的组（用于图例顺序）
  const groups = [...new Set(data.data.map(d => d.group))]

  // ✅ 为每个 group 创建 trace
  const traces = groups.map(group => {
    const y = []
    const x = []
    const texts = []

    validProjects.forEach(project => {
      const entry = data.data.find(d => d.project === project && d.group === group)
      if (entry) {
        const logValues = entry.values.map(logExpression)
        y.push(...logValues)
        x.push(...Array(logValues.length).fill(project))
        texts.push(...entry.samples)
      }
    })

    if (y.length === 0) return null  // 跳过空组

    return {
      y,
      x,
      text: texts,
      name: group,
      type: 'box',
      boxpoints: 'all',
      jitter: 0.6,
      pointpos: 0,
      boxwidth: 0.95,
      whiskerwidth: 0.3,
      hovertemplate:
          `<b>%{text}</b><br>` +
          `log₁₊(Expression): %{y:.2f}<br>` +
          `Project: %{x}<br>` +
          `Group: ${group}<extra></extra>`,
      marker: {size: 8, opacity: 0.7},
      line: {width: 3}
    }
  }).filter(Boolean) // 去除 null

  const layout = {
    title: {
      text: `${data.gene} Expression Comparison (log₁₊ scale)`,
      font: {size: 26}
    },
    yaxis: {
      title: {text: 'log₁₊(Expression Level)', font: {size: 18}},
      tickfont: {size: 16}
    },
    xaxis: {
      title: {text: ''},
      tickfont: {size: 16},
      tickangle: 0
    },
    legend: {
      title: {text: 'Group', font: {size: 16}},
      font: {size: 14}
    },
    boxmode: 'group',
    boxgap: 0.15,
    boxgroupgap: 0.05,
    margin: {t: 80, b: 100, l: 100, r: 40},
    plot_bgcolor: '#fff',
    paper_bgcolor: '#fff',
    font: {size: 16}
  }

  Plotly.newPlot(plot.value, traces, layout, {responsive: true})
}
const drawGroupedBoxPlot1 = (data) => {
  if (!data.data || data.data.length === 0) {
    Plotly.newPlot(plot1.value, [], {title: `No data found for ${data.gene}`})
    return
  }

  // 所有项目
  const allProjects = [...new Set(data.data.map(d => d.project))]

  // ✅ 只保留组别数量大于 2 的项目
  const validProjects = allProjects.filter(project => {
    const groupsInProject = [...new Set(data.data.filter(d => d.project === project).map(d => d.group))]
    return groupsInProject.length > 2
  })

  if (validProjects.length === 0) {
    Plotly.newPlot(plot1.value, [], {title: `No projects with more than two groups found for ${data.gene}`})
    return
  }

  const traces = []

  // ✅ 针对每个项目，取出 Control 组与其它组分别绘图
  validProjects.forEach(project => {
    const projectData = data.data.filter(d => d.project === project)
    const controlEntry = projectData.find(d => d.group.toLowerCase() === 'control')

    if (!controlEntry) return // 若没有 Control 组则跳过该项目

    const controlLogValues = controlEntry.values.map(logExpression)
    const controlSamples = controlEntry.samples

    // 找到除了 Control 的所有其它组
    const otherGroups = projectData.filter(d => d.group.toLowerCase() !== 'control')

    otherGroups.forEach(groupEntry => {
      const groupName = groupEntry.group
      const groupName1 = groupName.replace(/^Migraine-stimulus-/i, '')
      const groupLogValues = groupEntry.values.map(logExpression)
      const groupSamples = groupEntry.samples

      // ✅ 两个箱子：Control vs 该组（去掉项目名）
      const xLabel = `Control vs ${groupName1}`

      traces.push({
        y: [...controlLogValues],
        x: Array(controlLogValues.length).fill(xLabel),
        text: controlSamples,
        name: 'Control',
        type: 'box',
        boxpoints: 'all',
        jitter: 0.6,
        pointpos: 0,
        boxwidth: 0.95,
        whiskerwidth: 0.3,
        hovertemplate:
            `<b>%{text}</b><br>` +
            `log₁₊(Expression): %{y:.2f}<br>` +
            `Group: Control<extra></extra>`,
        marker: {size: 8, opacity: 0.7},
        line: {width: 3}
      })

      traces.push({
        y: [...groupLogValues],
        x: Array(groupLogValues.length).fill(xLabel),
        text: groupSamples,
        name: groupName,
        type: 'box',
        boxpoints: 'all',
        jitter: 0.6,
        pointpos: 0,
        boxwidth: 0.95,
        whiskerwidth: 0.3,
        hovertemplate:
            `<b>%{text}</b><br>` +
            `log₁₊(Expression): %{y:.2f}<br>` +
            `Group: ${groupName}<extra></extra>`,
        marker: {size: 8, opacity: 0.7},
        line: {width: 3}
      })
    })
  })

  if (traces.length === 0) {
    Plotly.newPlot(plot1.value, [], {title: `No valid Control comparisons found for ${data.gene}`})
    return
  }

  const layout = {
    title: {
      text: `${data.gene} Expression Comparison (log₁₊ scale)`,
      font: {size: 24}
    },
    yaxis: {
      title: {text: 'log₁₊(Expression Level)', font: {size: 18}},
      tickfont: {size: 16}
    },
    xaxis: {
      title: {text: ''},
      tickfont: {size: 16},
      tickangle: 0   // ✅ 不倾斜
    },
    legend: {
      title: {text: 'Group', font: {size: 16}},
      font: {size: 14}
    },
    boxmode: 'group',
    boxgap: 0.25,
    boxgroupgap: 0.05,
    margin: {t: 80, b: 120, l: 100, r: 40},
    plot_bgcolor: '#fff',
    paper_bgcolor: '#fff',
    font: {size: 16}
  }

  Plotly.newPlot(plot1.value, traces, layout, {responsive: true})
}
const drawGroupedBoxPlot2 = (data) => {
  const plotEl = plot.value  // ✅ 取出DOM引用

  if (!data.data || data.data.length === 0) {
    // ✅ 清除图像 + 移除空白
    Plotly.purge(plotEl)
    plotEl.innerHTML = ''
    plotEl.style.height = '0'
    return
  }

  // ✅ 找出仅有两个条件的项目
  const projectGroupsMap = {}
  data.data.forEach(d => {
    if (!projectGroupsMap[d.project]) projectGroupsMap[d.project] = new Set()
    projectGroupsMap[d.project].add(d.group)
  })

  const validProjects = Object.entries(projectGroupsMap)
    .filter(([_, groups]) => groups.size === 2)
    .map(([project]) => project)

  if (validProjects.length === 0) {
    // ✅ 清除图像 + 移除空白
    Plotly.purge(plotEl)
    plotEl.innerHTML = ''
    plotEl.style.height = '0'
    return
  }

  // ✅ 若有数据则恢复容器高度
  plotEl.style.height = '600px'

  const filteredData = data.data.filter(d => validProjects.includes(d.project))
  const groups = [...new Set(filteredData.map(d => d.group))]

  const traces = groups.map(group => {
    const y = []
    const x = []
    const texts = []

    validProjects.forEach(project => {
      const entry = filteredData.find(d => d.project === project && d.group === group)
      if (entry) {
        const logValues = entry.values.map(logExpression)
        y.push(...logValues)
        x.push(...Array(logValues.length).fill(project))
        texts.push(...entry.samples)
      }
    })

    return {
      y,
      x,
      text: texts,
      name: group,
      type: 'box',
      boxpoints: 'all',
      jitter: 0.6,
      pointpos: 0,
      boxwidth: 0.9,
      whiskerwidth: 0.3,
      hovertemplate:
        `<b>%{text}</b><br>` +
        `log₁₊(Expression): %{y:.2f}<br>` +
        `Project: %{x}<br>` +
        `Group: ${group}<extra></extra>`,
      marker: { size: 9, opacity: 0.7 },
      line: { width: 3 }
    }
  })

  const layout = {
    title: {
      text: `${data.gene} Expression Comparison (log₁₊ scale)`,
      font: { size: 26 }
    },
    yaxis: {
      title: { text: 'log₁₊(Expression Level)', font: { size: 18 } },
      tickfont: { size: 16 }
    },
    xaxis: {
      title: { text: '' },
      tickfont: { size: 16 },
      tickangle: 0
    },
    legend: {
      title: { text: 'Group', font: { size: 16 } },
      font: { size: 14 }
    },
    boxmode: 'group',
    boxgap: 0.1,
    boxgroupgap: 0.05,
    margin: { t: 80, b: 100, l: 100, r: 40 },
    plot_bgcolor: '#fff',
    paper_bgcolor: '#fff',
    font: { size: 16 }
  }

  Plotly.newPlot(plotEl, traces, layout, { responsive: true })
}
const drawGroupedBoxPlot3 = (data) => {
  if (!data.data || data.data.length === 0) {
    Plotly.newPlot(plot1.value, [], { title: `No data found for ${data.gene}` })
    return
  }

  // ✅ 先筛选出组别数量大于 2 的项目
  const allProjects = [...new Set(data.data.map(d => d.project))]
  const validProjects = allProjects.filter(project => {
    const groupsInProject = [...new Set(data.data.filter(d => d.project === project).map(d => d.group))]
    return groupsInProject.length > 2
  })

  if (validProjects.length === 0) {
    Plotly.newPlot(plot1.value, [], { title: `No projects with more than two groups found for ${data.gene}` })
    return
  }

  // ✅ 只保留这些项目对应的数据
  const filteredData = data.data.filter(d => validProjects.includes(d.project))

  const projects = [...new Set(filteredData.map(d => d.project))]
  const groups = [...new Set(filteredData.map(d => d.group))]

  const traces = groups.map(group => {
    const y = []
    const x = []
    const texts = []

    projects.forEach(project => {
      const entry = filteredData.find(d => d.project === project && d.group === group)
      if (entry) {
        const logValues = entry.values.map(logExpression)
        y.push(...logValues)
        x.push(...Array(logValues.length).fill(project))
        texts.push(...entry.samples)
      }
    })

    return {
      y,
      x,
      text: texts,
      name: group,
      type: 'box',
      boxpoints: 'all',
      jitter: 0.6,
      pointpos: 0,
      boxwidth: 1,           // ✅ 最大化箱体宽度
      whiskerwidth: 0.3,
      hovertemplate:
        `<b>%{text}</b><br>` +
        `log₁₊(Expression): %{y:.2f}<br>` +
        `Project: %{x}<br>` +
        `Group: ${group}<extra></extra>`,
      marker: { size: 9, opacity: 0.7 }, // ✅ 更大、更柔和的散点
      line: { width: 3 }
    }
  })

  const layout = {
    title: {
      text: `${data.gene} Expression Comparison (log₁₊ scale)`,
      font: { size: 26 }
    },
    yaxis: {
      title: { text: 'log₁₊(Expression Level)', font: { size: 18 } },
      tickfont: { size: 16 }
    },
    xaxis: {
      title: { text: '' },
      tickfont: { size: 16 },
      tickangle: 0
    },
    legend: {
      title: { text: 'Group', font: { size: 16 } },
      font: { size: 14 }
    },
    boxmode: 'group',
    boxgap: 0.1,
    boxgroupgap: 0.05,
    margin: { t: 80, b: 100, l: 100, r: 40 },
    plot_bgcolor: '#fff',
    paper_bgcolor: '#fff',
    font: { size: 16 }
  }

  Plotly.newPlot(plot1.value, traces, layout, { responsive: true })
}





const species = ref('human')
const genesymbol = ref('')
const ensembl = ref('')
const summary = ref('')
const alias = ref('')
const description = ref('')
const gene = ref('B2M')
const compoundIds = ref([])
const resultSpecies = ref('human')
const searchStatus = ref('')
let generation = 0
let activeLoading = null

const istableshow = ref(false)
const noDataTip = ref(false)
//表格数据
let expressionList = ref([])
let herbList = ref([])
//分页器

// 默认显示第几页
const currentPage = ref(1)
// 个数选择器（可修改）
let pageSizes = [5, 20, 50, 100, 200, 300, 400]
// 默认每页显示的条数（可修改）
const PageSize = ref(5)
//axios请求

const $axios = inject('$axios')


// 显示第几页
function handleCurrentChange(val) {
  // 改变默认的页数
  currentPage.value = val
}

function handleSizeChange(val) {
  // 改变每页显示的条数
  PageSize.value = val
  // 注意：在改变每页显示的条数时，要将页码显示到第一页
  currentPage.value = 1
}

function clearResults() {
  generation++
  if (activeLoading) activeLoading.close()
  activeLoading = null
  istableshow.value = false
  searchStatus.value = ''
  noDataTip.value = false
  currentPage.value = 1
  expressionList.value = []
  herbList.value = []
  compoundIds.value = []
  genesymbol.value = ensembl.value = alias.value = description.value = summary.value = ''
}

function cancel() {
  gene.value = ''
  clearResults()
}

onBeforeUnmount(clearResults)

async function getRows(endpoint, params) {
  const {data} = await $axios.get('/api/' + endpoint, {params})
  if (data.respCode !== '000000' || !Array.isArray(data.list)) {
    throw new Error('Data service unavailable')
  }
  return data.list
}

async function searchExpression() {
  clearResults()
  const symbol = gene.value.trim()
  const selectedSpecies = species.value
  const request = generation
  if (!symbol) {
    searchStatus.value = 'Enter a gene symbol to search.'
    return
  }
  activeLoading = ElLoading.service({fullscreen: true, text: 'Loading', lock: true})
  try {
    const params = {gene: symbol}
    const [diff, annotation, compounds, boxplot] = await Promise.all([
      getRows(selectedSpecies + '_search', params),
      getRows(selectedSpecies + '_gene_search', params),
      selectedSpecies === 'human' ? getRows('gene_cid_search', params) : [],
      $axios.get('/api/gene_expression_boxplot', {params: {...params, species: selectedSpecies}})
    ])
    if (!Array.isArray(boxplot.data.data)) throw new Error('Expression service unavailable')
    if (request !== generation) return
    const ids = [...new Set(compounds.flatMap(row => (row.fields.cid || '').split('|'))
      .map(id => id.trim()).filter(id => /^[1-9][0-9]*$/.test(id)))]
    const herbs = ids.length ? await getRows('herb_cid_search', {ingredients: ids.join('|')}) : []
    if (request !== generation) return
    if (!diff.length && !annotation.length && !ids.length && !boxplot.data.data.length) {
      searchStatus.value = 'No records found for ' + symbol + ' in ' + selectedSpecies + '.'
      return
    }
    resultSpecies.value = selectedSpecies
    expressionList.value = diff
    noDataTip.value = !diff.length
    const metadata = annotation[0] ? annotation[0].fields : {}
    genesymbol.value = diff.length ? diff[0].fields.genesymbol : symbol
    ensembl.value = diff.length ? diff[0].pk : ''
    description.value = metadata.description || 'Unavailable'
    summary.value = metadata.summary || 'Unavailable'
    alias.value = metadata.alias || 'Unavailable'
    compoundIds.value = ids
    herbList.value = herbs
    istableshow.value = true
    await nextTick()
    if (request !== generation) return
    if (selectedSpecies === 'human') {
      drawGroupedBoxPlot(boxplot.data)
      drawGroupedBoxPlot1(boxplot.data)
    } else {
      drawGroupedBoxPlot2(boxplot.data)
      drawGroupedBoxPlot3(boxplot.data)
    }
  } catch (error) {
    if (request !== generation) return
    istableshow.value = false
    searchStatus.value = error.response?.status === 429
      ? 'Request limit reached. Please try again later.'
      : 'The search service is temporarily unavailable. Please try again.'
    ElMessage.error(searchStatus.value)
  } finally {
    if (request === generation && activeLoading) {
      activeLoading.close()
      activeLoading = null
    }
  }
}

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
            background-image: url('https://images.unsplash.com/photo-1530026405186-ed1f139313f8?ixlib=rb-1.2.1&auto=format&fit=crop&w=2710&q=80');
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
              Gene Expression Interactive Analysis
            </h1>
            <p class="mt-4 text-lg text-blueGray-200">
              Explore gene expression profiles across human, mouse and rat datasets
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

      <!-- 主体卡片 -->
      <section class="relative py-16 bg-blueGray-200">
        <div class="container mx-auto px-4">
          <div
              class="relative flex flex-col min-w-0 break-words bg-white w-full mb-6 shadow-xl rounded-lg -mt-64"
          >
            <div class="px-6 py-10">
              <!-- 搜索区域 -->
              <div class="w-full lg:w-9/12 mx-auto">
                <div class="flex flex-wrap items-stretch justify-center gap-3">
                  <div class="relative">
                    <span
                        class="absolute inset-y-0 left-0 flex items-center pl-3 text-blueGray-400 pointer-events-none">
                      <i class="fas fa-dna"></i>
                    </span>
                    <select
                        v-model="species"
                        @change="clearResults"
                        class="h-12 pl-9 pr-8 rounded-lg border border-blueGray-300 bg-white text-blueGray-700 text-sm font-semibold shadow-sm focus:outline-none focus:ring-2 focus:ring-emerald-400 focus:border-emerald-400 transition-all cursor-pointer"
                    >
                      <option value="human">human</option>
                      <option value="mouse">mouse</option>
                      <option value="rat">rat</option>
                    </select>
                  </div>
                  <div class="relative flex-grow" style="min-width: 260px;">
                    <span
                        class="absolute inset-y-0 left-0 flex items-center pl-3 text-blueGray-400 pointer-events-none">
                      <i class="fas fa-search"></i>
                    </span>
                    <input
                        v-model="gene"
                        type="text"
                        placeholder='Enter gene symbol, e.g., "B2M"'
                        class="w-full h-12 pl-9 pr-4 rounded-lg border border-blueGray-300 bg-white text-blueGray-700 text-sm shadow-sm placeholder-blueGray-400 focus:outline-none focus:ring-2 focus:ring-emerald-400 focus:border-emerald-400 transition-all"
                        @keyup.enter="searchExpression"
                    />
                  </div>
                  <div class="flex gap-2">
                    <button
                        class="h-12 bg-emerald-500 text-white active:bg-emerald-600 font-bold uppercase text-sm px-6 rounded-lg shadow hover:shadow-lg outline-none focus:outline-none ease-linear transition-all duration-150"
                        type="button"
                        @click="searchExpression">
                      <i class="fas fa-search mr-2"></i>Search
                    </button>
                    <button
                        class="h-12 bg-white text-blueGray-600 active:bg-blueGray-100 font-bold uppercase text-sm px-6 rounded-lg border border-blueGray-300 shadow-sm hover:shadow outline-none focus:outline-none ease-linear transition-all duration-150"
                        type="button"
                        @click="cancel">
                      <i class="fas fa-undo mr-2"></i>Reset
                    </button>
                  </div>
                </div>
                <p class="mt-3 text-center text-xs text-blueGray-400">
                  Enter the gene symbol used for the selected species.
                </p>
              </div>

              <!-- 图表区域 -->
              <div class="mt-8 rounded-lg border border-blueGray-200 overflow-hidden bg-white">
                <!-- 空状态 -->
                <div
                    v-if="!istableshow"
                    class="flex flex-col items-center justify-center text-blueGray-300"
                    style="height: 300px;"
                >
                  <i class="fas fa-chart-bar text-6xl mb-4"></i>
                  <p class="text-lg font-semibold text-blueGray-400">{{ searchStatus || 'No expression data loaded yet' }}</p>
                  <p v-if="!searchStatus" class="text-sm text-blueGray-300 mt-1">
                    Select a species and enter a gene symbol above to visualize expression boxplots.
                  </p>
                </div>
                <!-- 图 -->
                <div v-show="istableshow" class="gene-search">
                  <div ref="plot" style="width:100%; height:600px;"></div>
                  <div ref="plot1" style="width:100%; height:600px;"></div>
                </div>
              </div>
              <!-- 差异分析结果 -->
              <div v-if="istableshow" class="mt-10 w-full">
                <div class="flex items-center mb-4">
                  <div class="flex items-center">
                    <span class="inline-flex items-center justify-center w-8 h-8 rounded-full bg-emerald-100 text-emerald-500 mr-3">
                      <i class="fas fa-table"></i>
                    </span>
                    <h3 class="text-xl font-semibold text-blueGray-700">Differential Expression Results</h3>
                  </div>
                  <span class="ml-3 text-xs font-semibold px-2 py-1 rounded-full bg-blueGray-100 text-blueGray-500">
                    {{ expressionList.length }} records
                  </span>
                </div>
                <div class="bg-white rounded-lg border border-blueGray-200 shadow overflow-hidden">
                  <p class="px-3 py-2">The harmonized flag requires an adjusted P value below 0.05 and an absolute log2 fold change of at least 1.
                    NA means one or both values are unavailable or invalid. The original flag is retained from each source table.</p>
                  <table class="table table-striped table-sm align-middle"
                     style="text-align: center;table-layout:fixed;font-size:18px">
                <thead>
                <tr>
                  <th scope="col" style="width: 10%" class="pe-0 ps-0">Project</th>
                  <th scope="col" style="width: 20%" class="pe-0 ps-0">log2FoldChange</th>
                  <th scope="col" style="width: 20%" class="pe-0 ps-0">Pvalue</th>
                  <th scope="col" style="width: 20%" class="pe-0 ps-0">Padj</th>
                  <th scope="col" style="width: 20%" class="pe-0 ps-0">Group</th>
                  <th scope="col" style="width: 10%" class="pe-0 ps-0">Original flag</th>
                  <th scope="col" class="pe-0 ps-0">Harmonized flag</th>
                </tr>
                </thead>
                <tbody>
                <tr v-for="(item,index) in expressionList">
                  <td style="word-break:break-all; word-wrap:break-word; white-space:inherit">
                    <el-link type="primary"
                             :href="'https://www.ncbi.nlm.nih.gov/bioproject/?term='+item['fields'].project"
                             target="_blank">
                      {{ item['fields'].project }}
                    </el-link>
                  </td>
                  <td style="word-break:break-all; word-wrap:break-word; white-space:inherit">
                    {{ item['fields'].log2foldchange }}
                  </td>
                  <td style="word-break:break-all; word-wrap:break-word; white-space:inherit">
                    {{ item['fields'].pvalue }}
                  </td>
                  <td style="word-break:break-all; word-wrap:break-word; white-space:inherit">
                    {{ item['fields'].p_adj }}
                  </td>
                  <td style="word-break:break-all; word-wrap:break-word; white-space:inherit">
                    {{ (item['fields'].group || '').replace('_', ' VS ') }}
                  </td>
                  <td style="word-break:break-all; word-wrap:break-word; white-space:inherit">
                    {{ item['fields'].significance || 'NA' }}
                  </td>
                  <td>{{ item.fields.harmonized_significance }}</td>
                </tr>
                </tbody>
                  </table>
                </div>
                <div class="row justify-content-center" v-show="noDataTip">
                  <label style="text-align: center;font-size: 18px" class="mt-4">No data available in table</label>
                </div>
              </div>

              <!-- 基因信息卡片 -->
              <div v-if="istableshow" class="mt-10 w-full">
                <div class="flex items-center mb-4">
                  <div class="flex items-center">
                    <span class="inline-flex items-center justify-center w-8 h-8 rounded-full bg-emerald-100 text-emerald-500 mr-3">
                      <i class="fas fa-dna"></i>
                    </span>
                    <h3 class="text-xl font-semibold text-blueGray-700">Gene Information</h3>
                  </div>
                </div>
                <div class="gene-card my-4" style="
    border: 1px solid #e2e8f0;
    border-radius: 12px;
    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.06);
    overflow: hidden;
    position: relative;
    background: #ffffff;
">
                  <div class="card-content" style="padding: 25px;">
              <!-- 卡片内容保持不变 -->
              <div class="info-group" style="margin-bottom: 25px;">
                <div class="info-label" style="
                font-size: 20px;
                font-weight: 700;
                color: #1e40af;
                margin-bottom: 10px;
                display: flex;
                align-items: center;
            ">
                  <i class="fas fa-dna" style="margin-right: 12px; color: #3b82f6;"></i> Gene Symbol
                </div>
                <div class="info-value" style="
                font-size: 18px;
                font-weight: 600;
                color: #1f2937;
                background: #f9fafb;
                padding: 15px;
                border-radius: 10px;
                border-left: 4px solid #3b82f6;
            ">{{ genesymbol }}
                </div>
              </div>

              <div class="info-group" style="margin-bottom: 25px;">
                <div class="info-label" style="
          font-size: 20px;
          font-weight: 700;
          color: #1e40af;
          margin-bottom: 10px;
          display: flex;
          align-items: center;
      ">
                  <i class="fas fa-code" style="margin-right: 12px; color: #3b82f6;"></i> Ensembl ID
                </div>
                <div class="info-value" style="
          font-size: 18px;
          font-weight: 600;
          color: #1f2937;
          background: #f9fafb;
          padding: 15px;
          border-radius: 10px;
          border-left: 4px solid #3b82f6;
      ">{{ ensembl }}
                </div>
              </div>

              <div class="info-group" style="margin-bottom: 25px;">
                <div class="info-label" style="
          font-size: 20px;
          font-weight: 700;
          color: #1e40af;
          margin-bottom: 10px;
          display: flex;
          align-items: center;
      ">
                  <i class="fas fa-file-alt" style="margin-right: 12px; color: #3b82f6;"></i> Description
                </div>
                <div class="info-value" style="
          font-size: 18px;
          font-weight: 600;
          color: #1f2937;
          background: #f9fafb;
          padding: 15px;
          border-radius: 10px;
          border-left: 4px solid #3b82f6;
      ">{{ description }}
                </div>
              </div>

              <div class="info-group" style="margin-bottom: 25px;" v-if="resultSpecies === 'human'">
                <div class="info-label" style="
          font-size: 20px;
          font-weight: 700;
          color: #1e40af;
          margin-bottom: 10px;
          display: flex;
          align-items: center;
      ">
                  <i class="fas fa-tags" style="margin-right: 12px; color: #3b82f6;"></i> Alias
                </div>
                <div class="info-value" style="
          font-size: 18px;
          font-weight: 600;
          color: #1f2937;
          background: #f9fafb;
          padding: 15px;
          border-radius: 10px;
          border-left: 4px solid #3b82f6;
      ">{{ alias }}
                </div>
              </div>
              <div class="info-label" style="
          font-size: 20px;
          font-weight: 700;
          color: #1e40af;
          margin-bottom: 10px;
          display: flex;
          align-items: center;
      ">
                <i class="fas fa-flask" style="margin-right: 12px; color: #3b82f6;"></i> PubChem CID of Targeted
                Compounds
              </div>
              <div class="info-value" style="
  font-size: 18px;
  font-weight: 600;
  color: #1f2937;
  background: #f9fafb;
  padding: 15px;
  border-radius: 10px;
  border-left: 4px solid #3b82f6;
">
                <span v-if="!compoundIds.length">No compound mapping available.</span>
                <template v-for="(cidItem, index) in compoundIds" :key="cidItem">
                  <el-tooltip
                      placement="top"
                      :hide-after="100"
                      effect="light"
                  >
                    <template #content>
                      <img
                          :src="`https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/cid/${cidItem}/PNG`"
                          :alt="`Structure of CID ${cidItem}`"
                          style="width:200px; height:auto; border-radius:8px; border:1px solid #ccc;"
                          onerror="this.src='https://pubchem.ncbi.nlm.nih.gov/images/pubchem_logo.png'"
                      />
                    </template>

                    <a
                        :href="`https://pubchem.ncbi.nlm.nih.gov/compound/${cidItem}`"
                        target="_blank"
                        style="color: #3b82f6; text-decoration: none;"
                    >
                      {{ cidItem }}
                    </a>
                  </el-tooltip>

                  <span v-if="index < compoundIds.length - 1">, </span>
                </template>
              </div>


              <div class="info-group" style="margin-bottom: 25px;" v-if="resultSpecies === 'human'">
                <div class="info-label" style="
    font-size: 20px;
    font-weight: 700;
    color: #1e40af;
    margin-bottom: 10px;
    display: flex;
    align-items: center;
  ">
                  <i class="fas fa-leaf" style="margin-right: 12px; color: #3b82f6;"></i> Herb
                </div>

                <div class="herb-table-container" style="
    background: #fff;
    border-radius: 10px;
    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.08);
    overflow: hidden;
  ">
                  <p class="p-3">Herbs share a mapped ingredient with this gene through BATMAN-TCM. These records describe ingredient mappings.</p>
                  <p v-if="!herbList.length" class="p-3">No herb records share these compound identifiers.</p>
                  <table v-if="herbList.length" class="herb-table" style="
      width: 100%;
      border-collapse: collapse;
      font-size: 16px;
    ">
                    <thead>
                    <tr style="background: linear-gradient(to right, #3b82f6, #1e40af);">
                      <th style="
            padding: 15px;
            color: white;
            font-weight: 600;
            text-align: center;
            width: 20%;
          ">Pinyin.Name
                      </th>
                      <th style="
            padding: 15px;
            color: white;
            font-weight: 600;
            text-align: center;
            width: 20%;
          ">Chinese.Name
                      </th>
                      <th style="
            padding: 15px;
            color: white;
            font-weight: 600;
            text-align: center;
            width: 30%;
          ">English.Name
                      </th>
                      <th style="
            padding: 15px;
            color: white;
            font-weight: 600;
            text-align: center;
            width: 30%;
          ">Latin.Name
                      </th>
                      <th class="text-white p-2">Matched PubChem CIDs</th>
                      <th class="text-white p-2">Source</th>
                    </tr>
                    </thead>
                    <tbody>
                    <tr v-for="(item, index) in herbList.slice((currentPage-1)*PageSize, currentPage*PageSize)"
                        :key="index"
                        :style="{
              backgroundColor: index % 2 === 0 ? '#f8fafc' : '#ffffff'
            }">
                      <td style="
            padding: 15px;
            text-align: center;
            color: #1f2937;
            border-bottom: 1px solid #e5e7eb;
          ">
                        <a
                            href="http://bionet.ncpsb.org.cn/batman-tcm/#/search"
                            target="_blank"
                            style="color: #3b82f6; text-decoration: none;"
                        >
                          {{ item.pinyin }}
                        </a>
                      </td>
                      <td style="
            padding: 15px;
            text-align: center;
            color: #1f2937;
            border-bottom: 1px solid #e5e7eb;
          ">{{ item.chinese }}
                      </td>
                      <td style="
            padding: 15px;
            text-align: center;
            color: #1f2937;
            border-bottom: 1px solid #e5e7eb;
          ">{{ item.english }}
                      </td>
                      <td style="
            padding: 15px;
            text-align: center;
            color: #1f2937;
            font-style: italic;
            border-bottom: 1px solid #e5e7eb;
          ">{{ item.latin }}
                      </td>
                      <td class="p-2"><a v-for="id in item.matched_cids" :key="id" class="p-1 text-lightBlue-600"
                           :href="'https://pubchem.ncbi.nlm.nih.gov/compound/' + id" target="_blank" rel="noopener">{{ id }}</a></td>
                      <td class="p-2">{{ item.source }}</td>
                    </tr>
                    </tbody>
                  </table>

                  <el-pagination
                      class="el-pager mt-3"
                      style="
        --el-color-primary: #3b82f6;
        padding: 15px;
        background: #f9fafb;
        border-top: 1px solid #e5e7eb;
      "
                      background
                      @size-change="handleSizeChange"
                      @current-change="handleCurrentChange"
                      :current-page="currentPage"
                      :page-sizes="pageSizes"
                      :page-size="PageSize"
                      layout="total, sizes, prev, pager, next, jumper"
                      :total="herbList.length">
                  </el-pagination>
                </div>
              </div>

              <div class="info-group" style="margin-bottom: 25px;">
                <div class="info-label" style="
                font-size: 20px;
                font-weight: 700;
                color: #1e40af;
                margin-bottom: 10px;
                display: flex;
                align-items: center;
            ">
                  <i class="fas fa-book" style="margin-right: 12px; color: #3b82f6;"></i> Summary
                </div>
                <div class="info-value summary" style="
                font-size: 16px;
                line-height: 1.8;
                color: #374151;
                background: #eff6ff;
                padding: 20px;
                border-radius: 12px;
                border-left: 4px solid #3b82f6;
            ">{{ summary }}
                </div>
              </div>

              <div class="info-group">
                <div class="info-label" style="
                font-size: 18px;
                font-weight: 700;
                color: #1e40af;
                margin-bottom: 10px;
                display: flex;
                align-items: center;
            ">
                  <i class="fas fa-external-link-alt" style="margin-right: 10px; color: #3b82f6; font-size: 16px;"></i>
                  Lookup this gene in:
                </div>

                <div class="database-links" style="
                display: flex;
                flex-wrap: wrap;
                gap: 8px;
                justify-content: center;
            ">
                  <!-- GeneCard 按钮 -->
                  <a :href="'https://www.genecards.org/cgi-bin/carddisp.pl?gene='+genesymbol"
                     target="_blank"
                     class="database-btn"
                     style="
                    background-color: #64748b;
                    color: white;
                    border-radius: 6px;
                    padding: 6px 12px;
                    text-align: center;
                    text-decoration: none;
                    font-weight: 500;
                    font-size: 14px;
                    transition: all 0.2s;
                    min-width: 100px;
                    display: inline-block;
                ">GeneCard</a>

                  <!-- NCBI 按钮 -->
                  <a :href="'https://www.ncbi.nlm.nih.gov/gene/?term='+ensembl.split('.')[0]"
                     target="_blank"
                     class="database-btn"
                     style="
                    background-color: #64748b;
                    color: white;
                    border-radius: 6px;
                    padding: 6px 12px;
                    text-align: center;
                    text-decoration: none;
                    font-weight: 500;
                    font-size: 14px;
                    transition: all 0.2s;
                    min-width: 100px;
                ">NCBI</a>

                  <!-- Ensembl 按钮 -->
                  <a :href="'https://www.ensembl.org/Homo_sapiens/Gene/Summary?g='+genesymbol"
                     target="_blank"
                     class="database-btn"
                     style="
                    background-color: #64748b;
                    color: white;
                    border-radius: 6px;
                    padding: 6px 12px;
                    text-align: center;
                    text-decoration: none;
                    font-weight: 500;
                    font-size: 14px;
                    transition: all 0.2s;
                    min-width: 100px;
                ">Ensembl</a>

                  <!-- EBI 按钮 -->
                  <a :href="'http://www.ebi.ac.uk/gxa/query?geneQuery='+genesymbol"
                     target="_blank"
                     class="database-btn"
                     style="
                    background-color: #64748b;
                    color: white;
                    border-radius: 6px;
                    padding: 6px 12px;
                    text-align: center;
                    text-decoration: none;
                    font-weight: 500;
                    font-size: 14px;
                    transition: all 0.2s;
                    min-width: 100px;
                ">EBI</a>

                  <!-- OMIM 按钮 -->
                  <a :href="'https://omim.org/search/?search='+genesymbol"
                     target="_blank"
                     class="database-btn"
                     style="
                    background-color: #64748b;
                    color: white;
                    border-radius: 6px;
                    padding: 6px 12px;
                    text-align: center;
                    text-decoration: none;
                    font-weight: 500;
                    font-size: 14px;
                    transition: all 0.2s;
                    min-width: 100px;
                ">OMIM</a>

                  <!-- COSMIC 按钮 -->
                  <a :href="'https://cancer.sanger.ac.uk/cosmic/gene/analysis?ln='+genesymbol"
                     target="_blank"
                     class="database-btn"
                     style="
                    background-color: #64748b;
                    color: white;
                    border-radius: 6px;
                    padding: 6px 12px;
                    text-align: center;
                    text-decoration: none;
                    font-weight: 500;
                    font-size: 14px;
                    transition: all 0.2s;
                    min-width: 100px;
                ">COSMIC</a>

                  <!-- HPA 按钮 -->
                  <a :href="'http://www.proteinatlas.org/'+ensembl.split('.')[0]+'-'+genesymbol+'/tissue'"
                     target="_blank"
                     class="database-btn"
                     style="
                    background-color: #64748b;
                    color: white;
                    border-radius: 6px;
                    padding: 6px 12px;
                    text-align: center;
                    text-decoration: none;
                    font-weight: 500;
                    font-size: 14px;
                    transition: all 0.2s;
                    min-width: 100px;
                ">HPA</a>

                  <!-- DrugBank 按钮 -->
                  <a :href="'https://go.drugbank.com/unearth/q?searcher=bio_entities&query='+genesymbol+'&button='"
                     target="_blank"
                     class="database-btn"
                     style="
                    background-color: #64748b;
                    color: white;
                    border-radius: 6px;
                    padding: 6px 12px;
                    text-align: center;
                    text-decoration: none;
                    font-weight: 500;
                    font-size: 14px;
                    transition: all 0.2s;
                    min-width: 100px;
                ">DrugBank</a>
                </div>
              </div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>
    </main>
    <footer-component/>
  </div>
</template>
<style scoped>
:deep(.el-tooltip__popper img) {
  max-width: 250px;
  border-radius: 8px;
  box-shadow: 0 2px 10px rgba(0, 0, 0, 0.2);
}

.gene-search {
  display: flex;
  flex-direction: column;
  gap: 1rem;
}
</style>