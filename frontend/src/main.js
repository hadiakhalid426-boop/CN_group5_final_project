import { createApp, ref } from "vue";
import { createRouter, createWebHistory } from "vue-router";
import { api } from "./services/api";
import App from "./App.vue";
import Auth from "./Auth.vue";
import "./style.css";
const views = import.meta.glob("./views/*/Dashboard.vue");
const user = ref(null),
  error = ref("");
const routes = ["login", "register", "change-password"].map((name) => ({
  path: "/" + name,
  component: Auth,
}));
for (const role of ["admin", "doctor", "receptionist", "lab", "pharmacy"])
  routes.push({
    path: "/" + role,
    component: views["./views/" + role + "/Dashboard.vue"],
  });
routes.push({ path: "/:pathMatch(.*)*", redirect: "/login" });
const router = createRouter({ history: createWebHistory(), routes });
router.beforeEach(async (to) => {
  error.value = "";
  try {
    user.value = await api("/auth/me");
  } catch (e) {
    user.value = null;
    if (e.status !== 401) error.value = e.message;
    return to.path === "/login" || "/login";
  }
  const u = user.value,
    home = "/" + (u.account_role === "admin" ? "admin" : u.department_role);
  return (
    to.path === home ||
    to.path === "/change-password" ||
    (home === "/admin" && to.path === "/register") ||
    home
  );
});
createApp(App)
  .provide("user", user)
  .provide("error", error)
  .use(router)
  .mount("#app");
