<script setup>
import IndexNavbar from "@/components/Navbars/IndexNavbar.vue";
import FooterComponent from "@/components/Footers/Footer.vue";
import {ref, onMounted, onUnmounted, nextTick} from "vue";
import {ElLoading, ElMessage, ElTable, ElTableColumn} from "element-plus";
import * as echarts from "echarts";

const entitytype = ref('herb')
const status = ref('')
const truncated = ref(false)
let generation = 0
let activeLoading = null
const entityname = ref('Aspergillus terreus')
const graphChart = ref(null); // ECharts实例引用
let chartInstance = null; // ECharts实例
let currentData = null; // 存储当前图表数据
const combinedTableData = ref([]); // 合并后的表格数据
const showTable = ref(false); // 控制表格显示
const hasGraph = ref(false); // 是否已有图谱数据（用于空状态展示）

// 初始化图表
onMounted(() => {
  chartInstance = echarts.init(document.getElementById('graphChart'));
  // 添加图例点击事件处理
  chartInstance.on('legendselectchanged', handleLegendClick);
  window.addEventListener('resize', handleResize);
});

onUnmounted(() => {
  clearResults()
  window.removeEventListener('resize', handleResize);
  if (chartInstance) {
    chartInstance.dispose();
    chartInstance = null;
  }
});

const handleResize = () => {
  if (chartInstance) chartInstance.resize();
};

// 颜色映射表 - 为每种类型指定颜色
const COLOR_MAP = {
  'SPECIES': '#91cc75',
  'CELL_LINE': '#fc8252',
  'DNA': '#5470c6',
  'GENE': '#73c0de',
  'DRUG': '#9a60b4',
  'DISEASE': '#ee6666',
  'CELL_TYPE': '#fac858',
  'RNA': '#3ba272',
  'HERB': '#2ecc71',
  'default': '#ff9b9b'
};

// 图标符号映射表 - 为每种类型指定不同图标
const SYMBOL_MAP = {
  'SPECIES': 'circle',
  'CELL_LINE': 'rect',
  'DNA': 'diamond',
  'GENE': 'pin',
  'DRUG': 'roundRect',
  'DISEASE': 'triangle',
  'CELL_TYPE': 'arrow',
  'RNA': 'star',
  'HERB': 'hexagon',
  'default': 'circle'
};


function processNeo4jResult(records) {
  const nodes = new Map()
  const links = []
  const combinedData = []
  for (const {n, m, r} of records) {
    const source = n.id === r.start_id ? n : m
    const target = n.id === r.start_id ? m : n
    for (const node of [source, target]) {
      const id = String(node.id)
      const type = node.labels[0] || 'default'
      if (!nodes.has(id)) {
        nodes.set(id, {
          id, name: node.properties.name, type, category: type, symbolSize: 30,
          symbol: SYMBOL_MAP[type] || SYMBOL_MAP.default,
          itemStyle: {color: COLOR_MAP[type] || COLOR_MAP.default, borderColor: '#fff', borderWidth: 2}
        })
      }
    }
    links.push({
      source: String(source.id), target: String(target.id), name: r.type,
      lineStyle: {width: 1.5, curveness: 0.15, color: '#b0bec5'}
    })
    combinedData.push({
      id: target.properties.normalized_id || target.properties.node_id || '',
      name: source.properties.name, relatedEntity: target.properties.name,
      relatedType: target.labels[0], relationshipType: r.type,
      pmid: r.properties.pmid || 'N/A', context: r.properties.context || 'N/A'
    })
  }
  return {nodes: [...nodes.values()], links, combinedData}
}

// 修复图例点击事件处理 - 使用事件对象获取准确状态
const handleLegendClick = (params) => {
  if (!currentData || !params.selected) return;

  const selectedState = params.selected;

  // 只保留被选中的类型的节点
  const filteredNodes = currentData.nodes.filter(node => selectedState[node.type] !== false);

  // 保留两端都在filteredNodes中的边
  const nodeIds = new Set(filteredNodes.map(n => n.id));
  const filteredLinks = currentData.links.filter(
      link => nodeIds.has(link.source) && nodeIds.has(link.target)
  );

  // 更新ECharts图表
  chartInstance.setOption({
    series: [{
      data: filteredNodes,
      links: filteredLinks
    }],
    animationDurationUpdate: 800,
    animationEasingUpdate: 'quinticInOut'
  });
};


// 绘制网络图
const drawGraph = (data) => {
  if (!data.nodes.length) {
    ElMessage.warning('No data available for display');
    return;
  }

  chartInstance.clear();
  currentData = data; // 存储当前数据用于图例点击处理

  // 收集所有类型用于图例
  const typesSet = new Set();
  data.nodes.forEach(node => typesSet.add(node.type));
  const types = Array.from(typesSet);

  // 设置图例默认选中状态
  const selectedState = {};
  types.forEach(type => selectedState[type] = true);

  // 创建图例数据
  const legendData = types.map(type => ({
    name: type,
    icon: SYMBOL_MAP[type] || 'circle',
    itemStyle: {
      color: COLOR_MAP[type] || COLOR_MAP.default
    }
  }));

  const option = {
    tooltip: {
      backgroundColor: 'rgba(255, 255, 255, 0.95)',
      borderColor: '#e2e8f0',
      textStyle: { color: '#334155', fontSize: 12 },
      renderMode: 'richText',
      formatter: params => params.dataType === 'edge'
        ? params.data.name
        : params.data.name + '\n' + params.data.type
    },
    legend: {
      data: legendData,
      selected: selectedState,
      top: 8,
      itemGap: 18,
      textStyle: {
        fontWeight: 'bold',
        fontSize: 12,
        color: '#475569'
      },
      formatter: function (name) {
        // 只显示类型名称，不显示形状文字
        return name;
      },
      tooltip: {
        show: true,
        formatter: function (params) {
          return `Click to toggle ${params.name} nodes`;
        }
      }
    },
    animationDuration: 1500,
    animationEasingUpdate: 'quinticInOut',
    series: [{
      type: 'graph',
      edgeSymbol: ['none', 'arrow'],
      edgeSymbolSize: 7,
      layout: 'force',
      draggable: true,
      roam: true,
      scaleLimit: { min: 0.4, max: 3 },
      focusNodeAdjacency: true,
      force: {
        repulsion: 400,
        gravity: 0.1,
        edgeLength: 150,
        friction: 0.6
      },
      categories: types.map(type => ({name: type})),
      label: {
        show: true,
        position: 'bottom',
        fontSize: 11,
        fontWeight: 'bold',
        color: '#475569',
        formatter: '{b}'
      },
      edgeLabel: {
        show: false // 不显示关系文字
      },
      emphasis: {
        scale: true,
        focus: 'adjacency',
        label: {
          show: true,
          fontSize: 13,
          color: '#1e293b'
        },
        lineStyle: {
          width: 3
        }
      },
      data: data.nodes,
      links: data.links,
      lineStyle: {
        opacity: 0.8,
        width: 1.5,
        curveness: 0.15
      }
    }]
  };

  chartInstance.setOption(option);
  chartInstance.resize(); // 确保正确渲染
};

// 查询数据
function clearResults() {
  generation++
  if (activeLoading) activeLoading.close()
  activeLoading = null
  hasGraph.value = showTable.value = truncated.value = false
  combinedTableData.value = []
  currentData = null
  if (chartInstance) chartInstance.clear()
  status.value = ''
}

const fetchData = async () => {
  clearResults()
  const request = generation
  const name = entityname.value.trim()
  if (!name) {
    status.value = 'Enter an entity name or identifier to search.'
    return
  }
  activeLoading = ElLoading.service({lock: true, text: 'Loading...'})
  try {
    const params = new URLSearchParams({type: entitytype.value, name})
    const res = await fetch('/api/neo4j_query?' + params)
    if (res.status === 429) throw new Error('Request limit reached. Please try again later.')
    if (!res.ok) throw new Error('The graph service is temporarily unavailable.')
    const json = await res.json()
    if (json.respCode !== '000000' || !Array.isArray(json.list)) throw new Error('Graph query failed.')
    if (request !== generation) return
    if (!json.list.length) {
      status.value = 'No relationships found for ' + name + '.'
      return
    }
    const processed = processNeo4jResult(json.list)
    hasGraph.value = showTable.value = true
    combinedTableData.value = processed.combinedData
    truncated.value = json.truncated
    await nextTick()
    if (request !== generation) return
    drawGraph(processed)
    chartInstance.resize()
  } catch (error) {
    if (request !== generation) return
    hasGraph.value = showTable.value = false
    status.value = error.message || 'Graph query failed.'
    ElMessage.error(status.value)
  } finally {
    if (request === generation && activeLoading) {
      activeLoading.close()
      activeLoading = null
    }
  }
}

const cancel = () => {
  entityname.value = ''
  clearResults()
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
            background-image: url('https://images.unsplash.com/photo-1532187863486-abf9dbad1b69?ixlib=rb-1.2.1&auto=format&fit=crop&w=2710&q=80');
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
              Knowledge Graph
            </h1>
            <p class="mt-4 text-lg text-blueGray-200">
              Explore entity relationships from the Neo4j knowledge database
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
              <div class="w-full lg:w-8/12 mx-auto">
                <div class="flex flex-wrap items-stretch justify-center gap-3">
                  <div class="relative">
                    <span
                        class="absolute inset-y-0 left-0 flex items-center pl-3 text-blueGray-400 pointer-events-none">
                      <i class="fas fa-database"></i>
                    </span>
                    <select
                        v-model="entitytype"
                        @change="clearResults"
                        class="h-12 pl-9 pr-8 rounded-lg border border-blueGray-300 bg-white text-blueGray-700 text-sm font-semibold shadow-sm focus:outline-none focus:ring-2 focus:ring-emerald-400 focus:border-emerald-400 transition-all cursor-pointer"
                    >
                      <option value="gene">Gene</option>
                      <option value="herb">Herb</option>
                      <option value="drug">Drug</option>
                      <option value="disease">Disease</option>
                      <option value="dna">DNA</option>
                      <option value="rna">RNA</option>
                      <option value="species">Species</option>
                      <option value="cell_type">Cell type</option>
                      <option value="cell_line">Cell line</option>
                    </select>
                  </div>
                  <div class="relative flex-grow" style="min-width: 260px;">
                    <span
                        class="absolute inset-y-0 left-0 flex items-center pl-3 text-blueGray-400 pointer-events-none">
                      <i class="fas fa-search"></i>
                    </span>
                    <input
                        v-model="entityname"
                        type="text"
                        placeholder="Entity name or identifier"
                        class="w-full h-12 pl-9 pr-4 rounded-lg border border-blueGray-300 bg-white text-blueGray-700 text-sm shadow-sm placeholder-blueGray-400 focus:outline-none focus:ring-2 focus:ring-emerald-400 focus:border-emerald-400 transition-all"
                        @keyup.enter="fetchData"
                    />
                  </div>
                  <div class="flex gap-2">
                    <button
                        class="h-12 bg-emerald-500 text-white active:bg-emerald-600 font-bold uppercase text-sm px-6 rounded-lg shadow hover:shadow-lg outline-none focus:outline-none ease-linear transition-all duration-150"
                        type="button"
                        @click="fetchData">
                      <i class="fas fa-project-diagram mr-2"></i>Load Network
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
                  Tip: drag nodes to rearrange, scroll to zoom, click legend items to filter node types.
                </p>
              </div>

              <!-- 图谱区域 -->
              <div class="mt-8 rounded-lg border border-blueGray-200 overflow-hidden bg-white">
                <!-- 空状态 -->
                <div
                    v-if="!hasGraph"
                    class="flex flex-col items-center justify-center text-blueGray-300"
                    style="height: 600px;"
                >
                  <i class="fas fa-share-alt text-6xl mb-4"></i>
                  <p class="text-lg font-semibold text-blueGray-400">{{ status || 'No graph loaded yet' }}</p>
                  <p v-if="!status" class="text-sm text-blueGray-300 mt-1">
                    Select an entity type and search by name or normalized identifier.
                  </p>
                </div>
                <!-- 图 -->
                <div
                    v-show="hasGraph"
                    id="graphChart"
                    style="width: 100%; height: 600px;"
                ></div>
              </div>

              <!-- 关系信息表格 -->
              <div v-if="showTable" class="mt-10 w-full">
                <div class="flex items-center mb-4">
                  <div class="flex items-center">
                    <span class="inline-flex items-center justify-center w-8 h-8 rounded-full bg-emerald-100 text-emerald-500 mr-3">
                      <i class="fas fa-table"></i>
                    </span>
                    <h3 class="text-xl font-semibold text-blueGray-700">Entity Relationship Information</h3>
                  </div>
                  <span class="ml-3 text-xs font-semibold px-2 py-1 rounded-full bg-blueGray-100 text-blueGray-500">
                    {{ truncated ? 'First 100 matching evidence records' : combinedTableData.length + ' evidence records' }}
                  </span>
                </div>
                <div class="bg-white rounded-lg border border-blueGray-200 shadow overflow-hidden">
                  <el-table :data="combinedTableData" stripe style="width: 100%" empty-text="No data available">
                    <!-- ID列 - 显示相关实体的ID -->
                    <el-table-column prop="id" label="Target ID" width="220">
                      <template #default="scope">
                        <div>
                    <span v-if="scope.row.id.startsWith('mesh:')">
                      <a :href="`https://meshb.nlm.nih.gov/record/ui?ui=${scope.row.id.split(':')[1]}`"
                         target="_blank"
                         class="text-lightBlue-500 hover:text-lightBlue-600 hover:underline">
                        {{ scope.row.id }}
                      </a>
                    </span>
                          <span v-else-if="scope.row.id.startsWith('NCBIGene:')">
                      <a :href="`https://www.ncbi.nlm.nih.gov/gene/${scope.row.id.split(':')[1]}`"
                         target="_blank"
                         class="text-lightBlue-500 hover:text-lightBlue-600 hover:underline">
                        {{ scope.row.id }}
                      </a>
                    </span>
                          <span v-else-if="scope.row.id.startsWith('NCBITaxon:')">
                      <a :href="`https://www.ncbi.nlm.nih.gov/Taxonomy/Browser/wwwtax.cgi?id=${scope.row.id.split(':')[1]}`"
                         target="_blank"
                         class="text-lightBlue-500 hover:text-lightBlue-600 hover:underline">
                        {{ scope.row.id }}
                      </a>
                    </span>
                          <span v-else class="text-blueGray-400">{{ scope.row.id || '—' }}</span>
                        </div>
                      </template>
                    </el-table-column>


                    <!-- 相关实体名称 -->
                    <el-table-column prop="name" label="Source entity" width="160"/>
                    <el-table-column prop="relationshipType" label="Relation" width="145"/>
                    <el-table-column prop="relatedEntity" label="Target entity" width="180"/>

                    <!-- 相关实体类型 -->
                    <el-table-column prop="relatedType" label="Target type" width="140">
                      <template #default="scope">
                        <span
                            class="inline-block text-xs font-semibold px-2 py-1 rounded-full text-white"
                            :style="{ backgroundColor: COLOR_MAP[scope.row.relatedType] || COLOR_MAP.default }">
                          {{ scope.row.relatedType }}
                        </span>
                      </template>
                    </el-table-column>


                    <!-- PMID列 -->
                    <el-table-column prop="pmid" label="PMID" width="110">
                      <template #default="scope">
                        <a v-if="scope.row.pmid !== 'N/A'" :href="`https://pubmed.ncbi.nlm.nih.gov/${scope.row.pmid}`"
                           target="_blank"
                           class="text-lightBlue-500 hover:text-lightBlue-600 hover:underline">
                          {{ scope.row.pmid }}
                        </a>
                        <span v-else class="text-blueGray-400">N/A</span>
                      </template>
                    </el-table-column>

                    <!-- 上下文 -->
                    <el-table-column prop="context" label="Context">
                      <template #default="scope">
                        <div class="text-blueGray-600" style="white-space: normal; word-break: break-word;">
                          {{ scope.row.context }}
                        </div>
                      </template>
                    </el-table-column>
                  </el-table>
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
#graphChart {
  background-color: white;
}
</style>
