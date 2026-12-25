<script setup>
import { inject, ref } from "vue";
import { useRoute, useRouter } from "vue-router";
import { api } from "./services/api";
const route = useRoute(),
  router = useRouter(),
  error = inject("error"),
  busy = ref(false),
  message = ref("");
const show = ref(false);
const register = route.path === "/register",
  change = route.path === "/change-password";
async function submit(event) {
  const form = event.target,
    data = Object.fromEntries(new FormData(form));
  busy.value = true;
  error.value = message.value = "";
  try {
    const result = await api("/auth" + route.path, "POST", data);
    if (register) {
      message.value = "Created staff ID " + result.id;
      form.reset();
      show.value = false;
    } else if (change) await router.replace("/login?changed=1");
    else {
      const u = await api("/auth/me");
      await router.replace("/" + (u.department_role || "admin"));
    }
  } catch (e) {
    error.value = e.message;
  } finally {
    busy.value = false;
  }
}
</script>
<template>
  <section class="auth">
    <small>MediConnect · Staff access</small>
    <h1>
      {{
        register
          ? "Register staff"
          : change
            ? "Change password"
            : "Staff sign in"
      }}
    </h1>
    <p v-if="route.query.changed">Password updated. Sign in again.</p>
    <form @submit.prevent="submit">
      <label v-if="register"
        >Full name<input name="name" minlength="2" maxlength="100" required
      /></label>
      <label v-if="!change"
        >Email<input type="email" name="email" required
      /></label>
      <label v-if="change"
        >Current password<input
          :type="show ? 'text' : 'password'"
          name="current_password"
          required
      /></label>
      <label
        >{{ change ? "New password" : "Password"
        }}<input
          :type="show ? 'text' : 'password'"
          :name="change ? 'new_password' : 'password'"
          :minlength="register || change ? 8 : 1"
          maxlength="72"
          required
      /></label>
      <label v-if="register"
        >Department<select name="department_role">
          <option v-for="role in ['receptionist', 'doctor', 'lab', 'pharmacy']">
            {{ role }}
          </option>
        </select></label
      >
      <label class="toggle"
        ><input type="checkbox" v-model="show" /> Show password</label
      ><button :disabled="busy">
        {{
          register ? "Create account" : change ? "Save password" : "Sign in →"
        }}
      </button>
    </form>
    <p role="status">{{ message }}</p>
  </section>
</template>
