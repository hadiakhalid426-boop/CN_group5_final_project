<script setup>
import Inbox from "./Inbox.vue";
import { inject } from "vue";
import { useRouter } from "vue-router";
import { api } from "./services/api";
const user = inject("user"),
  error = inject("error"),
  router = useRouter();
async function logout() {
  try {
    await api("/auth/logout", "POST");
    await router.replace("/login");
  } catch (e) {
    error.value = e.message;
  }
}
function jump(id) {
  document.getElementById(id)?.scrollIntoView({ block: "start" });
}
</script>
<template>
  <div :class="user ? 'workspace' : 'welcome'">
    <aside>
      <div class="brand">
        <svg width="34" height="34" viewBox="0 0 36 36">
          <rect width="36" height="36" rx="11" fill="#72ead1" />
          <path d="M18 7V29M7 18H29" stroke="#103c40" stroke-width="7" /></svg
        >MediConnect
      </div>
      <template v-if="user">
        <nav>
          <small>Workspace</small>
          <router-link :to="'/' + (user.department_role || 'admin')"
            >Dashboard</router-link
          >
          <template v-if="$route.path === '/receptionist'">
            <button @click="jump('register')">Register patient</button
            ><button @click="jump('patients')">Patient records</button
            ><button @click="jump('schedule')">Schedule visit</button></template
          >
          <button
            v-if="['/receptionist', '/doctor'].includes($route.path)"
            @click="jump('visits')"
          >
            Visit queue
          </button>
          <button v-if="$route.path === '/doctor'" @click="jump('chart')">
            Patient chart
          </button>
          <router-link v-if="user.account_role === 'admin'" to="/register"
            >Register staff</router-link
          >
          <Inbox :key="user.id" />
          <small>Account</small>
          <router-link to="/change-password">Change password</router-link>
          <button @click="logout">Sign out</button>
        </nav>
        <div class="person">
          <b>{{ user.name }}</b>
          <div>{{ user.department_role || "admin" }} · ID {{ user.id }}</div>
        </div>
      </template>
      <template v-else
        ><div class="intro">
          <small>Hospital staff portal</small>
          <h1>One visit.<br />One shared record.</h1>
          <p>Follow each visit from reception to the lab and pharmacy.</p>
        </div>
        <svg class="pulse" viewBox="0 0 500 180" fill="none" aria-hidden="true">
          <g stroke="#6bf4cf">
            <circle v-for="i in 7" cx="288" cy="90" :r="i * 24" opacity=".15" />
            <path
              stroke-width="3"
              d="M0 93H165l16-17 20 34 27-84 32 132 28-68h212"
            />
            <circle cx="288" cy="90" r="7" fill="#6bf4cf" />
          </g></svg
      ></template>
    </aside>
    <main>
      <p v-if="error" role="alert">
        {{ error }}
        <button @click="error = ''" aria-label="Dismiss error">×</button>
      </p>
      <router-view :key="$route.path" />
    </main>
  </div>
</template>
