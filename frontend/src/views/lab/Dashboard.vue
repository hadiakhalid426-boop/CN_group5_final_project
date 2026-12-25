<script setup>
import { computed, ref, nextTick } from "vue";
import { api } from "../../services/api";
import Department from "../../Department.vue";
import { useDepartment, matches, date } from "../../services/department";
const desk = useDepartment({ requests: "/lab-requests/" }),
  { data, busy, run } = desk;
const query = ref(""),
  filter = ref("all"),
  id = ref(null),
  drafts = ref({}),
  panel = ref(null);
const requests = computed(() => data.value.requests || []);
const rows = computed(() =>
  requests.value.filter(
    (r) =>
      (filter.value === "all" || r.status === filter.value) &&
      matches(
        query.value,
        r.id,
        r.patient_name,
        r.visit_id,
        r.test_name,
        r.requested_by_name,
      ),
  ),
);
const selected = computed(() => requests.value.find((r) => r.id === id.value));
async function open(r) {
  id.value = r.id;
  await nextTick();
  panel.value?.scrollIntoView();
}
function complete() {
  const r = selected.value,
    result = drafts.value[r.id]?.trim();
  if (
    !result ||
    !confirm(
      "Finalize " +
        r.test_name +
        " for visit #" +
        r.visit_id +
        "? This result cannot be edited.",
    )
  )
    return;
  run(async () => {
    await api("/lab-requests/" + r.id + "/result", "PATCH", { result });
    delete drafts.value[r.id];
    return "Result submitted for request #" + r.id;
  });
}
</script>
<template>
  <Department
    :desk="desk"
    title="Laboratory"
    :stats="{
      'All requests': data.requests?.length,
      Pending: data.requests?.filter((r) => r.status === 'pending').length,
      Visits: data.requests && new Set(requests.map((r) => r.visit_id)).size,
      Completed: data.requests?.filter((r) => r.status === 'completed').length,
    }"
  >
    <section>
      <h2>Test requests</h2>
      <div class="bar tools">
        <input
          type="search"
          aria-label="Search requests"
          v-model="query"
          placeholder="Patient, test, doctor or ID"
        /><select aria-label="Request status" v-model="filter">
          <option value="all">All requests</option>
          <option value="pending">Pending</option>
          <option value="completed">Completed</option>
        </select>
      </div>
      <div class="scroll">
        <table>
          <thead>
            <tr>
              <th>Request</th>
              <th>Patient</th>
              <th>Test</th>
              <th>Requested by</th>
              <th>Status</th>
              <th>Action</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="r in rows" :key="r.id" :class="{ active: id === r.id }">
              <td>#{{ r.id }}</td>
              <td>
                {{ r.patient_name || "Patient"
                }}<span class="sub">Visit #{{ r.visit_id }}</span>
              </td>
              <td>
                <b>{{ r.test_name }}</b
                ><span class="sub">{{ date(r.created_at) }}</span>
              </td>
              <td>{{ r.requested_by_name || "Doctor #" + r.requested_by }}</td>
              <td>
                <span class="tag" :class="r.status">{{ r.status }}</span>
              </td>
              <td>
                <button class="light" :disabled="busy" @click="open(r)">
                  {{ r.status === "pending" ? "Enter result" : "View result" }}
                </button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
      <p v-if="data.requests && !rows.length">No matching requests.</p>
    </section>
    <section v-if="selected" ref="panel" :key="id">
      <small
        >Visit #{{ selected.visit_id }} · {{ selected.patient_name }}</small
      >
      <h2>{{ selected.test_name }} · Request #{{ id }}</h2>
      <p>{{ selected.visit_reason }}</p>
      <p class="note">
        {{ selected.instructions || "No special instructions." }}
      </p>
      <form v-if="selected.status === 'pending'" @submit.prevent="complete">
        <label
          >Test result<textarea
            required
            maxlength="5000"
            v-model="drafts[id]"
            :disabled="busy"
          /></label
        ><button :disabled="busy || !drafts[id]?.trim()">Submit result</button>
      </form>
      <template v-else
        ><p class="note">{{ selected.result }}</p>
        {{ selected.completed_by_name }} ·
        {{ date(selected.completed_at) }}</template
      >
    </section>
  </Department>
</template>
