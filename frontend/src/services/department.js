import { ref, onMounted, onUnmounted } from "vue";
import { api } from "./api";
import "../department.css";
export const date = (value) => (value ? new Date(value).toLocaleString() : "—");
export const matches = (query, ...values) =>
  values.some((v) =>
    String(v ?? "")
      .toLowerCase()
      .includes(query.trim().toLowerCase()),
  );
export function useDepartment(paths) {
  const data = ref({}),
    errors = ref({}),
    busy = ref(false),
    message = ref(""),
    update = ref(false);
  function incoming() {
    update.value = true;
  }
  async function read() {
    update.value = false;
    await Promise.all(
      Object.entries(paths).map(async ([key, path]) => {
        try {
          data.value[key] = await api(path);
          delete errors.value[key];
        } catch (e) {
          delete data.value[key];
          errors.value[key] = e.message;
        }
      }),
    );
  }
  async function run(action) {
    if (busy.value) return;
    busy.value = true;
    message.value = "";
    delete errors.value.action;
    try {
      if (action) message.value = await action();
      await read();
    } catch (e) {
      errors.value.action = e.message;
    } finally {
      busy.value = false;
    }
  }
  onMounted(() => {
    window.addEventListener("mediconnect-update", incoming);
    run();
  });
  onUnmounted(() => window.removeEventListener("mediconnect-update", incoming));
  return { data, errors, busy, message, update, run };
}
