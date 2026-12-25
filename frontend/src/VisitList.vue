<script setup>
import { computed, ref } from "vue";
const props = defineProps({
  visits: Array,
  doctor: Boolean,
  selected: Number,
  busy: Boolean,
});
defineEmits(["open", "refresh"]);
const filter = ref("all"),
  query = ref("");
const categories = {
  all: "All visits",
  scheduled: "Scheduled",
  in_progress: "In progress",
  completed: "Completed",
  cancelled: "Cancelled",
  today: "Created today",
};
function matches(v, k) {
  if (k === "today")
    return (
      v.created_at &&
      new Date(v.created_at).toDateString() === new Date().toDateString()
    );
  return k === "all" || v.status === k;
}
const rows = computed(() =>
  props.visits
    .filter(
      (v) =>
        matches(v, filter.value) &&
        [v.id, v.patient_id, v.reason].some((s) =>
          String(s).toLowerCase().includes(query.value.trim().toLowerCase()),
        ),
    )
    .sort((a, b) => b.id - a.id),
);
function choose(k) {
  filter.value = k;
  query.value = "";
  document.getElementById("visits").scrollIntoView();
}
defineExpose({
  reset() {
    filter.value = "all";
    query.value = "";
  },
});
</script>
<template>
  <div class="stats">
    <button
      v-for="(label, k) in categories"
      v-show="!['today', 'cancelled'].includes(k)"
      :key="k"
      :aria-pressed="filter === k"
      @click="choose(k)"
    >
      <span :class="k">{{ label }}</span><b>{{
        visits.filter((v) => matches(v, k)).length
      }}</b>
    </button>
  </div>
  <section id="visits">
    <div class="bar">
      <h2>{{ doctor ? "Assigned visits" : "Visit queue" }}</h2>
      <button class="light" :disabled="busy" @click="$emit('refresh')">
        {{ busy ? "Updating…" : "Refresh records" }}
      </button>
    </div>
    <div class="bar tools">
      <input
        type="search"
        aria-label="Search visits"
        placeholder="Visit ID, patient ID or reason"
        v-model="query"
      /><select aria-label="Filter visits" v-model="filter">
        <option v-for="(label, k) in categories" :value="k">{{ label }}</option>
      </select>
    </div>
    <div class="scroll">
      <table>
        <thead>
          <tr>
            <th>Visit</th>
            <th>Patient</th>
            <th v-if="!doctor">Doctor</th>
            <th>Reason</th>
            <th>Status</th>
            <th v-if="doctor">Chart</th>
          </tr>
        </thead>
        <tbody>
          <tr
            v-for="v in rows"
            :key="v.id"
            :class="{ active: selected === v.id }"
          >
            <td>#{{ v.id }}</td>
            <td>#{{ v.patient_id }}</td>
            <td v-if="!doctor">#{{ v.doctor_id }}</td>
            <td class="reason">{{ v.reason }}</td>
            <td>
              <span class="tag" :class="v.status">{{
                categories[v.status] || v.status
              }}</span>
            </td>
            <td v-if="doctor">
              <button
                class="light"
                :disabled="busy"
                @click="$emit('open', v.id)"
              >
                {{ selected === v.id ? "View chart" : "Open" }}
              </button>
            </td>
          </tr>
        </tbody>
      </table>
    </div>
    <p v-if="!busy && !rows.length">No matching visits.</p>
  </section>
</template>
