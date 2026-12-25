<script setup>
import { ref, inject, onMounted } from "vue";
import { api } from "../../services/api";
const patients = ref([]),
  visits = ref([]),
  q = ref(""),
  patient = ref(""),
  msg = ref(""),
  error = inject("error"),
  busy = ref(false),
  filter = ref("all");
async function load() {
  error.value = "";
  try {
    patients.value = await api("/patients/?q=" + encodeURIComponent(q.value));
    visits.value = (await api("/visits/")).reverse();
  } catch (e) {
    error.value = e.message;
  }
}
onMounted(load);
async function save(event, path) {
  const form = event.target,
    data = Object.fromEntries(new FormData(form));
  busy.value = true;
  msg.value = "";
  try {
    const saved = await api(path, "POST", data);
    form.reset();
    if (path === "/patients/") {
      patient.value = saved.id;
      q.value = "";
    } else {
      patient.value = "";
      filter.value = "all";
    }
    msg.value =
      (path === "/patients/" ? "Patient" : "Visit") +
      " #" +
      saved.id +
      " created";
    await load();
  } catch (e) {
    error.value = e.message;
  } finally {
    busy.value = false;
  }
}
function visible(v) {
  return (
    filter.value === "all" ||
    (filter.value === "today"
      ? new Date(v.created_at).toDateString() === new Date().toDateString()
      : v.status === "scheduled")
  );
}
</script>
<template>
  <h1>Reception</h1>
  <p role="status">{{ msg }}</p>
  <div class="grid">
    <section>
      <h2>Register patient</h2>
      <form @submit.prevent="save($event, '/patients/')">
        <label
          >Full name<input
            name="full_name"
            required
            minlength="2"
            maxlength="100"
        /></label>
        <label>Age<input name="age" type="number" min="0" required /></label>
        <label>Gender<input name="gender" maxlength="20" required /></label>
        <label
          >Phone<input
            name="phone"
            type="tel"
            minlength="5"
            maxlength="30"
            required
        /></label>
        <label
          >Address (optional)<input name="address" maxlength="250"
        /></label>
        <button :disabled="busy">Save patient</button>
      </form>
    </section>
    <section>
      <h2>Schedule visit</h2>
      <form @submit.prevent="save($event, '/visits/')">
        <label
          >Patient ID<input
            v-model="patient"
            name="patient_id"
            type="number"
            min="1"
            required
        /></label>
        <label
          >Doctor ID<input name="doctor_id" type="number" min="1" required
        /></label>
        <label
          >Reason<textarea
            name="reason"
            required
            minlength="3"
            maxlength="500"
          ></textarea>
        </label>
        <button :disabled="busy">Assign doctor</button>
      </form>
    </section>
  </div>
  <section>
    <h2>Patient records</h2>
    <form @submit.prevent="load">
      <input
        aria-label="Patient name"
        placeholder="Search by name"
        v-model="q"
      /><button>Search</button>
    </form>
    <article v-for="p in patients" :key="p.id">
      #{{ p.id }} · {{ p.full_name }} · {{ p.age }} · {{ p.phone }}
      <button @click="patient = p.id">Select patient</button>
    </article>
    <p v-if="!patients.length">No patients found.</p>
  </section>
  <section>
    <h2>Visits</h2>
    <select aria-label="Filter visits" v-model="filter">
      <option value="all">All visits</option>
      <option value="today">Created today</option>
      <option value="scheduled">Waiting (scheduled)</option>
    </select>
    <article v-for="v in visits.filter(visible)" :key="v.id">
      #{{ v.id }} · Patient {{ v.patient_id }} · Doctor {{ v.doctor_id }} ·
      {{ v.reason }} <strong>{{ v.status }}</strong>
    </article>
    <button @click="load">Refresh</button>
  </section>
</template>
