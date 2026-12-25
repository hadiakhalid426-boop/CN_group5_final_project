<script setup>
import { ref, computed } from "vue";
import { api } from "../../services/api";
import { useDepartment, matches, date } from "../../services/department";
import Department from "../../Department.vue";
const desk = useDepartment({
    prescriptions: "/prescriptions",
    medicines: "/medicines",
    dispenses: "/dispenses",
  }),
  { data, busy, run } = desk;
const page = ref("Prescriptions"),
  q = ref(""),
  status = ref("all"),
  extra = ref({});
const stock = computed(() =>
  Object.fromEntries((data.value.medicines || []).map((m) => [m.id, m])),
);
const rx = computed(() =>
  (data.value.prescriptions || []).filter(
    (r) =>
      (status.value === "all" || r.status === status.value) &&
      matches(
        q.value,
        r.id,
        r.visit_id,
        r.medicine_id,
        stock.value[r.medicine_id]?.name,
      ),
  ),
);
const inventory = computed(() =>
  (data.value.medicines || []).filter((m) => matches(q.value, m.name, m.id)),
);
const logs = computed(() =>
  (data.value.dispenses || []).filter((d) =>
    matches(q.value, d.id, d.prescription_id, d.dispensed_by),
  ),
);
function dispense(r) {
  const m = stock.value[r.medicine_id];
  if (
    !m ||
    m.stock_quantity < r.quantity ||
    !confirm(
      "Dispense " +
        r.quantity +
        " × " +
        m.name +
        " for prescription #" +
        r.id +
        " (visit #" +
        r.visit_id +
        ")?",
    )
  )
    return;
  run(async () => {
    await api("/prescriptions/" + r.id + "/dispense", "POST");
    return "Dispensed prescription #" + r.id;
  });
}
function restock(m) {
  const n = Number(extra.value[m.id]);
  if (
    !Number.isInteger(n) ||
    n < 1 ||
    !confirm("Add " + n + " units to " + m.name + "?")
  )
    return;
  run(async () => {
    await api("/medicines/" + m.id + "/stock", "PATCH", { quantity_to_add: n });
    delete extra.value[m.id];
    return "Stock updated for " + m.name;
  });
}
function create(form) {
  const fields = new FormData(form),
    name = fields.get("name").trim();
  if (!name) return;
  run(async () => {
    await api("/medicines", "POST", {
      name,
      stock_quantity: Number(fields.get("quantity")),
    });
    form.reset();
    q.value = "";
    return "Added " + name;
  });
}
</script>
<template>
  <Department
    :desk="desk"
    title="Pharmacy"
    :stats="{
      Prescriptions: data.prescriptions?.length,
      Pending: data.prescriptions?.filter((r) => r.status === 'pending').length,
      Medicines: data.medicines?.length,
      Dispensed: data.prescriptions?.filter((r) => r.status === 'dispensed')
        .length,
    }"
  >
    <div class="tabs">
      <button
        v-for="t in ['Prescriptions', 'Inventory', 'Dispense history']"
        :aria-pressed="page === t"
        @click="
          page = t;
          q = '';
        "
      >
        {{ t }}
      </button>
    </div>
    <section>
      <h2>{{ page }}</h2>
      <div class="bar tools">
        <input
          type="search"
          v-model="q"
          aria-label="Search pharmacy"
          :placeholder="
            page === 'Inventory'
              ? 'Medicine or ID'
              : page === 'Prescriptions'
                ? 'Medicine, visit or prescription ID'
                : 'Dispense, prescription or staff ID'
          "
        />
        <select
          v-if="page === 'Prescriptions'"
          aria-label="Prescription status"
          v-model="status"
        >
          <option value="all">All prescriptions</option>
          <option value="pending">Pending</option>
          <option value="dispensed">Dispensed</option>
        </select>
      </div>
      <div class="scroll">
        <table v-if="page === 'Prescriptions'">
          <thead>
            <tr>
              <th>Prescription</th>
              <th>Medicine</th>
              <th>Dosage & instructions</th>
              <th>Qty</th>
              <th>Status</th>
              <th>Action</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="r in rx" :key="r.id">
              <td>
                #{{ r.id
                }}<span class="sub"
                  >Visit #{{ r.visit_id }} · Doctor #{{ r.doctor_id }}</span
                >
              </td>
              <td>
                <b>{{
                  stock[r.medicine_id]?.name || "Medicine #" + r.medicine_id
                }}</b
                ><span class="sub"
                  >{{ stock[r.medicine_id]?.stock_quantity ?? "—" }} in
                  stock</span
                >
              </td>
              <td>
                {{ r.dosage }}<span class="sub">{{ r.instructions }}</span>
              </td>
              <td>{{ r.quantity }}</td>
              <td>
                <span class="tag" :class="r.status">{{ r.status }}</span>
              </td>
              <td>
                <template v-if="r.status === 'pending'"
                  ><button
                    v-if="stock[r.medicine_id]?.stock_quantity >= r.quantity"
                    :disabled="busy"
                    @click="dispense(r)"
                  >
                    Dispense</button
                  ><span v-else>Check inventory</span></template
                ><span v-else>—</span>
              </td>
            </tr>
          </tbody>
        </table>
        <table v-else-if="page === 'Inventory'">
          <thead>
            <tr>
              <th>ID</th>
              <th>Medicine</th>
              <th>Available</th>
              <th>Receive stock</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="m in inventory" :key="m.id">
              <td>#{{ m.id }}</td>
              <td>{{ m.name }}</td>
              <td>
                <span
                  class="tag"
                  :class="m.stock_quantity ? 'active' : 'pending'"
                  >{{ m.stock_quantity }} units</span
                >
              </td>
              <td>
                <form class="inline" @submit.prevent="restock(m)">
                  <input
                    type="number"
                    min="1"
                    required
                    :aria-label="'Units for ' + m.name"
                    v-model="extra[m.id]"
                  /><button class="light" :disabled="busy">Add stock</button>
                </form>
              </td>
            </tr>
          </tbody>
        </table>
        <table v-else>
          <thead>
            <tr>
              <th>Dispense</th>
              <th>Prescription</th>
              <th>Qty</th>
              <th>Staff</th>
              <th>Time</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="d in logs" :key="d.id">
              <td>#{{ d.id }}</td>
              <td>#{{ d.prescription_id }}</td>
              <td>{{ d.quantity }}</td>
              <td>#{{ d.dispensed_by }}</td>
              <td>{{ date(d.dispensed_at) }}</td>
            </tr>
          </tbody>
        </table>
      </div>
      <p
        v-if="
          !busy &&
          !(
            page === 'Inventory'
              ? inventory
              : page === 'Prescriptions'
                ? rx
                : logs
          ).length
        "
      >
        No matching records.
      </p>
    </section>
    <section v-if="page === 'Inventory'">
      <h2>New medicine</h2>
      <form class="pair" @submit.prevent="create($event.target)">
        <label
          >Medicine name<input
            name="name"
            required
            minlength="2"
            maxlength="100"
            pattern=".*\S.*" /></label
        ><label
          >Opening stock<input
            type="number"
            required
            name="quantity"
            min="0"
            value="0" /></label
        ><button :disabled="busy">Add medicine</button>
      </form>
    </section>
  </Department>
</template>
