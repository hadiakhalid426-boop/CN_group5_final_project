<script setup>
import { computed, inject, ref } from "vue";
import { api } from "../../services/api";
import { useDepartment, matches, date } from "../../services/department";
import Department from "../../Department.vue";
const user = inject("user"),
  desk = useDepartment({
    users: "/admin/users",
    health: "/admin/health",
    connections: "/admin/connections",
    audit: "/admin/audit-logs",
  }),
  { data, busy, run } = desk;
const page = ref("Staff"),
  q = ref(""),
  role = ref("");
const users = computed(() =>
  (data.value.users || []).filter(
    (u) =>
      (!role.value || role.value === (u.department_role || u.account_role)) &&
      matches(q.value, u.name, u.email, u.id),
  ),
);
const events = computed(() =>
  (data.value.audit || []).filter((a) =>
    matches(
      q.value,
      a.actor_name,
      a.action,
      a.details,
      a.target_type,
      a.target_id,
      a.actor_id,
    ),
  ),
);
const status = (b) => (b == null ? "—" : b ? "Online" : "Offline");
function toggle(u) {
  if (
    u.id === user.value.id ||
    !confirm(
      (u.active ? "Deactivate " : "Activate ") + u.name + " (" + u.email + ")?",
    )
  )
    return;
  run(async () => {
    await api("/admin/users/" + u.id + "/status", "PATCH", {
      active: !u.active,
    });
    return "Account updated for " + u.name;
  });
}
</script>
<template>
  <Department
    :desk="desk"
    title="Administration"
    :stats="{
      'Staff accounts': data.users?.length,
      'Active accounts': data.users?.filter((u) => u.active).length,
      'Connected users': data.connections?.active_user_count,
      Database: status(data.health?.database_reachable),
    }"
  >
    <div class="tabs">
      <button
        v-for="t in ['Staff', 'System & connections', 'Audit log']"
        :aria-pressed="t === page"
        @click="
          page = t;
          q = '';
        "
      >
        {{ t }}
      </button>
    </div>
    <section v-if="page === 'Staff'">
      <div class="bar">
        <h2>Staff directory</h2>
        <router-link to="/register">Register staff</router-link>
      </div>
      <div class="bar tools">
        <input
          type="search"
          v-model="q"
          placeholder="Name, email or ID"
          aria-label="Find staff"
        /><select aria-label="Department" v-model="role">
          <option value="">All roles</option>
          <option
            v-for="r in ['admin', 'doctor', 'receptionist', 'lab', 'pharmacy']"
          >
            {{ r }}
          </option>
        </select>
      </div>
      <div class="scroll">
        <table>
          <thead>
            <tr>
              <th>Staff member</th>
              <th>Role</th>
              <th>Status</th>
              <th>Access</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="u in users" :key="u.id">
              <td>
                <b>{{ u.name }}</b
                ><span class="sub">#{{ u.id }} · {{ u.email }}</span>
              </td>
              <td>{{ u.department_role || u.account_role }}</td>
              <td>
                <span class="tag" :class="u.active ? 'active' : 'cancelled'">{{
                  u.active ? "Active" : "Inactive"
                }}</span>
              </td>
              <td>
                <button
                  class="light"
                  v-if="u.id !== user.id"
                  :disabled="busy"
                  @click="toggle(u)"
                >
                  {{ u.active ? "Deactivate" : "Activate" }}</button
                ><span v-else>Your account</span>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
      <p v-if="data.users && !users.length">No matching staff.</p>
    </section>
    <div class="grid" v-else-if="page === 'System & connections'">
      <section>
        <h2>System health</h2>
        <template v-if="data.health"
          ><p
            v-for="(v, k) in {
              Backend: status(data.health.backend_operational),
              Database: status(data.health.database_reachable),
              Host: data.health.hostname,
              'Server IP': data.health.server_ip,
            }"
            class="bar"
          >
            {{ k }}<b>{{ v }}</b>
          </p>
          <span class="sub">{{ date(data.health.timestamp) }}</span></template
        >
      </section>
      <section>
        <h2>WebSocket connections</h2>
        <template v-if="data.connections"
          ><p class="bar">
            Open sockets
            <b>{{ data.connections.total_websocket_connections }}</b>
          </p>
          <p v-for="(n, r) in data.connections.connected_by_role" class="bar">
            {{ r }}<b>{{ n }}</b>
          </p>
          <span class="sub">{{
            date(data.connections.timestamp)
          }}</span></template
        >
      </section>
    </div>
    <section v-else>
      <h2>Recent audit events</h2>
      <div class="tools">
        <input
          type="search"
          v-model="q"
          aria-label="Search audit"
          placeholder="Actor, action or target"
        />
      </div>
      <div class="scroll">
        <table>
          <thead>
            <tr>
              <th>Time</th>
              <th>Actor</th>
              <th>Action</th>
              <th>Target</th>
              <th>Details</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="a in events" :key="a.id">
              <td>{{ date(a.created_at) }}</td>
              <td>{{ a.actor_name || a.actor_id || "System" }}</td>
              <td>{{ a.action }}</td>
              <td>{{ a.target_type }} {{ a.target_id }}</td>
              <td>{{ a.details || "—" }}</td>
            </tr>
          </tbody>
        </table>
      </div>
      <p v-if="data.audit && !events.length">No matching events.</p>
    </section>
  </Department>
</template>
