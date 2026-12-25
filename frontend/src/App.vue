<script setup>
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
</script>
<template>
  <header>
    <strong><b>✚</b> MediConnect</strong>
    <nav v-if="user">
      <router-link :to="'/' + (user.department_role || 'admin')"
        >Dashboard</router-link
      >
      <router-link v-if="user.account_role === 'admin'" to="/register"
        >Register staff</router-link
      >
      <router-link to="/change-password">Change password</router-link>
      <button @click="logout">Sign out</button>
    </nav>
  </header>
  <main>
    <small v-if="user"
      >{{ user.name }} · {{ user.department_role || "admin" }} · ID
      {{ user.id }}</small
    >
    <p v-if="error" role="alert">{{ error }}</p>
    <router-view :key="$route.path" />
  </main>
</template>
