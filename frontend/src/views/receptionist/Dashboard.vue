<script setup>
import VisitList from "../../VisitList.vue";
import { nextTick } from "vue";
import { ref, inject, onMounted } from "vue";
import { api } from "../../services/api";
const patients = ref([]),
  visits = ref([]),
  q = ref(""),
  patient = ref(""),
  msg = ref(""),
  error = inject("error"),
  busy = ref(false),
  queue = ref(null);
function selectPatient(id) {
  patient.value = id;
  document.querySelector("[name=doctor_id]").focus();
}
async function load() {
  busy.value = true;
  error.value = "";
  try {
    patients.value = await api("/patients/?q=" + encodeURIComponent(q.value));
    visits.value = (await api("/visits/")).reverse();
  } catch (e) {
    error.value = e.message;
  } finally {
    busy.value = false;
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
      queue.value?.reset();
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
</script>
<template>
  <small>Front desk</small>
  <h1>Reception</h1>
  <p role="status">{{ msg }}</p>
  <VisitList ref="queue" :visits="visits" :busy="busy" @refresh="load()" />
  <div class="grid">
    <section id="register">
      <h2>Register patient</h2>
      <form class="pair" @submit.prevent="save($event, '/patients/')">
        <label class="wide"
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
    <section id="schedule">
      <h2>Schedule visit</h2>
      <form class="pair" @submit.prevent="save($event, '/visits/')">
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
        <label class="wide"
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
  <section id="patients">
    <div class="bar">
      <h2>Patient records</h2>
      <span>{{ patients.length }} shown</span>
    </div>
    <form class="bar tools" @submit.prevent="load">
      <input
        type="search"
        v-model="q"
        aria-label="Patient name"
        placeholder="Search by name"
      /><button :disabled="busy">Search</button
      ><button
        v-if="q"
        type="button"
        class="light"
        :disabled="busy"
        @click="
          q = '';
          load();
        "
      >
        Reset
      </button>
    </form>
    <div class="scroll">
      <table>
        <thead>
          <tr>
            <th>ID</th>
            <th>Patient</th>
            <th>Age</th>
            <th>Phone</th>
            <th>Action</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="p in patients" :key="p.id">
            <td>#{{ p.id }}</td>
            <td>{{ p.full_name }}</td>
            <td>{{ p.age }}</td>
            <td>{{ p.phone }}</td>
            <td>
              <button
                class="light"
                :disabled="busy"
                @click="selectPatient(p.id)"
              >
                Select patient
              </button>
            </td>
          </tr>
        </tbody>
      </table>
    </div>
    <p v-if="!busy && !patients.length">No matching patients.</p>
  </section>
</template>
