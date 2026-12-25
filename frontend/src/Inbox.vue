<script setup>
import { ref, computed, onMounted, onUnmounted } from "vue";
import { api } from "./services/api";
const items = ref([]),
  state = ref("Connecting"),
  problem = ref(""),
  unread = computed(() => items.value.filter((x) => !x.read_at).length);
let live = true,
  socket,
  timer,
  retries = 0,
  version = 0;
async function refresh() {
  const current = ++version;
  try {
    const result = await api("/notifications");
    if (current === version) {
      items.value = result;
      problem.value = "";
    }
  } catch {
    problem.value = "Inbox unavailable. Check the Phase 2 backend.";
  }
}
async function mark(id) {
  try {
    await api("/notifications/" + id + "/read", "PATCH");
    await refresh();
  } catch (e) {
    problem.value = e.message;
  }
}
function connect() {
  socket = new WebSocket(
    (location.protocol === "https:" ? "wss://" : "ws://") +
      location.host +
      "/ws",
  );
  socket.onopen = () => {
    state.value = "Live";
    retries = 0;
    refresh();
  };
  socket.onmessage = (e) => {
    let event;
    try {
      event = JSON.parse(e.data);
    } catch {
      return;
    }
    if (event.type === "ping") socket.send(JSON.stringify({ type: "pong" }));
    if (event.type === "notification") {
      refresh();
      window.dispatchEvent(new Event("mediconnect-update"));
    }
  };
  socket.onclose = (e) => {
    if (!live) return;
    if (e.code === 1008) {
      state.value = "Disconnected";
      return;
    }
    state.value = "Reconnecting";
    timer = setTimeout(connect, Math.min(30000, 1500 * 2 ** retries++));
  };
}
onMounted(() => {
  refresh();
  connect();
});
onUnmounted(() => {
  live = false;
  clearTimeout(timer);
  socket?.close();
});
</script>
<template>
  <button
    @click="
      $refs.inbox.showModal();
      refresh();
    "
  >
    Notifications {{ unread ? "(" + unread + ")" : "" }}
  </button>
  <dialog ref="inbox" aria-label="Notifications">
    <div class="bar">
      <h2>Notifications</h2>
      <button class="light" @click="$refs.inbox.close()">Close</button>
    </div>
    <p>{{ state }} · Latest 50</p>
    <p v-if="problem">{{ problem }}</p>
    <p v-else-if="!items.length">No notifications yet.</p>
    <article v-for="i in items" :key="i.id">
      <b>{{ i.event_type.replaceAll("_", " ") }} · #{{ i.record_id }}</b>
      <p>{{ new Date(i.created_at).toLocaleString() }}</p>
      <button v-if="!i.read_at" class="light" @click="mark(i.id)">
        Mark read
      </button>
    </article>
  </dialog>
</template>
<style scoped>
dialog {
  width: min(92vw, 480px);
  max-height: 78vh;
  border: none;
  border-radius: 18px;
  color: #19344a;
  padding: 24px;
}
dialog::backdrop {
  background: #08263988;
}
article {
  padding: 14px 0;
  border-top: 1px solid #dce6ea;
}
dialog button {
  width: auto;
  color: #056d61;
  background: #e5f5f2;
}
article p {
  font-size: 13px;
}
</style>
