<script setup>
import { ref, inject, onMounted } from "vue";
import { api } from "../../services/api";
const visits = ref([]),
  selected = ref(null),
  history = ref(null),
  labs = ref([]),
  meds = ref([]),
  error = inject("error"),
  busy = ref(false),
  msg = ref("");
async function load(id = selected.value?.id) {
  busy.value = true;
  error.value = "";
  if (id !== selected.value?.id) history.value = null;
  try {
    visits.value = (await api("/visits/")).reverse();
    selected.value = visits.value.find((v) => v.id === id) || visits.value[0];
    const v = selected.value;
    if (v) {
      history.value = await api("/patients/" + v.patient_id + "/history");
      labs.value = (await api("/lab-requests/")).filter(
        (l) => l.visit_id === v.id,
      );
      meds.value = await api("/medicines");
    }
  } catch (e) {
    error.value = e.message;
  } finally {
    busy.value = false;
  }
}
onMounted(() => load());
async function save(action, form) {
  const id = selected.value.id,
    path = "/visits/" + id;
  busy.value = true;
  msg.value = "";
  try {
    if (!form) await api(path, "PUT", { status: action });
    else {
      const data = Object.fromEntries(new FormData(form));
      if (action === "notes") await api(path + "/notes", "POST", data);
      else await api(action, "POST", { ...data, visit_id: id });
      form.reset();
    }
    msg.value = "Saved for visit #" + id;
    await load(id);
  } catch (e) {
    error.value = e.message;
  } finally {
    busy.value = false;
  }
}
</script>
<template>
  <h1>Assigned visits</h1>
  <section>
    <button :disabled="busy" @click="load()">Refresh records</button>
    <p v-if="!busy && !visits.length">No assigned visits.</p>
    <article v-for="v in visits" :key="v.id">
      #{{ v.id }} · Patient {{ v.patient_id }} · {{ v.reason }} · {{ v.status }}
      <button
        :disabled="busy || selected?.id === v.id"
        @click="
          msg = '';
          load(v.id);
        "
      >
        Open
      </button>
    </article>
  </section>
  <p role="status">{{ msg }}</p>
  <div v-if="selected && history" :key="selected.id">
    <h2>{{ history.patient.full_name }} · Visit #{{ selected.id }}</h2>
    <section>
      <h2>Patient history</h2>
      <div v-for="v in history.visits">
        <p>#{{ v.visit_id }} · {{ v.reason }} · {{ v.status }}</p>
        <p v-for="n in v.clinical_notes">{{ n.note_text }}</p>
      </div>
    </section>
    <section>
      <h2>Lab results</h2>
      <p v-if="!labs.length">No requests for this visit.</p>
      <p v-for="l in labs">{{ l.test_name }} · {{ l.result || l.status }}</p>
    </section>
    <div v-if="!['completed', 'cancelled'].includes(selected.status)">
      <button
        v-if="selected.status === 'scheduled'"
        :disabled="busy"
        @click="save('in_progress')"
      >
        Start visit
      </button>
      <div class="grid">
        <section>
          <h2>Clinical note</h2>
          <form @submit.prevent="save('notes', $event.target)">
            <textarea
              aria-label="Clinical note"
              name="note_text"
              required
              minlength="3"
              maxlength="5000"
            ></textarea
            ><button :disabled="busy">Add note</button>
          </form>
        </section>
        <section>
          <h2>Lab request</h2>
          <form @submit.prevent="save('/lab-requests/', $event.target)">
            <label
              >Test name<input
                name="test_name"
                required
                minlength="2"
                maxlength="150" /></label
            ><label
              >Instructions<input name="instructions" maxlength="2000" /></label
            ><button :disabled="busy">Request test</button>
          </form>
        </section>
        <section>
          <h2>Prescription</h2>
          <form @submit.prevent="save('/prescriptions', $event.target)">
            <label
              >Medicine<select name="medicine_id" required>
                <option v-for="m in meds" :value="m.id">
                  {{ m.name }} · {{ m.stock_quantity }} available
                </option>
              </select></label
            >
            <label>Dosage<input name="dosage" required maxlength="150" /></label
            ><label
              >Quantity<input
                name="quantity"
                type="number"
                min="1"
                required /></label
            ><label
              >Instructions<input name="instructions" maxlength="2000" /></label
            ><button :disabled="busy || !meds.length">Prescribe</button>
          </form>
        </section>
      </div>
      <button :disabled="busy" @click="save('completed')">
        Complete visit
      </button>
    </div>
  </div>
</template>
