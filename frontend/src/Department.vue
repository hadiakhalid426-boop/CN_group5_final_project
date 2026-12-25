<script setup>
const props = defineProps(["desk", "title", "stats"]);
const { errors, busy, message, update, run } = props.desk;
</script>
<template>
  <div class="dept">
    <div class="bar">
      <div>
        <small>Hospital operations</small>
        <h1>{{ title }}</h1>
      </div>
      <button class="light" :disabled="busy" @click="run()">
        {{ busy ? "Updating…" : update ? "New activity · Refresh" : "Refresh" }}
      </button>
    </div>
    <div class="stats">
      <div class="metric" v-for="(value, label) in stats">
        <span>{{ label }}</span
        ><b>{{ value ?? "—" }}</b>
      </div>
    </div>
    <p v-if="message" role="status">{{ message }}</p>
    <div v-if="Object.keys(errors).length" role="alert">
      <div v-for="(e, k) in errors">{{ k }} · {{ e }}</div>
    </div>
    <slot />
  </div>
</template>
