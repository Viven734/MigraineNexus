<script setup>
import { onMounted, ref } from 'vue'

const release = ref(null)
onMounted(async () => {
  try {
    const response = await fetch('/release/manifest.json')
    if (response.ok) release.value = await response.json()
  } catch {
    // The public manifest link remains available when a request is interrupted.
  }
})
</script>

<template>
  <div class="my-4 text-sm text-blueGray-700">
    <p v-if="release">
      <strong>{{ release.mode === 'demo' ? 'Synthetic demonstration' : 'Data snapshot' }}</strong>
      {{ release.version }} · {{ release.prepared }}
    </p>
    <p v-if="release && release.mode === 'archive'">Public archive edition. Follow the PubMed links for evidence text. Full ingredient and gene annotations are available on the research site.</p>
    <a class="text-lightBlue-700 underline mr-4" href="/release/manifest.json">Data files and SHA-256 checksums</a>
    <a v-if="release && release.github" class="text-lightBlue-700 underline mr-4" :href="release.github">Source code</a>
    <a v-if="release && release.doi" class="text-lightBlue-700 underline" :href="'https://doi.org/' + release.doi">Archived release</a>
  </div>
</template>
